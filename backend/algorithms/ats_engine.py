"""Explainable, deterministic, fairness-aware ATS compatibility engine."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from backend.algorithms.skill_extractor import ExtractionResult
from backend.services.recommendations import AIRecommendationProvider, generate_recommendations

ALGORITHM_VERSION = "bb-ats-v1.0"
METRIC_NAME = "Beyond Binary Resume Compatibility Metric"
DISCLAIMER = (
    "This is Beyond Binary's resume compatibility metric, not an official or industry-standard ATS score. "
    "It does not detect AI-generated text and never penalizes college reputation, marks, gender, name, age, "
    "home language, or location. Resume-claimed skills do not represent demonstrated proficiency or verified credentials."
)

_ACTION_VERBS = (
    "built", "developed", "created", "designed", "implemented", "tested", "debugged",
    "automated", "resolved", "improved", "reduced", "increased", "deployed", "analyzed",
    "configured", "documented", "integrated", "optimized", "managed", "led",
    # Kannada action verbs / stems
    "ನಿರ್ಮಿಸಿ", "ಅಭಿವೃದ್ಧಿಪಡಿಸಿ", "ವಿನ್ಯಾಸಗೊಳಿಸಿ", "ಪರೀಕ್ಷಿಸಿ", "ಸುಧಾರಿಸಿ", "ಸಿದ್ಧಪಡಿಸಿ",
)
_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\s*(?:users|requests|tests|bugs|tickets|reports|projects|hours|ms|seconds|days|months)\b", re.IGNORECASE)
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "good", "in",
    "is", "must", "need", "of", "on", "or", "plus", "the", "to", "we", "who", "with",
    "junior", "trainee", "associate", "executive", "welcome", "freshers", "preferred", "required",
}


@dataclass(frozen=True)
class ATSWeights:
    required_skill_coverage: float = 50.0
    project_and_experience_relevance: float = 20.0
    resume_structure_and_readability: float = 15.0
    evidence_of_accomplishments: float = 10.0
    role_specific_terminology: float = 5.0

    def total(self) -> float:
        return (
            self.required_skill_coverage
            + self.project_and_experience_relevance
            + self.resume_structure_and_readability
            + self.evidence_of_accomplishments
            + self.role_specific_terminology
        )


def _round2(value: float) -> float:
    return round(float(value), 2)


def _role_keywords(role: dict[str, Any], required_skills: list[dict[str, Any]]) -> set[str]:
    text = f"{role['title']} {role['description']}".lower()
    tokens = {t for t in re.findall(r"[a-z]{3,}", text) if t not in _STOPWORDS}
    for req in required_skills:
        for tok in re.findall(r"[a-z]{3,}", req["name"].lower()):
            if tok not in _STOPWORDS:
                tokens.add(tok)
    return tokens


def evaluate_role_compatibility(
    *,
    extraction: ExtractionResult,
    raw_text: str,
    role: dict[str, Any],
    required_skills: list[dict[str, Any]],
    language: str = "en",
    weights: ATSWeights | None = None,
    recommendation_provider: AIRecommendationProvider | None = None,
    resources_by_skill: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Compute an explainable ATS compatibility score for a single job role."""
    w = weights or ATSWeights()
    extracted_by_id = {s.skill_id: s for s in extraction.skills}

    matched_skills: list[dict[str, Any]] = []
    missing_skills: list[dict[str, Any]] = []
    for req in sorted(required_skills, key=lambda r: r["skill_id"]):
        sid = req["skill_id"]
        if sid in extracted_by_id:
            s = extracted_by_id[sid]
            matched_skills.append({
                "skill_id": sid,
                "name": req["name"],
                "min_level": req["min_level"],
                "status": "resume_claimed",
                "match_type": s.match_type,
                "excerpt": s.excerpt,
            })
        else:
            missing_skills.append({
                "skill_id": sid,
                "name": req["name"],
                "min_level": req["min_level"],
                "status": "missing_in_resume",
            })

    total_req = len(required_skills)
    matched_count = len(matched_skills)
    coverage_ratio = (matched_count / total_req) if total_req > 0 else 0.0
    skill_score = _round2(coverage_ratio * w.required_skill_coverage)

    # 2. Project and experience relevance (0..20)
    sections = extraction.sections_raw
    exp_lines = sections.get("projects", []) + sections.get("work_experience", []) + sections.get("internships", [])
    has_exp = bool(exp_lines)
    exp_text = " ".join(exp_lines).lower() if exp_lines else raw_text.lower()
    exp_presence_pts = (w.project_and_experience_relevance * 0.5) if has_exp else (w.project_and_experience_relevance * 0.15 if extraction.word_count >= 40 else 0.0)
    matched_in_exp = [m["name"] for m in matched_skills if m["name"].lower() in exp_text]
    exp_overlap_ratio = (len(matched_in_exp) / total_req) if total_req > 0 else 0.0
    exp_relevance_pts = min(w.project_and_experience_relevance * 0.5, exp_overlap_ratio * (w.project_and_experience_relevance * 0.5))
    project_exp_score = _round2(min(w.project_and_experience_relevance, exp_presence_pts + exp_relevance_pts))

    # 3. Resume structure and readability (0..15)
    detected = set(extraction.structured_info.get("sections_detected", []))
    key_sections = {"skills", "education"} & detected
    exp_section_present = bool({"projects", "work_experience", "internships"} & detected)
    section_pts = (len(key_sections) + (1 if exp_section_present else 0)) / 3.0 * (w.resume_structure_and_readability * 0.6)
    word_pts = (w.resume_structure_and_readability * 0.25) if 50 <= extraction.word_count <= 1500 else (w.resume_structure_and_readability * 0.1 if extraction.word_count > 0 else 0.0)
    bullet_pts = (w.resume_structure_and_readability * 0.15) if extraction.bullet_count >= 2 else 0.0
    structure_score = _round2(min(w.resume_structure_and_readability, section_pts + word_pts + bullet_pts))

    # 4. Evidence of accomplishments (0..10)
    if raw_text:
        lowered = raw_text.lower()
        found_verbs = sorted({v for v in _ACTION_VERBS if v in lowered})
        metric_matches = _METRIC_RE.findall(raw_text)
        metric_count = len(metric_matches)
    else:
        non_pii_text = " ".join(
            exp_lines
            + sections.get("accomplishments", [])
            + ([extraction.structured_info.get("summary", "")] if extraction.structured_info.get("summary") else [])
        )
        lowered = non_pii_text.lower()
        found_verbs = sorted({v for v in _ACTION_VERBS if v in lowered})
        metric_count = len(_METRIC_RE.findall(non_pii_text))
    verb_pts = min(1.0, len(found_verbs) / 4.0) * (w.evidence_of_accomplishments * 0.5)
    metric_pts = min(1.0, metric_count / 2.0) * (w.evidence_of_accomplishments * 0.5)
    accomplishment_score = _round2(min(w.evidence_of_accomplishments, verb_pts + metric_pts))

    # 5. Role-specific terminology (0..5)
    role_kw = _role_keywords(role, required_skills)
    term_source = lowered + " " + " ".join(s.name.lower() for s in extraction.skills)
    matched_kw = sorted({kw for kw in role_kw if re.search(rf"(?<![A-Za-z0-9_]){re.escape(kw)}(?![A-Za-z0-9_])", term_source)})
    term_ratio = min(1.0, len(matched_kw) / max(1, min(6, len(role_kw))))
    terminology_score = _round2(term_ratio * w.role_specific_terminology)

    total_score = _round2(min(100.0, skill_score + project_exp_score + structure_score + accomplishment_score + terminology_score))
    required_pct = _round2(coverage_ratio * 100.0)

    components = [
        {
            "component": "required_skill_coverage",
            "label": "Required skill coverage",
            "score": skill_score,
            "max_score": w.required_skill_coverage,
            "formula": f"({matched_count} / {total_req}) * {w.required_skill_coverage}",
            "explanation": f"Matched {matched_count} of {total_req} required skills as resume_claimed.",
            "evidence": [m["skill_id"] + ": " + m["name"] for m in matched_skills],
        },
        {
            "component": "project_and_experience_relevance",
            "label": "Project and experience relevance",
            "score": project_exp_score,
            "max_score": w.project_and_experience_relevance,
            "formula": "section_presence (50%) + role_skill_overlap_in_projects_experience (50%)",
            "explanation": (
                f"Detected {len(exp_lines)} project/experience lines with {len(matched_in_exp)} required skills evidenced in context."
            ),
            "evidence": matched_in_exp,
        },
        {
            "component": "resume_structure_and_readability",
            "label": "Resume structure and readability",
            "score": structure_score,
            "max_score": w.resume_structure_and_readability,
            "formula": "core_sections (60%) + word_count_range (25%) + bullet_formatting (15%)",
            "explanation": (
                f"Detected sections: {sorted(detected) or ['none']}; word count={extraction.word_count}; bullets={extraction.bullet_count}."
            ),
            "evidence": sorted(detected),
        },
        {
            "component": "evidence_of_accomplishments",
            "label": "Evidence of accomplishments",
            "score": accomplishment_score,
            "max_score": w.evidence_of_accomplishments,
            "formula": "action_verbs (50%) + measurable_outcomes (50%)",
            "explanation": f"Found {len(found_verbs)} action verbs and {metric_count} measurable outcome indicators.",
            "evidence": {"action_verbs": found_verbs[:8], "measurable_indicators_count": metric_count},
        },
        {
            "component": "role_specific_terminology",
            "label": "Role-specific terminology",
            "score": terminology_score,
            "max_score": w.role_specific_terminology,
            "formula": f"min(1.0, {len(matched_kw)} / {max(1, min(6, len(role_kw)))}) * {w.role_specific_terminology}",
            "explanation": f"Matched {len(matched_kw)} role-specific domain terms from '{role['title']}'.",
            "evidence": matched_kw[:10],
        },
    ]

    recommendations = generate_recommendations(
        language=language,
        missing_skills=missing_skills,
        matched_skills=matched_skills,
        sections_raw=sections,
        accomplishment_score=accomplishment_score,
        accomplishment_max=w.evidence_of_accomplishments,
        role_title=role["title"],
        provider=recommendation_provider,
    )

    recommended_assessments: list[dict[str, Any]] = []
    res_map = resources_by_skill or {}
    for item in missing_skills + matched_skills:
        sid = item["skill_id"]
        recommended_assessments.append({
            "skill_id": sid,
            "skill_name": item["name"],
            "reason": "missing_required_skill" if item["status"] == "missing_in_resume" else "verify_resume_claim",
            "suggested_resources": res_map.get(sid, [])[:2],
        })

    return {
        "metric_name": METRIC_NAME,
        "algorithm_version": ALGORITHM_VERSION,
        "disclaimer": DISCLAIMER,
        "role": {
            "id": role["id"],
            "title": role["title"],
            "description": role["description"],
        },
        "overall_score": total_score,
        "max_score": _round2(w.total()),
        "required_skills_mentioned_pct": required_pct,
        "readiness_note": "Resume compatibility is separate from demonstrated job readiness. Practical assessments are required to verify skills.",
        "components": components,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "relevant_experience_indicators": {
            "has_projects_or_experience_section": has_exp,
            "experience_line_count": len(exp_lines),
            "skills_evidenced_in_experience": matched_in_exp,
        },
        "recommendations": recommendations,
        "recommended_practical_assessments": recommended_assessments[:6],
    }


def rank_all_roles(
    *,
    extraction: ExtractionResult,
    raw_text: str,
    roles: list[dict[str, Any]],
    requirements_by_role: dict[str, list[dict[str, Any]]],
    language: str = "en",
    weights: ATSWeights | None = None,
    resources_by_skill: dict[str, list[dict[str, Any]]] | None = None,
) -> list[dict[str, Any]]:
    """Evaluate and deterministically rank a resume across all organizer job roles."""
    results = [
        evaluate_role_compatibility(
            extraction=extraction,
            raw_text=raw_text,
            role=role,
            required_skills=requirements_by_role.get(role["id"], []),
            language=language,
            weights=weights,
            resources_by_skill=resources_by_skill,
        )
        for role in roles
    ]
    results.sort(
        key=lambda r: (-r["overall_score"], -len(r["matched_skills"]), r["role"]["id"])
    )
    for idx, item in enumerate(results, start=1):
        item["rank"] = idx
    return results
