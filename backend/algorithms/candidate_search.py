"""Inverted-index candidate discovery, blind-review masking, and safe NL query parsing."""
from __future__ import annotations

import re
from typing import Any

from backend.algorithms.skill_extractor import SKILL_ALIASES

_KNOWN_LOCATIONS = ("hubballi", "hubli", "dharwad", "bengaluru", "bangalore", "remote")
_KNOWN_LANGUAGES = ("english", "kannada", "hindi", "marathi")
_WORK_MODES = ("remote", "hybrid", "onsite", "on-site")

_ROLE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "J01": ("junior developer", "software developer", "junior software"),
    "J02": ("web developer", "live sites", "frontend"),
    "J03": ("data analyst", "sales data", "reports"),
    "J04": ("qa tester", "bug reports", "test cases", "qa"),
    "J05": ("it support", "100-person office", "laptops"),
    "J06": ("support associate", "customer support", "fluent in english"),
    "J07": ("business analyst", "requirements"),
    "J08": ("backend trainee", "backend developer", "backend"),
}

_DISCRIMINATORY_NOTE_PATTERNS = (
    "no preference of college", "college tier", "iit", "nit", "gender", "male", "female",
    "caste", "religion", "marks", "cgpa", "age",
)


def build_candidate_inverted_index(
    confirmed_levels_by_learner: dict[str, dict[str, int]],
    active_creds_by_learner: dict[str, dict[str, list[dict[str, Any]]]],
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """
    Build inverted indexes for O(1) skill-based lookup:
    - skill_to_learners: skill_id -> set of learner_ids with confirmed_level >= 1
    - skill_to_credentialed: skill_id -> set of learner_ids with active credentials
    """
    skill_to_learners: dict[str, set[str]] = {}
    skill_to_credentialed: dict[str, set[str]] = {}

    for lid, levels in confirmed_levels_by_learner.items():
        for sid, lvl in levels.items():
            if lvl >= 1:
                skill_to_learners.setdefault(sid, set()).add(lid)

    for lid, creds in active_creds_by_learner.items():
        for sid, cred_list in creds.items():
            if cred_list:
                skill_to_credentialed.setdefault(sid, set()).add(lid)

    return skill_to_learners, skill_to_credentialed


def parse_recruiter_query(raw_query: str, skills_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """
    Parse natural-language recruiter text into validated structured filters.
    Never executes raw SQL and strips discriminatory criteria from ranking.
    """
    text = (raw_query or "").strip()
    lowered = text.lower()

    matched_skills: set[str] = set()
    for sid, sk in skills_by_id.items():
        candidates = [sk["name"].lower()] + [a.strip().lower() for a in (sk.get("aliases") or "").split(",") if a.strip()]
        candidates.extend(a.lower() for a in SKILL_ALIASES.get(sid, {}).get("en", ()))
        for term in candidates:
            if len(term) >= 2 and re.search(rf"(?<![a-z0-9_]){re.escape(term)}(?![a-z0-9_])", lowered):
                matched_skills.add(sid)
                break

    role_id = None
    for rid, kws in _ROLE_KEYWORDS.items():
        if any(kw in lowered for kw in kws):
            role_id = rid
            break

    locations = [loc for loc in _KNOWN_LOCATIONS if loc in lowered]
    work_modes = []
    for wm in _WORK_MODES:
        if wm in lowered:
            work_modes.append("onsite" if wm == "on-site" else wm)
    languages = [lang for lang in _KNOWN_LANGUAGES if lang in lowered]

    ignored_criteria = [p for p in _DISCRIMINATORY_NOTE_PATTERNS if p in lowered]

    return {
        "raw_query": text[:300],
        "filters": {
            "role_id": role_id,
            "skill_ids": sorted(matched_skills),
            "locations": sorted(set(locations)),
            "work_modes": sorted(set(work_modes)),
            "languages": sorted(set(languages)),
        },
        "fairness_guardrail": {
            "discriminatory_terms_excluded_from_ranking": bool(ignored_criteria),
            "note": "Candidates are ranked strictly on demonstrated skills, active credentials, and assessment evidence.",
        },
    }


def format_candidate_card(
    *,
    learner_id: str,
    target_role: str | None,
    compatibility: dict[str, Any],
    confirmed_levels: dict[str, int],
    active_credentials: dict[str, list[dict[str, Any]]],
    preferences: dict[str, Any] | None,
    blind_review: bool,
) -> dict[str, Any]:
    """Build a privacy-safe, recruiter-ready candidate profile (supports blind-review mode)."""
    creds_flat = [c for clist in active_credentials.values() for c in clist]
    card: dict[str, Any] = {
        "candidate_id": f"CAND-{learner_id}" if blind_review else learner_id,
        "blind_review": blind_review,
        "target_role": None if blind_review else target_role,
        "compatibility": compatibility,
        "demonstrated_skill_matrix": confirmed_levels,
        "active_credentials": creds_flat,
        "shared_preferences": (
            {
                "work_modes": (preferences or {}).get("work_modes", []),
                "employment_types": (preferences or {}).get("employment_types", []),
                "preferred_locations": (preferences or {}).get("preferred_locations", []),
            }
            if preferences
            else {}
        ),
    }
    return card
