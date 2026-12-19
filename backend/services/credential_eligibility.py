"""Strict evidence-based credential eligibility engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db
from backend.services.crypto_keys import canonical_json_bytes, sha256_hex


@dataclass(frozen=True)
class EligibilityConfig:
    min_proficiency_level: int = 1
    min_confirmed_evidence_count: int = 2
    min_confidence: float = 0.65


def evaluate_learner_eligibility(
    conn: Connection,
    *,
    learner_id: str,
    config: EligibilityConfig | None = None,
) -> dict[str, Any]:
    """
    Evaluate credential eligibility across all skills for a learner.

    Excludes resume claims, completed learning resources, ATS scores,
    single-item attempts, and limited-confidence fallback evaluations.
    """
    cfg = config or EligibilityConfig()

    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
    }

    profiles_by_skill = {
        r["skill_id"]: dict(r)
        for r in conn.execute(
            select(
                db.learner_skills.c.skill_id,
                db.learner_skills.c.estimated_level,
                db.learner_skills.c.confidence,
                db.learner_skills.c.evidence_count,
                db.learner_skills.c.explanation,
            ).where(db.learner_skills.c.learner_id == learner_id)
        ).mappings()
    }

    # Gather confirmed vs provisional evidence per skill
    confirmed_ev_by_skill: dict[str, list[dict[str, Any]]] = {}
    provisional_ev_by_skill: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(
        select(
            db.evidence.c.id.label("evidence_id"),
            db.evidence.c.skill_id,
            db.evidence.c.level,
            db.evidence.c.created_at,
            db.attempts.c.id.label("attempt_id"),
            db.attempts.c.session_id,
            db.assignments.c.difficulty,
            db.feedback.c.rubric,
        )
        .select_from(
            db.evidence.join(db.attempts, db.evidence.c.attempt_id == db.attempts.c.id)
            .join(db.sessions, db.attempts.c.session_id == db.sessions.c.id)
            .join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id)
            .join(db.feedback, db.feedback.c.attempt_id == db.attempts.c.id)
        )
        .where(db.sessions.c.learner_id == learner_id)
        .order_by(db.evidence.c.created_at)
    ).mappings():
        rubric = r["rubric"] or {}
        review_status = rubric.get("review_status", "evaluated")
        entry = {
            "evidence_id": r["evidence_id"],
            "attempt_id": r["attempt_id"],
            "session_id": r["session_id"],
            "difficulty": float(r["difficulty"]),
            "evaluation_method": rubric.get("evaluation_method", "unknown"),
            "review_status": review_status,
        }
        if review_status in {"limited_confidence_fallback", "pending_ai_review_fallback"}:
            provisional_ev_by_skill.setdefault(r["skill_id"], []).append(entry)
        else:
            confirmed_ev_by_skill.setdefault(r["skill_id"], []).append(entry)

    # Check unresolved integrity flags per session
    flagged_sessions = set(
        conn.scalars(
            select(db.integrity_flags.c.session_id)
            .select_from(db.integrity_flags.join(db.sessions, db.integrity_flags.c.session_id == db.sessions.c.id))
            .where(db.sessions.c.learner_id == learner_id, db.integrity_flags.c.review_status == "pending_review")
        )
    )

    # Resume claims (never qualify on their own)
    latest_resume_id = conn.execute(
        select(db.resumes.c.id).where(db.resumes.c.learner_id == learner_id).order_by(db.resumes.c.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    resume_claimed = set()
    if latest_resume_id:
        resume_claimed = set(
            conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == latest_resume_id))
        )

    all_relevant_skills = sorted(set(profiles_by_skill) | set(confirmed_ev_by_skill) | set(provisional_ev_by_skill) | resume_claimed)
    results: list[dict[str, Any]] = []

    for sid in all_relevant_skills:
        sk = skills_by_id.get(sid, {"id": sid, "name": sid, "category": "Unknown"})
        prof = profiles_by_skill.get(sid)
        conf_evs = confirmed_ev_by_skill.get(sid, [])
        prov_evs = provisional_ev_by_skill.get(sid, [])
        missing: list[str] = []

        if not prof or not conf_evs:
            if prov_evs:
                missing.append("Provisional fallback assessments do not qualify; complete reliable objective or live AI assessment.")
            elif sid in resume_claimed:
                missing.append("Resume claims alone do not qualify; complete practical assessment.")
            else:
                missing.append("Insufficient confirmed assessment evidence.")
            results.append({
                "skill_id": sid,
                "skill_name": sk["name"],
                "eligible": False,
                "status": "provisional_only" if prov_evs else "insufficient_evidence",
                "confirmed_level": 0,
                "confirmed_evidence_count": 0,
                "provisional_evidence_count": len(prov_evs),
                "confidence": 0.0,
                "evidence_ids": [],
                "evidence_digest": None,
                "missing_requirements": missing,
            })
            continue

        est_level = int(prof["estimated_level"])
        confidence = float(prof["confidence"])
        conf_count = len(conf_evs)

        if est_level < cfg.min_proficiency_level:
            missing.append(f"Confirmed proficiency level must be >= {cfg.min_proficiency_level} (current: {est_level}).")
        if conf_count < cfg.min_confirmed_evidence_count:
            missing.append(f"Requires at least {cfg.min_confirmed_evidence_count} confirmed assessments (current: {conf_count}).")
        if confidence < cfg.min_confidence:
            missing.append(f"Evidence confidence {confidence:.2f} is below required {cfg.min_confidence:.2f}.")

        has_pending_flag = any(e["session_id"] in flagged_sessions for e in conf_evs)
        if has_pending_flag:
            missing.append("Pending integrity review on an assessment session; complete review or reassessment.")

        eligible = len(missing) == 0
        ev_ids = sorted(e["evidence_id"] for e in conf_evs)
        ev_digest = sha256_hex(canonical_json_bytes({"evidence_ids": ev_ids, "level": est_level}))

        results.append({
            "skill_id": sid,
            "skill_name": sk["name"],
            "eligible": eligible,
            "status": "eligible" if eligible else ("review_required" if has_pending_flag else "insufficient_evidence"),
            "confirmed_level": est_level,
            "confirmed_evidence_count": conf_count,
            "provisional_evidence_count": len(prov_evs),
            "confidence": confidence,
            "evidence_ids": ev_ids,
            "evidence_digest": ev_digest,
            "missing_requirements": missing,
        })

    return {
        "learner_id": learner_id,
        "rules": {
            "min_proficiency_level": cfg.min_proficiency_level,
            "min_confirmed_evidence_count": cfg.min_confirmed_evidence_count,
            "min_confidence": cfg.min_confidence,
            "excludes_resume_claims": True,
            "excludes_learning_completion": True,
            "excludes_provisional_fallbacks": True,
        },
        "skills": results,
        "eligible_count": sum(1 for r in results if r["eligible"]),
    }
