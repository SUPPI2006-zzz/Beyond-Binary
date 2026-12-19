"""Intelligent Skill Gap Analysis and Evidence-Based Job Readiness Engine."""
from __future__ import annotations

from typing import Any

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph

READINESS_METRIC_NAME = "Beyond Binary Readiness Estimate"
READINESS_DISCLAIMER = (
    "This is Beyond Binary's evidence-based readiness estimate, not a hiring probability or employment guarantee. "
    "It is calculated strictly from demonstrated assessment evidence (separate from ATS resume compatibility) and never "
    "uses gender, college tier, marks, name, or location."
)


def _round2(val: float) -> float:
    return round(float(val), 2)


def analyze_role_skill_gap(
    *,
    role: dict[str, Any],
    required_skills: list[dict[str, Any]],
    demonstrated_profiles: dict[str, dict[str, Any]],
    provisional_only_skills: set[str],
    resume_claimed_skills: set[str],
    graph: SkillKnowledgeGraph,
    skill_weights: dict[str, float] | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Compute per-skill gaps, prerequisite status, and confirmed vs. provisional readiness."""
    lang = "kn" if language == "kn" else "en"
    positive_reqs = [r for r in required_skills if int(r["min_level"]) > 0]
    weights = skill_weights or {}

    # Determine confirmed level per skill across all taxonomy skills for prerequisite checks
    confirmed_levels: dict[str, int] = {}
    for sid, prof in demonstrated_profiles.items():
        if sid in provisional_only_skills:
            confirmed_levels[sid] = 0
        else:
            confirmed_levels[sid] = int(prof["estimated_level"])

    per_skill: list[dict[str, Any]] = []
    confirmed_weighted_sum = 0.0
    provisional_weighted_sum = 0.0
    weight_total = 0.0
    evidenced_count = 0
    confidence_sum = 0.0
    satisfied_count = 0
    provisional_skills_list: list[str] = []

    for req in sorted(positive_reqs, key=lambda x: x["skill_id"]):
        sid = req["skill_id"]
        req_lvl = int(req["min_level"])
        w = float(weights.get(sid, 1.0))
        if w <= 0:
            w = 1.0

        prof = demonstrated_profiles.get(sid)
        ev_count = int(prof["evidence_count"]) if prof else 0
        conf = float(prof["confidence"]) if prof else 0.0
        raw_est = int(prof["estimated_level"]) if prof else 0
        is_provisional = sid in provisional_only_skills and ev_count > 0

        confirmed_lvl = 0 if is_provisional else raw_est
        provisional_lvl = raw_est
        gap = max(0, req_lvl - confirmed_lvl)

        prereqs = sorted(graph.transitive_prerequisites(sid))
        missing_prereqs = [p for p in prereqs if confirmed_levels.get(p, 0) < 1]

        if confirmed_lvl >= req_lvl:
            status = "requirement_satisfied"
            satisfied_count += 1
        elif is_provisional and provisional_lvl > 0:
            status = "limited_confidence_awaiting_confirmation"
            provisional_skills_list.append(sid)
        elif confirmed_lvl > 0:
            status = "missing_prerequisite" if missing_prereqs else "partially_demonstrated"
        elif missing_prereqs:
            status = "missing_prerequisite"
        elif sid in resume_claimed_skills:
            status = "resume_claim_awaiting_assessment"
        else:
            status = "insufficient_evidence"

        if ev_count > 0:
            evidenced_count += 1
            confidence_sum += conf

        conf_cov = min(confirmed_lvl / req_lvl, 1.0)
        prov_cov = min(provisional_lvl / req_lvl, 1.0)
        confirmed_weighted_sum += conf_cov * w
        provisional_weighted_sum += prov_cov * w
        weight_total += w

        explanation = _skill_gap_explanation(
            lang=lang,
            skill_name=req["name"],
            status=status,
            req_lvl=req_lvl,
            confirmed_lvl=confirmed_lvl,
            provisional_lvl=provisional_lvl,
            missing_prereqs=missing_prereqs,
        )

        per_skill.append({
            "skill_id": sid,
            "name": req["name"],
            "required_level": req_lvl,
            "demonstrated_level": confirmed_lvl,
            "provisional_level": provisional_lvl if is_provisional else None,
            "evidence_confidence": conf,
            "evidence_count": ev_count,
            "skill_gap": gap,
            "coverage": _round2(conf_cov),
            "weight": w,
            "status": status,
            "is_resume_claimed": sid in resume_claimed_skills,
            "prerequisites": prereqs,
            "missing_prerequisites": missing_prereqs,
            "explanation": explanation,
        })

    total_reqs = len(positive_reqs)
    confirmed_readiness = _round2((confirmed_weighted_sum / weight_total) * 100.0) if weight_total > 0 else 0.0
    provisional_readiness = _round2((provisional_weighted_sum / weight_total) * 100.0) if weight_total > 0 else 0.0
    evidence_completeness = _round2((evidenced_count / total_reqs) * 100.0) if total_reqs > 0 else 0.0
    avg_confidence = _round2(confidence_sum / evidenced_count) if evidenced_count > 0 else 0.0

    # Ordered learning sequence for skills with remaining gap > 0
    gap_skill_ids = [s["skill_id"] for s in per_skill if s["skill_gap"] > 0]
    ordered_sequence = graph.topological_sort(gap_skill_ids) if gap_skill_ids else []
    # Exclude skills already satisfied at confirmed level >= 1 when they are only transitive prereqs
    ordered_needed = [
        sid for sid in ordered_sequence
        if (sid in gap_skill_ids) or (confirmed_levels.get(sid, 0) < 1)
    ]

    return {
        "metric_name": READINESS_METRIC_NAME,
        "disclaimer": READINESS_DISCLAIMER,
        "role": {"id": role["id"], "title": role["title"], "description": role["description"]},
        "confirmed_readiness": confirmed_readiness,
        "provisional_readiness": provisional_readiness,
        "demonstrated_skill_coverage_pct": confirmed_readiness,
        "evidence_completeness_pct": evidence_completeness,
        "evidence_confidence": avg_confidence,
        "requirements_satisfied": satisfied_count,
        "total_requirements": total_reqs,
        "remaining_gaps_count": total_reqs - satisfied_count,
        "provisional_skills": provisional_skills_list,
        "skills": per_skill,
        "recommended_learning_sequence": ordered_needed,
    }


def _skill_gap_explanation(
    *,
    lang: str,
    skill_name: str,
    status: str,
    req_lvl: int,
    confirmed_lvl: int,
    provisional_lvl: int,
    missing_prereqs: list[str],
) -> str:
    if lang == "kn":
        if status == "requirement_satisfied":
            return f"{skill_name}: ಅಗತ್ಯ ಹಂತ {req_lvl} ಪೂರ್ಣಗೊಂಡಿದೆ (ದೃಢೀಕೃತ ಹಂತ {confirmed_lvl})."
        if status == "limited_confidence_awaiting_confirmation":
            return f"{skill_name}: ತಾತ್ಕಾಲಿಕ ಹಂತ {provisional_lvl} ಇದೆ, ಆದರೆ ದೃಢೀಕರಣಕ್ಕಾಗಿ ವಿಶ್ವಾಸಾರ್ಹ ಪರೀಕ್ಷೆ ಅಗತ್ಯವಿದೆ."
        if status == "resume_claim_awaiting_assessment":
            return f"{skill_name}: ರೆಸ್ಯೂಮ್‌ನಲ್ಲಿ ಉಲ್ಲೇಖಿಸಲಾಗಿದೆ; ಪ್ರಾಯೋಗಿಕ ಪರೀಕ್ಷೆ ಬಾಕಿ ಇದೆ (ಅಗತ್ಯ ಹಂತ {req_lvl})."
        if status == "missing_prerequisite":
            return f"{skill_name}: ಪೂರ್ವಾಪೇಕ್ಷಿತ ಕೌಶಲ್ಯಗಳು ({', '.join(missing_prereqs)}) ಬಾಕಿ ಇವೆ."
        if status == "partially_demonstrated":
            return f"{skill_name}: ಹಂತ {confirmed_lvl}/{req_lvl} ಪ್ರದರ್ಶಿಸಲಾಗಿದೆ; ಇನ್ನೂ {req_lvl - confirmed_lvl} ಹಂತ ಬಾಕಿ."
        return f"{skill_name}: ಇನ್ನೂ ಸಾಕಷ್ಟು ಪ್ರಾಯೋಗಿಕ ಪುರಾವೆ ಇಲ್ಲ (ಅಗತ್ಯ ಹಂತ {req_lvl})."

    if status == "requirement_satisfied":
        return f"{skill_name}: Requirement satisfied (confirmed Level {confirmed_lvl} >= required {req_lvl})."
    if status == "limited_confidence_awaiting_confirmation":
        return f"{skill_name}: Provisional Level {provisional_lvl} from fallback evaluation; requires confirmation before counting toward confirmed readiness."
    if status == "resume_claim_awaiting_assessment":
        return f"{skill_name}: Claimed on resume, awaiting practical assessment (required Level {req_lvl})."
    if status == "missing_prerequisite":
        return f"{skill_name}: Missing prerequisite(s) ({', '.join(missing_prereqs)}) before reaching required Level {req_lvl}."
    if status == "partially_demonstrated":
        return f"{skill_name}: Partially demonstrated (Level {confirmed_lvl}/{req_lvl}); gap of {req_lvl - confirmed_lvl}."
    return f"{skill_name}: Insufficient evidence (not yet assessed; required Level {req_lvl})."


def rank_roles_by_readiness(
    *,
    roles: list[dict[str, Any]],
    requirements_by_role: dict[str, list[dict[str, Any]]],
    demonstrated_profiles: dict[str, dict[str, Any]],
    provisional_only_skills: set[str],
    resume_claimed_skills: set[str],
    graph: SkillKnowledgeGraph,
    learner_target_role: str | None = None,
    sort_by: str = "confirmed_readiness",
    language: str = "en",
) -> list[dict[str, Any]]:
    """Evaluate and deterministically rank all 8 organizer job roles."""
    summaries: list[dict[str, Any]] = []
    for role in roles:
        gap_report = analyze_role_skill_gap(
            role=role,
            required_skills=requirements_by_role.get(role["id"], []),
            demonstrated_profiles=demonstrated_profiles,
            provisional_only_skills=provisional_only_skills,
            resume_claimed_skills=resume_claimed_skills,
            graph=graph,
            language=language,
        )
        # Heuristic effort estimate: 90 min per gap point + 45 min per missing transitive prereq
        total_gap_pts = sum(s["skill_gap"] for s in gap_report["skills"])
        est_minutes = total_gap_pts * 90
        missing_skills = [s["skill_id"] for s in gap_report["skills"] if s["skill_gap"] > 0]

        if gap_report["evidence_completeness_pct"] == 0:
            next_action = "start_initial_assessment"
        elif gap_report["remaining_gaps_count"] == 0:
            next_action = "role_requirements_satisfied"
        else:
            next_action = "follow_learning_roadmap_and_reassess"

        summaries.append({
            "role": gap_report["role"],
            "confirmed_readiness": gap_report["confirmed_readiness"],
            "provisional_readiness": gap_report["provisional_readiness"],
            "requirements_satisfied": gap_report["requirements_satisfied"],
            "total_requirements": gap_report["total_requirements"],
            "remaining_requirements": gap_report["remaining_gaps_count"],
            "missing_skills": missing_skills,
            "evidence_completeness_pct": gap_report["evidence_completeness_pct"],
            "estimated_learning_minutes": est_minutes,
            "is_target_interest": role["id"] == learner_target_role,
            "recommended_next_action": next_action,
        })

    if sort_by == "fewest_remaining":
        summaries.sort(key=lambda r: (r["remaining_requirements"], -r["confirmed_readiness"], r["role"]["id"]))
    elif sort_by == "lowest_effort":
        summaries.sort(key=lambda r: (r["estimated_learning_minutes"], -r["confirmed_readiness"], r["role"]["id"]))
    elif sort_by == "interest_match":
        summaries.sort(key=lambda r: (0 if r["is_target_interest"] else 1, -r["confirmed_readiness"], r["role"]["id"]))
    else:
        summaries.sort(key=lambda r: (-r["confirmed_readiness"], r["remaining_requirements"], r["role"]["id"]))

    for idx, item in enumerate(summaries, start=1):
        item["rank"] = idx
    return summaries
