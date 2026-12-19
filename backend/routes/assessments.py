"""REST API endpoints for adaptive multilingual AI skill assessments."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import func, select
from werkzeug.exceptions import BadRequest, Conflict, Forbidden, NotFound

from backend.algorithms.adaptive_engine import (
    SESSION_MODES,
    aggregate_skill_proficiency,
    build_challenge_pool,
    initialize_session_state,
    select_next_challenge,
    update_adaptation_after_attempt,
)
from backend.models import schema as db
from backend.services.ai_evaluator import (
    EVALUATOR_VERSION,
    AnswerEvaluationError,
    get_evaluator,
)
from backend.services.integrity import check_sample_similarity, is_session_expired
from backend.services.rag_context import build_learner_rag_context

assessments_api = Blueprint("assessments", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_SESSION_RE = re.compile(r"AS-[0-9a-f]{12}")
_ALLOWED_LANGUAGES = {"en", "kn"}
_SESSION_TTL_HOURS = 2


def _engine():
    return current_app.extensions["database"]


def _validate_learner_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    return raw


def _validate_session_id(raw: str) -> str:
    if not _SESSION_RE.fullmatch(raw):
        raise BadRequest("Invalid assessment session ID.")
    return raw


def _validate_language(raw: Any) -> str:
    if raw is None or raw == "":
        return "en"
    if not isinstance(raw, str) or raw not in _ALLOWED_LANGUAGES:
        raise BadRequest("Unsupported language; allowed values are 'en' or 'kn'.")
    return raw


def _get_mock_learner(conn, learner_id: str) -> dict[str, Any]:
    row = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
        .where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Learner not found.")
    return dict(row)


def _authorize_session(conn, session_id: str, learner_id: str | None) -> dict[str, Any]:
    row = conn.execute(
        select(db.sessions, db.learners.c.is_mock)
        .select_from(db.sessions.join(db.learners, db.sessions.c.learner_id == db.learners.c.id))
        .where(db.sessions.c.id == session_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Assessment session not found.")
    if not learner_id or not _LEARNER_RE.fullmatch(learner_id) or row["learner_id"] != learner_id:
        raise Forbidden("Access restricted to the owning synthetic demo learner.")
    return dict(row)


def _load_pool(conn):
    items = [
        dict(r)
        for r in conn.execute(
            select(
                db.questions.c.id,
                db.questions.c.skill_id,
                db.questions.c.kind,
                db.questions.c.prompt,
                db.questions.c.answer_key,
                db.questions.c.difficulty,
            )
        ).mappings()
    ]
    return build_challenge_pool(items)


def _public_challenge(challenge: dict[str, Any], *, ordinal: int, language: str, reason: str) -> dict[str, Any]:
    """Strip hidden answer keys, expected evidence, and grading rubrics before sending to client."""
    prompt = challenge["prompt_kn"] if language == "kn" else challenge["prompt_en"]
    return {
        "ordinal": ordinal,
        "item_id": challenge["id"],
        "skill_id": challenge["skill_id"],
        "challenge_type": challenge["challenge_type"],
        "difficulty": challenge["difficulty"],
        "difficulty_tier": challenge["difficulty_tier"],
        "prompt": prompt,
        "estimated_minutes": challenge["estimated_minutes"],
        "selection_reason": reason,
        "static_evaluation_note": "Code answers are evaluated statically; arbitrary code is never executed on the server.",
    }


def _recompute_learner_skill_profile(conn, learner_id: str, skill_id: str) -> dict[str, Any]:
    rows = conn.execute(
        select(db.attempts.c.score, db.assignments.c.difficulty)
        .select_from(
            db.attempts.join(db.sessions, db.attempts.c.session_id == db.sessions.c.id)
            .join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id)
        )
        .where(
            db.sessions.c.learner_id == learner_id,
            db.assignments.c.skill_id == skill_id,
            db.attempts.c.score.is_not(None),
        )
        .order_by(db.attempts.c.created_at)
    ).mappings().all()

    scores = [int(round(r["score"])) for r in rows]
    diffs = [float(r["difficulty"]) for r in rows]
    level, confidence, explanation = aggregate_skill_proficiency(scores, diffs)

    existing = conn.execute(
        select(db.learner_skills.c.id).where(
            db.learner_skills.c.learner_id == learner_id,
            db.learner_skills.c.skill_id == skill_id,
        )
    ).scalar_one_or_none()

    if existing:
        conn.execute(
            db.learner_skills.update()
            .where(db.learner_skills.c.id == existing)
            .values(
                estimated_level=level,
                confidence=confidence,
                evidence_count=len(scores),
                explanation=explanation,
            )
        )
    else:
        conn.execute(
            db.learner_skills.insert().values(
                id=f"LSP-{uuid.uuid4().hex[:12]}",
                learner_id=learner_id,
                skill_id=skill_id,
                estimated_level=level,
                confidence=confidence,
                evidence_count=len(scores),
                explanation=explanation,
            )
        )
    return {
        "skill_id": skill_id,
        "estimated_level": level,
        "confidence": confidence,
        "evidence_count": len(scores),
        "explanation": explanation,
    }


@assessments_api.post("/assessments/start")
def start_assessment():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = _validate_learner_id(payload.get("learner_id"))
    role_id = payload.get("role_id")
    if role_id is not None:
        if not isinstance(role_id, str) or not _ROLE_RE.fullmatch(role_id):
            raise BadRequest("Invalid role_id format.")
    skill_id = payload.get("skill_id")
    if skill_id is not None:
        if not isinstance(skill_id, str) or not _SKILL_RE.fullmatch(skill_id):
            raise BadRequest("Invalid skill_id format.")

    mode = payload.get("mode", "standard")
    if mode not in SESSION_MODES:
        raise BadRequest("Invalid mode; expected 'quick', 'standard', or 'deep'.")
    max_challenges = SESSION_MODES[mode]
    language = _validate_language(payload.get("language"))

    with _engine().begin() as conn:
        learner = _get_mock_learner(conn, learner_id)
        effective_role = role_id if (role_id is not None or skill_id is None) else None
        if effective_role is None and skill_id is None:
            effective_role = learner.get("target_role")

        required_skills: list[str] = []
        if effective_role:
            role_exists = conn.execute(select(db.roles.c.id).where(db.roles.c.id == effective_role)).scalar_one_or_none()
            if not role_exists:
                raise NotFound("Job role not found.")
            required_skills = list(
                conn.scalars(
                    select(db.requirements.c.skill_id)
                    .where(db.requirements.c.role_id == effective_role)
                    .order_by(db.requirements.c.skill_id)
                )
            )
        if skill_id:
            sk_exists = conn.execute(select(db.skills.c.id).where(db.skills.c.id == skill_id)).scalar_one_or_none()
            if not sk_exists:
                raise NotFound("Skill not found.")

        # Pull latest resume-claimed skills (if any) to prioritize unverified claims
        latest_resume_id = conn.execute(
            select(db.resumes.c.id)
            .where(db.resumes.c.learner_id == learner_id)
            .order_by(db.resumes.c.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        resume_claimed: set[str] = set()
        if latest_resume_id:
            resume_claimed = set(
                conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == latest_resume_id))
            )

        existing_ev = {
            r["skill_id"]: dict(r)
            for r in conn.execute(
                select(db.learner_skills.c.skill_id, db.learner_skills.c.estimated_level)
                .where(db.learner_skills.c.learner_id == learner_id)
            ).mappings()
        }

        state = initialize_session_state(
            required_skill_ids=required_skills,
            resume_claimed_ids=resume_claimed,
            existing_evidence=existing_ev,
            target_skill_id=skill_id,
        )
        by_id, by_skill = _load_pool(conn)
        first_challenge, reason = select_next_challenge(state, by_id, by_skill)
        if first_challenge is None:
            raise BadRequest("No challenges available for selection.")

        session_id = f"AS-{uuid.uuid4().hex[:12]}"
        expires_at = datetime.now(timezone.utc) + timedelta(hours=_SESSION_TTL_HOURS)

        conn.execute(
            db.sessions.insert().values(
                id=session_id,
                learner_id=learner_id,
                language=language,
                target_role_id=effective_role,
                target_skill_id=skill_id,
                mode=mode,
                max_challenges=max_challenges,
                status="active",
                expires_at=expires_at,
                completed_at=None,
                state_json=state,
            )
        )
        conn.execute(
            db.assignments.insert().values(
                id=f"AA-{uuid.uuid4().hex[:12]}",
                session_id=session_id,
                ordinal=1,
                challenge_id=first_challenge["id"],
                source_kind=first_challenge["source_kind"],
                skill_id=first_challenge["skill_id"],
                challenge_type=first_challenge["challenge_type"],
                difficulty=first_challenge["difficulty"],
                selection_reason=reason,
                status="assigned",
            )
        )

        return {
            "data": {
                "session_id": session_id,
                "learner_id": learner_id,
                "language": language,
                "mode": mode,
                "max_challenges": max_challenges,
                "target_role_id": effective_role,
                "target_skill_id": skill_id,
                "status": "active",
                "expires_at": expires_at.isoformat(),
                "next_challenge": _public_challenge(first_challenge, ordinal=1, language=language, reason=reason),
            }
        }, 201


@assessments_api.get("/assessments/<session_id>")
def get_assessment_session(session_id: str):
    _validate_session_id(session_id)
    learner_id = request.args.get("learner_id")
    with _engine().connect() as conn:
        row = _authorize_session(conn, session_id, learner_id)
        completed_count = conn.scalar(
            select(func.count()).select_from(db.attempts).where(db.attempts.c.session_id == session_id)
        ) or 0
        assigned = [
            dict(r)
            for r in conn.execute(
                select(
                    db.assignments.c.ordinal,
                    db.assignments.c.challenge_id,
                    db.assignments.c.skill_id,
                    db.assignments.c.challenge_type,
                    db.assignments.c.difficulty,
                    db.assignments.c.selection_reason,
                    db.assignments.c.status,
                )
                .where(db.assignments.c.session_id == session_id)
                .order_by(db.assignments.c.ordinal)
            ).mappings()
        ]
        expires_at = row["expires_at"].isoformat() if hasattr(row["expires_at"], "isoformat") else str(row["expires_at"])
        return {
            "data": {
                "session_id": row["id"],
                "learner_id": row["learner_id"],
                "language": row["language"],
                "mode": row["mode"],
                "max_challenges": row["max_challenges"],
                "completed_count": completed_count,
                "status": "expired" if row["status"] == "active" and is_session_expired(row["expires_at"]) else row["status"],
                "expires_at": expires_at,
                "assignments": assigned,
                "drafts": (row["state_json"] or {}).get("drafts", {}),
            }
        }


@assessments_api.get("/assessments/<session_id>/next")
def get_next_challenge(session_id: str):
    _validate_session_id(session_id)
    learner_id = request.args.get("learner_id")
    with _engine().begin() as conn:
        row = _authorize_session(conn, session_id, learner_id)
        if row["status"] == "completed":
            raise Conflict("Assessment session is already completed.")
        if is_session_expired(row["expires_at"]):
            conn.execute(db.sessions.update().where(db.sessions.c.id == session_id).values(status="expired"))
            raise Conflict("Assessment session has expired.")

        by_id, by_skill = _load_pool(conn)

        # Resume existing unassigned/unsubmitted challenge if present
        pending = conn.execute(
            select(db.assignments)
            .where(db.assignments.c.session_id == session_id, db.assignments.c.status == "assigned")
            .order_by(db.assignments.c.ordinal)
        ).mappings().first()
        if pending is not None:
            ch = by_id[pending["challenge_id"]]
            return {
                "data": {
                    "session_id": session_id,
                    "complete": False,
                    "challenge": _public_challenge(ch, ordinal=pending["ordinal"], language=row["language"], reason=pending["selection_reason"]),
                }
            }

        total_assigned = conn.scalar(
            select(func.count()).select_from(db.assignments).where(db.assignments.c.session_id == session_id)
        ) or 0
        if total_assigned >= row["max_challenges"]:
            return {"data": {"session_id": session_id, "complete": True, "challenge": None}}

        state = dict(row["state_json"] or {})
        picked, reason = select_next_challenge(state, by_id, by_skill)
        if picked is None:
            return {"data": {"session_id": session_id, "complete": True, "challenge": None}}

        next_ord = total_assigned + 1
        conn.execute(
            db.assignments.insert().values(
                id=f"AA-{uuid.uuid4().hex[:12]}",
                session_id=session_id,
                ordinal=next_ord,
                challenge_id=picked["id"],
                source_kind=picked["source_kind"],
                skill_id=picked["skill_id"],
                challenge_type=picked["challenge_type"],
                difficulty=picked["difficulty"],
                selection_reason=reason,
                status="assigned",
            )
        )
        conn.execute(db.sessions.update().where(db.sessions.c.id == session_id).values(state_json=state))
        return {
            "data": {
                "session_id": session_id,
                "complete": False,
                "challenge": _public_challenge(picked, ordinal=next_ord, language=row["language"], reason=reason),
            }
        }


@assessments_api.post("/assessments/<session_id>/submit")
def submit_answer(session_id: str):
    _validate_session_id(session_id)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = payload.get("learner_id")
    item_id = payload.get("item_id")
    response_text = payload.get("response")
    client_attempt_id = payload.get("client_attempt_id")
    save_draft = bool(payload.get("save_draft", False))

    if not isinstance(item_id, str) or not item_id.strip():
        raise BadRequest("item_id is required.")
    if not isinstance(response_text, str):
        raise BadRequest("response must be a string.")

    with _engine().begin() as conn:
        row = _authorize_session(conn, session_id, learner_id)
        if row["status"] == "completed":
            raise Conflict("Assessment session is already completed.")
        if is_session_expired(row["expires_at"]):
            conn.execute(db.sessions.update().where(db.sessions.c.id == session_id).values(status="expired"))
            raise Conflict("Assessment session has expired.")

        language = _validate_language(payload.get("language")) if payload.get("language") else row["language"]

        # Draft restoration support for low-connectivity learners
        if save_draft:
            state = dict(row["state_json"] or {})
            drafts = dict(state.get("drafts", {}))
            drafts[item_id] = response_text[:8000]
            state["drafts"] = drafts
            conn.execute(db.sessions.update().where(db.sessions.c.id == session_id).values(state_json=state))
            return {"data": {"session_id": session_id, "item_id": item_id, "draft_saved": True}}

        # Idempotency check via client_attempt_id
        if client_attempt_id:
            prior = conn.execute(
                select(db.attempts).where(
                    db.attempts.c.session_id == session_id,
                    db.attempts.c.client_attempt_id == str(client_attempt_id),
                )
            ).mappings().first()
            if prior is not None:
                if prior["item_id"] == item_id and prior["response"] == response_text:
                    fb = conn.execute(select(db.assessment_feedback if hasattr(db, "assessment_feedback") else db.feedback).where(db.feedback.c.attempt_id == prior["id"])).mappings().first()
                    return {
                        "data": {
                            "attempt_id": prior["id"],
                            "idempotent_replay": True,
                            "evaluation": fb["rubric"] if fb else {},
                        }
                    }, 200
                raise Conflict("Conflicting submission for existing client_attempt_id.")

        # Verify item is assigned to this session
        assignment = conn.execute(
            select(db.assignments).where(
                db.assignments.c.session_id == session_id,
                db.assignments.c.challenge_id == item_id,
            )
        ).mappings().first()
        if assignment is None:
            raise Forbidden("Challenge is not assigned to this assessment session.")
        if assignment["status"] == "submitted":
            raise Conflict("Duplicate submission for this challenge is not permitted.")

        by_id, by_skill = _load_pool(conn)
        challenge = by_id[item_id]

        evaluator = get_evaluator()
        prompt_text = challenge["prompt_kn"] if language == "kn" else challenge["prompt_en"]
        try:
            evaluation = evaluator.evaluate(
                prompt=prompt_text,
                answer=response_text,
                expected_evidence=challenge.get("expected_evidence", []),
                difficulty=challenge["difficulty"],
                rubric=challenge.get("rubric", {}),
                language=language,
                challenge_type=challenge["challenge_type"],
                answer_key=challenge.get("answer_key"),
            )
        except AnswerEvaluationError as exc:
            return {"error": {"code": exc.status_code, "message": exc.message}}, exc.status_code

        attempt_id = f"AT-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.attempts.insert().values(
                id=attempt_id,
                session_id=session_id,
                item_id=item_id,
                assignment_id=assignment["id"],
                client_attempt_id=str(client_attempt_id) if client_attempt_id else None,
                language=language,
                response=response_text,
                score=float(evaluation["score"]),
            )
        )
        conn.execute(
            db.assignments.update().where(db.assignments.c.id == assignment["id"]).values(status="submitted")
        )
        conn.execute(
            db.feedback.insert().values(
                id=f"AF-{uuid.uuid4().hex[:12]}",
                attempt_id=attempt_id,
                rubric=evaluation,
                evaluator_version=EVALUATOR_VERSION,
            )
        )

        # Optional integrity similarity check (separate from proficiency)
        sample_texts = list(conn.scalars(select(db.answers.c.answer_text)))
        sim_flag = check_sample_similarity(response_text, sample_texts)
        if sim_flag:
            conn.execute(
                db.integrity_flags.insert().values(
                    id=f"IF-{uuid.uuid4().hex[:12]}",
                    session_id=session_id,
                    attempt_id=attempt_id,
                    flag_type=sim_flag["flag_type"],
                    severity=sim_flag["severity"],
                    details=sim_flag["details"],
                    review_status="pending_review",
                )
            )

        # Update learner skill profile & create demonstrated evidence + progression
        skill_profile = _recompute_learner_skill_profile(conn, row["learner_id"], challenge["skill_id"])
        evidence_id = f"EV-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.evidence.insert().values(
                id=evidence_id,
                attempt_id=attempt_id,
                skill_id=challenge["skill_id"],
                level=skill_profile["estimated_level"],
                confidence=skill_profile["confidence"],
                evidence_count=skill_profile["evidence_count"],
                explanation=skill_profile["explanation"],
            )
        )
        conn.execute(
            db.progress.insert().values(
                id=f"SP-{uuid.uuid4().hex[:12]}",
                evidence_id=evidence_id,
                learner_id=row["learner_id"],
                skill_id=challenge["skill_id"],
                level=skill_profile["estimated_level"],
                confidence=skill_profile["confidence"],
                explanation=skill_profile["explanation"],
            )
        )

        # Adapt difficulty and select next challenge if below session limit
        state = dict(row["state_json"] or {})
        state.get("drafts", {}).pop(item_id, None)
        updated_skill_state = update_adaptation_after_attempt(state, challenge=challenge, score=evaluation["score"])

        submitted_count = conn.scalar(
            select(func.count()).select_from(db.attempts).where(db.attempts.c.session_id == session_id)
        ) or 0

        next_challenge_payload = None
        complete = submitted_count >= row["max_challenges"]
        if complete:
            conn.execute(
                db.sessions.update()
                .where(db.sessions.c.id == session_id)
                .values(status="completed", completed_at=datetime.now(timezone.utc), state_json=state)
            )
        else:
            picked, reason = select_next_challenge(state, by_id, by_skill)
            if picked is None:
                complete = True
                conn.execute(
                    db.sessions.update()
                    .where(db.sessions.c.id == session_id)
                    .values(status="completed", completed_at=datetime.now(timezone.utc), state_json=state)
                )
            else:
                next_ord = submitted_count + 1
                conn.execute(
                    db.assignments.insert().values(
                        id=f"AA-{uuid.uuid4().hex[:12]}",
                        session_id=session_id,
                        ordinal=next_ord,
                        challenge_id=picked["id"],
                        source_kind=picked["source_kind"],
                        skill_id=picked["skill_id"],
                        challenge_type=picked["challenge_type"],
                        difficulty=picked["difficulty"],
                        selection_reason=reason,
                        status="assigned",
                    )
                )
                conn.execute(db.sessions.update().where(db.sessions.c.id == session_id).values(state_json=state))
                next_challenge_payload = _public_challenge(picked, ordinal=next_ord, language=language, reason=reason)

        return {
            "data": {
                "attempt_id": attempt_id,
                "evidence_id": evidence_id,
                "evaluation": evaluation,
                "adaptation": {
                    "skill_id": challenge["skill_id"],
                    "new_target_difficulty": updated_skill_state["target_difficulty"],
                    "reason": updated_skill_state["last_reason"],
                },
                "skill_profile_update": skill_profile,
                "complete": complete,
                "next_challenge": next_challenge_payload,
            }
        }


@assessments_api.post("/assessments/<session_id>/complete")
def complete_assessment(session_id: str):
    _validate_session_id(session_id)
    payload = request.get_json(silent=True) or {}
    learner_id = payload.get("learner_id") if isinstance(payload, dict) else None
    if not learner_id:
        learner_id = request.args.get("learner_id")

    with _engine().begin() as conn:
        row = _authorize_session(conn, session_id, learner_id)
        if row["status"] != "completed":
            conn.execute(
                db.sessions.update()
                .where(db.sessions.c.id == session_id)
                .values(status="completed", completed_at=datetime.now(timezone.utc))
            )
        completed_count = conn.scalar(
            select(func.count()).select_from(db.attempts).where(db.attempts.c.session_id == session_id)
        ) or 0
        return {
            "data": {
                "session_id": session_id,
                "status": "completed",
                "completed_challenges": completed_count,
                "max_challenges": row["max_challenges"],
            }
        }


@assessments_api.get("/assessments/<session_id>/results")
def get_assessment_results(session_id: str):
    _validate_session_id(session_id)
    learner_id = request.args.get("learner_id")
    with _engine().connect() as conn:
        row = _authorize_session(conn, session_id, learner_id)
        attempts_rows = [
            dict(r)
            for r in conn.execute(
                select(
                    db.attempts.c.id.label("attempt_id"),
                    db.attempts.c.item_id,
                    db.attempts.c.language,
                    db.attempts.c.score,
                    db.assignments.c.skill_id,
                    db.assignments.c.difficulty,
                    db.assignments.c.challenge_type,
                    db.assignments.c.selection_reason,
                    db.feedback.c.rubric.label("evaluation"),
                )
                .select_from(
                    db.attempts.join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id)
                    .join(db.feedback, db.feedback.c.attempt_id == db.attempts.c.id)
                )
                .where(db.attempts.c.session_id == session_id)
                .order_by(db.assignments.c.ordinal)
            ).mappings()
        ]
        flags = [
            dict(r)
            for r in conn.execute(
                select(db.integrity_flags.c.id, db.integrity_flags.c.flag_type, db.integrity_flags.c.severity,
                       db.integrity_flags.c.details, db.integrity_flags.c.review_status)
                .where(db.integrity_flags.c.session_id == session_id)
            ).mappings()
        ]
        return {
            "data": {
                "session_id": session_id,
                "learner_id": row["learner_id"],
                "status": row["status"],
                "mode": row["mode"],
                "target_role_id": row["target_role_id"],
                "attempts": attempts_rows,
                "selection_log": (row["state_json"] or {}).get("selection_log", []),
                "integrity_flags": flags,
            }
        }


@assessments_api.get("/learners/<learner_id>/skills")
def get_learner_skills(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        demonstrated = [
            dict(r)
            for r in conn.execute(
                select(
                    db.learner_skills.c.skill_id,
                    db.skills.c.name,
                    db.learner_skills.c.estimated_level,
                    db.learner_skills.c.confidence,
                    db.learner_skills.c.evidence_count,
                    db.learner_skills.c.explanation,
                )
                .select_from(db.learner_skills.join(db.skills, db.learner_skills.c.skill_id == db.skills.c.id))
                .where(db.learner_skills.c.learner_id == learner_id)
                .order_by(db.learner_skills.c.skill_id)
            ).mappings()
        ]

        latest_resume_id = conn.execute(
            select(db.resumes.c.id)
            .where(db.resumes.c.learner_id == learner_id)
            .order_by(db.resumes.c.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        resume_claimed = []
        if latest_resume_id:
            resume_claimed = [
                dict(r)
                for r in conn.execute(
                    select(db.resume_skills.c.skill_id, db.skills.c.name, db.resume_skills.c.status)
                    .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
                    .where(db.resume_skills.c.resume_id == latest_resume_id)
                    .order_by(db.resume_skills.c.skill_id)
                ).mappings()
            ]

        self_claimed = list(
            conn.scalars(select(db.claims.c.skill_id).where(db.claims.c.learner_id == learner_id).order_by(db.claims.c.skill_id))
        )

        return {
            "data": {
                "learner_id": learner_id,
                "demonstrated_skills": demonstrated,
                "resume_claimed_skills": resume_claimed,
                "self_claimed_skills": self_claimed,
                "rag_context": build_learner_rag_context(conn, learner_id=learner_id),
            }
        }


@assessments_api.get("/learners/<learner_id>/progress")
def get_learner_progress(learner_id: str):
    _validate_learner_id(learner_id)
    skill_filter = request.args.get("skill_id")
    if skill_filter is not None and not _SKILL_RE.fullmatch(skill_filter):
        raise BadRequest("Invalid skill_id format.")

    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        q = (
            select(
                db.progress.c.id,
                db.progress.c.evidence_id,
                db.progress.c.skill_id,
                db.skills.c.name,
                db.progress.c.level,
                db.progress.c.confidence,
                db.progress.c.explanation,
                db.progress.c.created_at,
            )
            .select_from(db.progress.join(db.skills, db.progress.c.skill_id == db.skills.c.id))
            .where(db.progress.c.learner_id == learner_id)
        )
        if skill_filter:
            q = q.where(db.progress.c.skill_id == skill_filter)
        rows = [
            {
                **dict(r),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(q.order_by(db.progress.c.created_at.desc(), db.progress.c.id)).mappings()
        ]
        return {"data": {"learner_id": learner_id, "events": rows}}


@assessments_api.get("/learners/<learner_id>/assessments")
def list_learner_assessments(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        rows = [
            {
                **dict(r),
                "expires_at": r["expires_at"].isoformat() if hasattr(r["expires_at"], "isoformat") else str(r["expires_at"]),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(
                    db.sessions.c.id.label("session_id"),
                    db.sessions.c.language,
                    db.sessions.c.target_role_id,
                    db.sessions.c.target_skill_id,
                    db.sessions.c.mode,
                    db.sessions.c.max_challenges,
                    db.sessions.c.status,
                    db.sessions.c.expires_at,
                    db.sessions.c.created_at,
                )
                .where(db.sessions.c.learner_id == learner_id)
                .order_by(db.sessions.c.created_at.desc(), db.sessions.c.id)
                .limit(50)
            ).mappings()
        ]
        return {"data": rows}
