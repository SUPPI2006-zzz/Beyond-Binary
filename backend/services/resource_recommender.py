"""Free learning resource indexing, filtering, and deterministic ranking."""
from __future__ import annotations

from typing import Any

# Curated publicly accessible free resources (no paid subscriptions, no fabricated URLs).
PUBLIC_FREE_RESOURCES: tuple[dict[str, Any], ...] = (
    {
        "id": "PUB-S01",
        "skill_id": "S01",
        "title": "The Python Tutorial (Official Documentation)",
        "provider": "Python Software Foundation",
        "url": "https://docs.python.org/3/tutorial/",
        "language": "English",
        "kind": "documentation",
        "minutes": 90,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 3,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
    {
        "id": "PUB-S02",
        "skill_id": "S02",
        "title": "MDN JavaScript First Steps",
        "provider": "MDN Web Docs",
        "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting",
        "language": "English",
        "kind": "article",
        "minutes": 60,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 2,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
    {
        "id": "PUB-S03",
        "skill_id": "S03",
        "title": "MDN Structuring the Web with HTML & CSS",
        "provider": "MDN Web Docs",
        "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content",
        "language": "English",
        "kind": "article",
        "minutes": 60,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 2,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
    {
        "id": "PUB-S04",
        "skill_id": "S04",
        "title": "Pro Git Book (Chapters 1-3)",
        "provider": "Git SCM",
        "url": "https://git-scm.com/book/en/v2",
        "language": "English",
        "kind": "article",
        "minutes": 60,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 3,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
    {
        "id": "PUB-S05",
        "skill_id": "S05",
        "title": "SQLite Tutorial & Interactive Queries",
        "provider": "SQLite Official",
        "url": "https://www.sqlite.org/lang.html",
        "language": "English",
        "kind": "documentation",
        "minutes": 60,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 3,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
    {
        "id": "PUB-S09",
        "skill_id": "S09",
        "title": "pytest: Get Started Guide",
        "provider": "pytest",
        "url": "https://docs.pytest.org/en/stable/getting-started.html",
        "language": "English",
        "kind": "documentation",
        "minutes": 45,
        "data_use": "low",
        "cost": "free",
        "teaches_up_to_level": 3,
        "is_fictional_demo": False,
        "verification_status": "public_free_verified",
    },
)


def build_resource_index(organizer_resources: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Index all organizer (fictional demo) and verified public free resources by skill_id."""
    by_skill: dict[str, list[dict[str, Any]]] = {}

    for row in organizer_resources:
        item = {
            "id": row["id"],
            "skill_id": row["skill_id"],
            "title": row["title"],
            "provider": "CodeBharat Organizer Demo Catalog",
            "url": None,
            "language": row["language"],
            "kind": row["kind"],
            "minutes": int(row["minutes"]),
            "data_use": row["data_use"],
            "cost": row["cost"],
            "teaches_up_to_level": int(row["teaches_up_to_level"]),
            "is_fictional_demo": bool(row.get("fictional", True)),
            "verification_status": "organizer_fictional_demo",
            "availability_note": "Fictional demonstration resource from organizer dataset (no external URL).",
        }
        by_skill.setdefault(item["skill_id"], []).append(item)

    for pub in PUBLIC_FREE_RESOURCES:
        by_skill.setdefault(pub["skill_id"], []).append(dict(pub))

    return by_skill


def recommend_resources_for_skill(
    *,
    skill_id: str,
    skill_name: str,
    target_level: int,
    resource_index: dict[str, list[dict[str, Any]]],
    preferred_language: str = "en",
    connectivity: str = "stable",
    device: str = "laptop",
    limit: int = 3,
) -> dict[str, Any]:
    """Deterministically rank free resources for a skill according to learner constraints."""
    candidates = [r for r in resource_index.get(skill_id, []) if r.get("cost", "free") == "free"]
    want_lang = "kannada" if preferred_language == "kn" else "english"
    low_bandwidth = connectivity in {"patchy", "offline", "2g", "3g"} or "smartphone" in device.lower()

    def _score_key(res: dict[str, Any]) -> tuple[int, int, int, int, int, str]:
        res_lang = str(res["language"]).lower()
        lang_penalty = 0 if res_lang == want_lang else (1 if res_lang == "english" else 2)
        data_penalty = 0 if (not low_bandwidth or res["data_use"] == "low") else (1 if res["data_use"] == "medium" else 2)
        level_fit_penalty = 0 if res["teaches_up_to_level"] >= target_level else 1
        public_bonus = 0 if not res["is_fictional_demo"] else 1
        return (lang_penalty, data_penalty, level_fit_penalty, public_bonus, res["minutes"], res["id"])

    ranked = sorted(candidates, key=_score_key)[:limit]
    if not ranked:
        practice = (
            f"{skill_name} ({skill_id}) ಕೌಶಲ್ಯಕ್ಕಾಗಿ ಉಚಿತ ಸಂಪನ್ಮೂಲ ಲಭ್ಯವಿಲ್ಲ; ಸಣ್ಣ ಪ್ರಾಯೋಗಿಕ ಅಭ್ಯಾಸ ಮಾಡಿ ಮತ್ತು ಮರು-ಪರೀಕ್ಷೆ ತೆಗೆದುಕೊಳ್ಳಿ."
            if preferred_language == "kn"
            else f"No free catalog resource found for {skill_name} ({skill_id}); complete a focused 30-minute self-guided practice exercise and attempt reassessment."
        )
        return {
            "resources": [],
            "resource_gap": True,
            "fallback_activity": practice,
            "language_fallback_note": None,
        }

    lang_note = None
    if preferred_language == "kn" and all(str(r["language"]).lower() != "kannada" for r in ranked):
        lang_note = "No Kannada-language resource available for this skill; showing English/available free alternatives."

    return {
        "resources": ranked,
        "resource_gap": False,
        "fallback_activity": None,
        "language_fallback_note": lang_note,
    }
