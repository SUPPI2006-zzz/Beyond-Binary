"""Accessibility-First Assessment Engine: configurable accommodations without rubric dilution."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db

ALLOWED_TIME_MULTIPLIERS = {1.0, 1.25, 1.5, 2.0}


def get_or_default_accessibility_profile(conn: Connection, learner_id: str) -> dict[str, Any]:
    row = conn.execute(
        select(db.accessibility_profiles).where(db.accessibility_profiles.c.learner_id == learner_id)
    ).mappings().one_or_none()
    if row is None:
        return {
            "learner_id": learner_id,
            "time_multiplier": 1.0,
            "dyslexia_font": False,
            "high_contrast": False,
            "screen_reader_mode": False,
            "text_first_no_audio": True,
            "reduced_cognitive_load": False,
            "preferred_language": "en",
            "rubric_equivalence_guarantee": "Accommodations adjust presentation and timing only; proficiency rubrics remain identical.",
        }
    return {
        "learner_id": row["learner_id"],
        "time_multiplier": float(row["time_multiplier"]),
        "dyslexia_font": bool(row["dyslexia_font"]),
        "high_contrast": bool(row["high_contrast"]),
        "screen_reader_mode": bool(row["screen_reader_mode"]),
        "text_first_no_audio": bool(row["text_first_no_audio"]),
        "reduced_cognitive_load": bool(row["reduced_cognitive_load"]),
        "preferred_language": row["preferred_language"],
        "rubric_equivalence_guarantee": "Accommodations adjust presentation and timing only; proficiency rubrics remain identical.",
    }


def upsert_accessibility_profile(conn: Connection, learner_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    mult = float(payload.get("time_multiplier", 1.0))
    if mult not in ALLOWED_TIME_MULTIPLIERS:
        raise ValueError("time_multiplier must be one of 1.0, 1.25, 1.5, 2.0.")
    lang = str(payload.get("preferred_language", "en")).strip() or "en"
    if lang not in {"en", "kn", "hi"}:
        raise ValueError("preferred_language must be 'en', 'kn', or 'hi'.")

    values = {
        "time_multiplier": mult,
        "dyslexia_font": bool(payload.get("dyslexia_font", False)),
        "high_contrast": bool(payload.get("high_contrast", False)),
        "screen_reader_mode": bool(payload.get("screen_reader_mode", False)),
        "text_first_no_audio": bool(payload.get("text_first_no_audio", True)),
        "reduced_cognitive_load": bool(payload.get("reduced_cognitive_load", False)),
        "preferred_language": lang,
    }
    existing = conn.execute(
        select(db.accessibility_profiles.c.id).where(db.accessibility_profiles.c.learner_id == learner_id)
    ).scalar_one_or_none()
    if existing:
        conn.execute(
            db.accessibility_profiles.update()
            .where(db.accessibility_profiles.c.id == existing)
            .values(**values)
        )
    else:
        conn.execute(
            db.accessibility_profiles.insert().values(
                id=f"ACC-{uuid.uuid4().hex[:12]}",
                learner_id=learner_id,
                **values,
            )
        )
    return get_or_default_accessibility_profile(conn, learner_id)


def format_accessible_challenge(challenge: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Enrich a public challenge payload with structured screen-reader chunks and adjusted timing."""
    base_minutes = int(challenge.get("estimated_minutes", 5))
    adjusted_minutes = round(base_minutes * float(profile.get("time_multiplier", 1.0)), 1)
    prompt = challenge.get("prompt", "")
    steps = [line.strip() for line in prompt.splitlines() if line.strip()]
    return {
        **challenge,
        "adjusted_estimated_minutes": adjusted_minutes,
        "accessibility_applied": {
            "time_multiplier": profile.get("time_multiplier", 1.0),
            "screen_reader_steps": steps if profile.get("screen_reader_mode") else None,
            "reduced_cognitive_load": bool(profile.get("reduced_cognitive_load")),
            "text_first_no_audio": bool(profile.get("text_first_no_audio", True)),
        },
    }
