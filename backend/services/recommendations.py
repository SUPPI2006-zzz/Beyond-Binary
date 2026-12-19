"""Actionable resume improvement recommendations (offline rule-based + optional AI interface)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AIRecommendationProvider(ABC):
    """Optional AI provider interface for personalized feedback in later phases."""

    @abstractmethod
    def personalize(self, base_recommendations: list[dict[str, Any]], context: dict[str, Any]) -> list[dict[str, Any]]:
        """Optionally refine recommendations when an external provider is enabled in later phases."""


class RuleBasedRecommendationProvider(AIRecommendationProvider):
    """Default offline deterministic recommendation provider (zero external API calls)."""

    def personalize(self, base_recommendations: list[dict[str, Any]], context: dict[str, Any]) -> list[dict[str, Any]]:
        return base_recommendations


_TEMPLATES: dict[str, dict[str, str]] = {
    "missing_skill_project": {
        "en": "Add a concrete project or practical example demonstrating {skill_name} ({skill_id}).",
        "kn": "{skill_name} ({skill_id}) ಕೌಶಲ್ಯವನ್ನು ತೋರಿಸುವ ಒಂದು ನಿರ್ದಿಷ್ಟ ಪ್ರಾಜೆಕ್ಟ್ ಅಥವಾ ಉದಾಹರಣೆಯನ್ನು ಸೇರಿಸಿ.",
    },
    "unsupported_claim": {
        "en": "You listed {skill_name} ({skill_id}), but no project or experience line describes how you used it. Add a brief real example.",
        "kn": "ನೀವು {skill_name} ({skill_id}) ಅನ್ನು ಪಟ್ಟಿ ಮಾಡಿದ್ದೀರಿ, ಆದರೆ ಪ್ರಾಜೆಕ್ಟ್ ಅಥವಾ ಅನುಭವದಲ್ಲಿ ಅದನ್ನು ಹೇಗೆ ಬಳಸಿದ್ದೀರಿ ಎಂಬುದನ್ನು ವಿವರಿಸಿ.",
    },
    "add_testing_debugging": {
        "en": "Include real testing or debugging experience (for example, test cases you wrote or bugs you resolved).",
        "kn": "ನಿಜವಾದ ಟೆಸ್ಟಿಂಗ್ ಅಥವಾ ಡೀಬಗ್ಗಿಂಗ್ ಅನುಭವವನ್ನು ಸೇರಿಸಿ (ಉದಾಹರಣೆಗೆ, ನೀವು ಬರೆದ ಟೆಸ್ಟ್ ಕೇಸ್‌ಗಳು ಅಥವಾ ಸರಿಪಡಿಸಿದ ದೋಷಗಳು).",
    },
    "add_measurable_outcomes": {
        "en": "Explain project outcomes using genuine, verifiable results (such as tasks completed, response time, or users helped) without inventing metrics.",
        "kn": "ಸುಳ್ಳು ಅಂಕಿಅಂಶಗಳನ್ನು ಸೇರಿಸದೆ, ನಿಮ್ಮ ಪ್ರಾಜೆಕ್ಟ್ ಫಲಿತಾಂಶಗಳನ್ನು ನೈಜ ಮತ್ತು ಪರಿಶೀಲಿಸಬಹುದಾದ ವಿವರಗಳೊಂದಿಗೆ ವಿವರಿಸಿ.",
    },
    "improve_structure": {
        "en": "Improve section organization by adding clear headings for: {missing_sections}.",
        "kn": "ಈ ಸ್ಪಷ್ಟ ಶೀರ್ಷಿಕೆಗಳನ್ನು ಸೇರಿಸುವ ಮೂಲಕ ರೆಸ್ಯೂಮ್ ವಿನ್ಯಾಸವನ್ನು ಸುಧಾರಿಸಿ: {missing_sections}.",
    },
    "attempt_assessment": {
        "en": "Take a practical assessment for {skill_name} ({skill_id}) to move from a resume claim to demonstrated evidence.",
        "kn": "ರೆಸ್ಯೂಮ್ ಹಕ್ಕಿನಿಂದ ಪ್ರಾಯೋಗಿಕ ಪುರಾವೆಗೆ ಮುಂದುವರಿಯಲು {skill_name} ({skill_id}) ಪ್ರಾಯೋಗಿಕ ಪರೀಕ್ಷೆಯನ್ನು ತೆಗೆದುಕೊಳ್ಳಿ.",
    },
}


def _msg(key: str, language: str, **kwargs: Any) -> str:
    lang = "kn" if language == "kn" else "en"
    return _TEMPLATES[key][lang].format(**kwargs)


def generate_recommendations(
    *,
    language: str,
    missing_skills: list[dict[str, Any]],
    matched_skills: list[dict[str, Any]],
    sections_raw: dict[str, list[str]],
    accomplishment_score: float,
    accomplishment_max: float,
    role_title: str | None = None,
    provider: AIRecommendationProvider | None = None,
) -> list[dict[str, Any]]:
    """Generate deterministic, non-fabricating recommendations."""
    recs: list[dict[str, Any]] = []

    # 1. Missing required skills (top 4)
    for item in missing_skills[:4]:
        recs.append({
            "type": "missing_skill",
            "priority": "high",
            "skill_id": item["skill_id"],
            "message": _msg("missing_skill_project", language, skill_name=item["name"], skill_id=item["skill_id"]),
            "next_step": "practical_assessment",
        })

    # 2. Unsupported skill claims (mentioned in skills list, not described in projects/experience)
    evidence_text = " ".join(sections_raw.get("projects", []) + sections_raw.get("work_experience", []) + sections_raw.get("internships", [])).lower()
    for item in matched_skills:
        if item["name"].lower() not in evidence_text and len(recs) < 8:
            recs.append({
                "type": "unsupported_claim",
                "priority": "medium",
                "skill_id": item["skill_id"],
                "message": _msg("unsupported_claim", language, skill_name=item["name"], skill_id=item["skill_id"]),
                "next_step": "add_project_example",
            })
            break

    # 3. Testing/debugging suggestion if absent
    matched_ids = {m["skill_id"] for m in matched_skills}
    if "S09" not in matched_ids and "S07" not in matched_ids and "S30" not in matched_ids:
        recs.append({
            "type": "testing_debugging",
            "priority": "medium",
            "skill_id": "S09",
            "message": _msg("add_testing_debugging", language),
            "next_step": "practical_assessment",
        })

    # 4. Measurable outcomes
    if accomplishment_score < (accomplishment_max * 0.6):
        recs.append({
            "type": "measurable_outcomes",
            "priority": "medium",
            "skill_id": None,
            "message": _msg("add_measurable_outcomes", language),
            "next_step": "revise_descriptions",
        })

    # 5. Section organization
    expected = []
    if not sections_raw.get("skills"):
        expected.append("Skills")
    if not (sections_raw.get("projects") or sections_raw.get("work_experience") or sections_raw.get("internships")):
        expected.append("Projects / Experience")
    if not sections_raw.get("education"):
        expected.append("Education")
    if expected:
        recs.append({
            "type": "section_organization",
            "priority": "medium",
            "skill_id": None,
            "message": _msg("improve_structure", language, missing_sections=", ".join(expected)),
            "next_step": "organize_sections",
        })

    # 6. Practical assessment bridge for top matched claimed skill
    if matched_skills:
        top = matched_skills[0]
        recs.append({
            "type": "verify_claim",
            "priority": "high",
            "skill_id": top["skill_id"],
            "message": _msg("attempt_assessment", language, skill_name=top["name"], skill_id=top["skill_id"]),
            "next_step": "practical_assessment",
        })

    active_provider = provider or RuleBasedRecommendationProvider()
    return active_provider.personalize(recs, {"language": language, "role_title": role_title})
