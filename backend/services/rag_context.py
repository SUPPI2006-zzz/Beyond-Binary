"""Reusable RAG context-building interface for future Phase 7 chatbot integration."""
from __future__ import annotations

from typing import Any
from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db


def build_resume_rag_context(
    conn: Connection,
    *,
    resume_id: str,
    learner_id: str,
    role_id: str | None = None,
) -> dict[str, Any] | None:
    """
    Build sanitized, learner-authorized structured context for future RAG answers.

    Excludes raw resume text, personal identifiers, assessment answer keys,
    passwords, and credentials.
    """
    analysis = conn.execute(
        select(
            db.resumes.c.id,
            db.resumes.c.learner_id,
            db.resumes.c.language,
            db.resumes.c.target_role_id,
            db.resumes.c.overall_score,
            db.resumes.c.score_breakdown,
            db.resumes.c.recommendations,
            db.resumes.c.algorithm_version,
            db.resumes.c.created_at,
        )
        .select_from(db.resumes.join(db.learners, db.resumes.c.learner_id == db.learners.c.id))
        .where(
            db.resumes.c.id == resume_id,
            db.resumes.c.learner_id == learner_id,
            db.learners.c.is_mock.is_(True),
        )
    ).mappings().one_or_none()

    if analysis is None:
        return None

    claimed_skills = [
        dict(r)
        for r in conn.execute(
            select(db.resume_skills.c.skill_id, db.skills.c.name, db.resume_skills.c.status)
            .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
            .where(db.resume_skills.c.resume_id == resume_id)
            .order_by(db.resume_skills.c.skill_id)
        ).mappings()
    ]

    effective_role_id = role_id or analysis["target_role_id"]
    role_match = None
    role_requirements: list[dict[str, Any]] = []
    if effective_role_id:
        match_row = conn.execute(
            select(
                db.resume_role_matches.c.role_id,
                db.resume_role_matches.c.score,
                db.resume_role_matches.c.matched_skills,
                db.resume_role_matches.c.missing_skills,
                db.resume_role_matches.c.breakdown,
                db.resume_role_matches.c.recommendations,
            ).where(
                db.resume_role_matches.c.resume_id == resume_id,
                db.resume_role_matches.c.role_id == effective_role_id,
            )
        ).mappings().one_or_none()
        if match_row:
            role_match = dict(match_row)

        role_requirements = [
            dict(r)
            for r in conn.execute(
                select(db.requirements.c.skill_id, db.skills.c.name, db.requirements.c.min_level)
                .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
                .where(db.requirements.c.role_id == effective_role_id)
                .order_by(db.requirements.c.skill_id)
            ).mappings()
        ]

    return {
        "context_type": "authorized_learner_resume_summary",
        "resume_id": analysis["id"],
        "learner_id": analysis["learner_id"],
        "language": analysis["language"],
        "target_role_id": effective_role_id,
        "overall_score": analysis["overall_score"],
        "algorithm_version": analysis["algorithm_version"],
        "claimed_skills": claimed_skills,
        "role_requirements": role_requirements,
        "role_match": role_match,
        "score_breakdown": analysis["score_breakdown"],
        "recommendations": analysis["recommendations"],
        "privacy_scope": "private_learner_context_only",
    }
