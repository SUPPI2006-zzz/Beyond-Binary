"""REST API endpoints for adaptive multilingual AI skill assessments."""
from __future__ import annotations

import ast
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
    build_assessment_schedule,
    build_challenge_pool,
    compute_topological_skill_order,
    generate_question_variant,
    initialize_session_state,
    search_questions_tfidf,
    select_next_challenge,
    update_adaptation_after_attempt,
)
from backend.algorithms.coding_analyzer import (
    CODING_PROBLEMS,
    SUPPORTED_CODING_LANGUAGES,
    analyze_coding_submission,
)
from backend.algorithms.proof_freshness import prioritize_freshness_queue
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.accessibility_engine import (
    format_accessible_challenge,
    get_or_default_accessibility_profile,
)
from backend.services.ai_evaluator import (
    EVALUATOR_VERSION,
    AnswerEvaluationError,
    get_evaluator,
)
from backend.services.evidence_receipts import compute_confidence_interval, issue_evidence_receipt
from backend.services.integrity import check_sample_similarity, is_session_expired
from backend.services.rag_context import build_learner_rag_context

assessments_api = Blueprint("assessments", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_SESSION_RE = re.compile(r"AS-[0-9a-f]{12}")
_ALLOWED_LANGUAGES = {"en", "kn", "hi"}
_SESSION_TTL_HOURS = 2
_EXTENDED_SESSION_MODES = {**SESSION_MODES, "targeted_reassessment": 3, "role_simulation": 4, "coding_round": 4}


def _engine():
    return current_app.extensions["database"]


def _validate_learner_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _validate_session_id(raw: str) -> str:
    if not _SESSION_RE.fullmatch(raw):
        raise BadRequest("Invalid assessment session ID.")
    return raw


def _validate_language(raw: Any) -> str:
    if raw is None or raw == "":
        return "en"
    if not isinstance(raw, str) or raw not in _ALLOWED_LANGUAGES:
        raise BadRequest("Unsupported language; allowed values are 'en', 'kn', or 'hi'.")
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
    enforce_learner_ownership(row["learner_id"])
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
    by_id, by_skill = build_challenge_pool(items)

    # Include active custom challenges authored in Role Challenge Studio
    studio_rows = conn.execute(
        select(db.role_challenges).where(db.role_challenges.c.status == "active")
    ).mappings().all()
    for sr in studio_rows:
        item = {
            "id": sr["id"],
            "skill_id": sr["skill_id"],
            "challenge_type": sr["challenge_type"],
            "difficulty": float(sr["difficulty"]),
            "difficulty_tier": "beginner" if sr["difficulty"] < -0.5 else ("advanced" if sr["difficulty"] > 0.8 else "intermediate"),
            "prompt_en": sr["prompt_en"],
            "prompt_kn": sr["prompt_kn"] or sr["prompt_en"],
            "expected_evidence": (sr["rubric_json"] or {}).get("expected_evidence", []),
            "rubric": sr["rubric_json"] or {"0": "Incomplete", "4": "Strong practical response"},
            "estimated_minutes": 8,
            "follow_up_ids": [],
            "source_kind": "role_challenge_studio",
            "answer_key": None,
        }
        by_id[item["id"]] = item
        by_skill.setdefault(item["skill_id"], []).append(item)
        by_skill[item["skill_id"]].sort(key=lambda x: (x["difficulty"], 0 if x["source_kind"] == "practical" else 1, x["id"]))

    return by_id, by_skill


def _analyze_code_ast_static(text: str, language: str = "python", problem_id: str | None = None) -> dict[str, Any]:
    """Static multi-language inspection without executing arbitrary untrusted code."""
    return analyze_coding_submission(text, language=language, problem_id=problem_id)


def _public_challenge(
    challenge: dict[str, Any],
    *,
    ordinal: int,
    language: str,
    reason: str,
    role_title: str | None = None,
    accessibility_profile: dict[str, Any] | None = None,
    variant_seed: str | None = None,
) -> dict[str, Any]:
    """Apply reproducible variant (when seeded) and strip hidden keys before sending to client."""
    active_ch = generate_question_variant(
        challenge,
        variant_seed=variant_seed,
        role_title=role_title,
        language=language,
    ) if variant_seed else challenge
    prompt = active_ch["prompt_kn"] if language == "kn" else active_ch["prompt_en"]
    if role_title and language == "en" and not variant_seed:
        prompt = f"[Role Variant · {role_title}]\n{prompt}"
    payload = {
        "ordinal": ordinal,
        "item_id": active_ch["id"],
        "skill_id": active_ch["skill_id"],
        "challenge_type": active_ch["challenge_type"],
        "question_format": active_ch.get("question_format") or active_ch["challenge_type"],
        "domain": active_ch.get("domain"),
        "options": active_ch.get("options"),
        "parsons_blocks": active_ch.get("parsons_blocks"),
        "slider_min": active_ch.get("slider_min"),
        "slider_max": active_ch.get("slider_max"),
        "slider_step": active_ch.get("slider_step"),
        "difficulty": active_ch["difficulty"],
        "difficulty_tier": active_ch["difficulty_tier"],
        "prompt": prompt,
        "estimated_minutes": active_ch["estimated_minutes"],
        "selection_reason": reason,
        "variant_applied": bool(variant_seed),
        "variant_seed": variant_seed,
        "static_evaluation_note": "Code answers are evaluated statically; arbitrary code is never executed on the server.",
    }
    if accessibility_profile:
        return format_accessible_challenge(payload, accessibility_profile)
    return payload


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
    if mode not in _EXTENDED_SESSION_MODES:
        raise BadRequest("Invalid mode; expected 'quick', 'standard', 'deep', 'targeted_reassessment', 'role_simulation', or 'coding_round'.")
    max_challenges = _EXTENDED_SESSION_MODES[mode]
    language = _validate_language(payload.get("language"))

    with _engine().begin() as conn:
        learner = _get_mock_learner(conn, learner_id)
        acc_profile = get_or_default_accessibility_profile(conn, learner_id)
        effective_role = role_id if (role_id is not None or skill_id is None) else None
        if effective_role is None and skill_id is None:
            effective_role = learner.get("target_role")

        required_skills: list[str] = []
        role_title: str | None = None
        if effective_role:
            role_row = conn.execute(select(db.roles.c.id, db.roles.c.title).where(db.roles.c.id == effective_role)).mappings().one_or_none()
            if not role_row:
                raise NotFound("Job role not found.")
            role_title = role_row["title"]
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

        skills_by_id = {
            r["id"]: dict(r)
            for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
        }
        prereq_edges = [
            (r["skill_id"], r["requires"])
            for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()
        ]
        prereq_rank = compute_topological_skill_order(skills_by_id, prereq_edges)

        raw_seed = payload.get("variant_seed")
        variant_seed = str(raw_seed).strip()[:40] if isinstance(raw_seed, str) and raw_seed.strip() else None
        topic_query = str(payload.get("topic_query") or payload.get("domain") or "").strip()

        by_id, by_skill = _load_pool(conn)
        preferred_ids: list[str] = []
        if mode == "role_simulation":
            domain_q = topic_query or "role_simulation"
            preferred_ids = [cid for cid, _ in search_questions_tfidf(by_id, domain_q, top_k=6)]
            if not preferred_ids:
                preferred_ids = [cid for cid, ch in by_id.items() if ch.get("challenge_type") == "role_simulation"][:6]
        elif topic_query:
            preferred_ids = [cid for cid, _ in search_questions_tfidf(by_id, topic_query, top_k=6)]

        state = initialize_session_state(
            required_skill_ids=required_skills,
            resume_claimed_ids=resume_claimed,
            existing_evidence=existing_ev,
            target_skill_id=skill_id,
            prereq_rank=prereq_rank,
            variant_seed=variant_seed,
            preferred_challenge_ids=preferred_ids,
        )
        state["role_title"] = role_title
        schedule_preview = build_assessment_schedule(
            state["skill_states"],
            by_skill,
            time_budget_minutes=int(payload.get("time_budget_minutes", 25)),
            prereq_rank=prereq_rank,
        )
        first_challenge, reason = select_next_challenge(state, by_id, by_skill)
        if first_challenge is None:
            raise BadRequest("No challenges available for selection.")

        session_id = f"AS-{uuid.uuid4().hex[:12]}"
        ttl_hours = _SESSION_TTL_HOURS * float(acc_profile.get("time_multiplier", 1.0))
        expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)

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
                "variant_seed": variant_seed,
                "schedule_preview": schedule_preview,
                "status": "active",
                "expires_at": expires_at.isoformat(),
                "accessibility_profile": acc_profile,
                "next_challenge": _public_challenge(
                    first_challenge,
                    ordinal=1,
                    language=language,
                    reason=reason,
                    role_title=role_title if mode == "role_simulation" else None,
                    accessibility_profile=acc_profile,
                    variant_seed=variant_seed,
                ),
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
        acc_profile = get_or_default_accessibility_profile(conn, row["learner_id"])
        state = dict(row["state_json"] or {})
        v_seed = state.get("variant_seed")
        r_title = state.get("role_title") if row["mode"] == "role_simulation" else None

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
                    "challenge": _public_challenge(
                        ch,
                        ordinal=pending["ordinal"],
                        language=row["language"],
                        reason=pending["selection_reason"],
                        role_title=r_title,
                        accessibility_profile=acc_profile,
                        variant_seed=v_seed,
                    ),
                }
            }

        total_assigned = conn.scalar(
            select(func.count()).select_from(db.assignments).where(db.assignments.c.session_id == session_id)
        ) or 0
        if total_assigned >= row["max_challenges"]:
            return {"data": {"session_id": session_id, "complete": True, "challenge": None}}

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
                "challenge": _public_challenge(
                    picked,
                    ordinal=next_ord,
                    language=row["language"],
                    reason=reason,
                    role_title=r_title,
                    accessibility_profile=acc_profile,
                    variant_seed=v_seed,
                ),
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
        state = dict(row["state_json"] or {})
        variant_seed = state.get("variant_seed")
        raw_challenge = by_id[item_id]
        challenge = generate_question_variant(
            raw_challenge,
            variant_seed=variant_seed,
            role_title=state.get("role_title") if row["mode"] == "role_simulation" else None,
            language=language,
        ) if variant_seed else raw_challenge

        evaluator = get_evaluator()
        prompt_text = challenge["prompt_kn"] if language == "kn" else challenge["prompt_en"]
        eval_rubric = dict(challenge.get("rubric") or {})
        if challenge.get("numerical_tolerance") is not None:
            eval_rubric["numerical_tolerance"] = challenge["numerical_tolerance"]
        try:
            evaluation = evaluator.evaluate(
                prompt=prompt_text,
                answer=response_text,
                expected_evidence=challenge.get("expected_evidence", []),
                difficulty=challenge["difficulty"],
                rubric=eval_rubric,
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

        # Update learner skill profile & create demonstrated evidence + progression + Evidence Receipt
        skill_profile = _recompute_learner_skill_profile(conn, row["learner_id"], challenge["skill_id"])
        ast_analysis = _analyze_code_ast_static(response_text)
        ci = compute_confidence_interval(
            float(evaluation.get("confidence", 0.6)),
            evidence_count=skill_profile["evidence_count"],
        )
        receipt = issue_evidence_receipt(
            conn,
            learner_id=row["learner_id"],
            skill_id=challenge["skill_id"],
            source_type="assessment",
            source_id=attempt_id,
            prompt_text=prompt_text,
            response_text=response_text,
            proficiency_level=skill_profile["estimated_level"],
            confidence=skill_profile["confidence"],
            rubric_breakdown={
                "attempt_score": evaluation["score"],
                "correctness": evaluation.get("correctness"),
                "reasoning_quality": evaluation.get("reasoning_quality"),
                "practical_understanding": evaluation.get("practical_understanding"),
                "ast_static_analysis": ast_analysis,
            },
            evaluator_version=EVALUATOR_VERSION,
            explanation=skill_profile["explanation"],
            evidence_count=skill_profile["evidence_count"],
        )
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
        acc_profile = get_or_default_accessibility_profile(conn, row["learner_id"])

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
                next_challenge_payload = _public_challenge(
                    picked,
                    ordinal=next_ord,
                    language=language,
                    reason=reason,
                    role_title=state.get("role_title") if row["mode"] == "role_simulation" else None,
                    accessibility_profile=acc_profile,
                    variant_seed=state.get("variant_seed"),
                )

        return {
            "data": {
                "attempt_id": attempt_id,
                "evidence_id": evidence_id,
                "receipt_id": receipt["receipt_id"],
                "confidence_interval": ci,
                "ast_static_analysis": ast_analysis,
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


@assessments_api.post("/assessments/reassess-stale")
def start_targeted_reassessment():
    """Start a targeted 3-item re-assessment focused on the stalest skill from Proof Freshness."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner_id(payload.get("learner_id"))
    language = _validate_language(payload.get("language"))
    requested_skill = payload.get("skill_id")
    if requested_skill is not None and not _SKILL_RE.fullmatch(str(requested_skill)):
        raise BadRequest("Invalid skill_id.")

    with _engine().begin() as conn:
        _get_mock_learner(conn, learner_id)
        skill_ev = {
            r["skill_id"]: dict(r)
            for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
        }
        skills_by_id = {
            r["id"]: dict(r)
            for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
        }
        freshness = prioritize_freshness_queue(skill_ev, skills_by_id=skills_by_id)
        target_skill = requested_skill or (
            freshness["priority_queue"][0]["skill_id"] if freshness["priority_queue"] else "S01"
        )
        acc_profile = get_or_default_accessibility_profile(conn, learner_id)
        state = initialize_session_state(
            required_skill_ids=[target_skill],
            resume_claimed_ids=set(),
            existing_evidence=skill_ev,
            target_skill_id=target_skill,
        )
        by_id, by_skill = _load_pool(conn)
        first_challenge, reason = select_next_challenge(state, by_id, by_skill)
        if first_challenge is None:
            raise BadRequest("No challenges available for targeted re-assessment.")

        session_id = f"AS-{uuid.uuid4().hex[:12]}"
        ttl_hours = _SESSION_TTL_HOURS * float(acc_profile.get("time_multiplier", 1.0))
        expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)

        conn.execute(
            db.sessions.insert().values(
                id=session_id,
                learner_id=learner_id,
                language=language,
                target_role_id=None,
                target_skill_id=target_skill,
                mode="targeted_reassessment",
                max_challenges=3,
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
                selection_reason=f"targeted_freshness_reassessment:{reason}",
                status="assigned",
            )
        )
        return {
            "data": {
                "session_id": session_id,
                "learner_id": learner_id,
                "target_skill_id": target_skill,
                "mode": "targeted_reassessment",
                "max_challenges": 3,
                "freshness_trigger": freshness["by_skill"].get(target_skill),
                "next_challenge": _public_challenge(
                    first_challenge,
                    ordinal=1,
                    language=language,
                    reason=f"targeted_freshness_reassessment:{reason}",
                    accessibility_profile=acc_profile,
                ),
            }
        }, 201


@assessments_api.get("/assessments/coding-problems")
def list_coding_problems():
    """Return interactive coding playground problems and honest language execution capabilities."""
    return {
        "data": {
            "languages": SUPPORTED_CODING_LANGUAGES,
            "problems": list(CODING_PROBLEMS),
        }
    }


@assessments_api.post("/assessments/coding-analysis")
def static_coding_analysis():
    """Run static multi-language inspection on a code snippet without executing arbitrary server code."""
    payload = request.get_json(silent=True) or {}
    code = str(payload.get("code", ""))
    language = str(payload.get("language", "python")).strip().lower()
    problem_id = payload.get("problem_id")
    if not code.strip():
        raise BadRequest("code is required.")
    return {
        "data": {
            "execution_mode": "static_and_simulated_only",
            "arbitrary_execution_blocked": True,
            "analysis": analyze_coding_submission(code, language=language, problem_id=problem_id),
        }
    }


@assessments_api.post("/assessments/schedule-preview")
def preview_assessment_schedule():
    """Compute prerequisite-aware topological sort + greedy assessment time-budget schedule."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner_id(payload.get("learner_id"))
    role_id = payload.get("role_id")
    time_budget = int(payload.get("time_budget_minutes", 25))
    with _engine().connect() as conn:
        learner = _get_mock_learner(conn, learner_id)
        eff_role = role_id or learner.get("target_role")
        req_skills: list[str] = []
        if eff_role:
            req_skills = list(conn.scalars(select(db.requirements.c.skill_id).where(db.requirements.c.role_id == eff_role)))
        skills_by_id = {
            r["id"]: dict(r)
            for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
        }
        prereq_edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()]
        prereq_rank = compute_topological_skill_order(skills_by_id, prereq_edges)
        ev = {r["skill_id"]: dict(r) for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()}
        state = initialize_session_state(required_skill_ids=req_skills, resume_claimed_ids=set(), existing_evidence=ev, prereq_rank=prereq_rank)
        _, by_skill = _load_pool(conn)
        return {"data": build_assessment_schedule(state["skill_states"], by_skill, time_budget_minutes=time_budget, prereq_rank=prereq_rank)}


@assessments_api.post("/assessments/irt-estimate")
def estimate_rasch_irt_ability():
    """Optional Rasch 1PL IRT ability estimation & confidence-based stopping check."""
    from backend.algorithms.adaptive_engine import should_stop_adaptive_irt, update_rasch_irt

    payload = request.get_json(silent=True) or {}
    responses = payload.get("responses") or []
    if not isinstance(responses, list):
        raise BadRequest("responses list is required.")
    theta = float(payload.get("initial_theta", 0.0))
    info = 0.25
    se_theta = 2.0
    history = []
    for idx, r in enumerate(responses, start=1):
        b = float(r.get("difficulty", 0.0))
        obs = float(r.get("observed_score", 1.0 if r.get("correct") else 0.0))
        step = update_rasch_irt(theta, b, observed_score=obs, cumulative_info=info)
        theta = step["theta"]
        info = step["cumulative_info"]
        se_theta = step["se_theta"]
        history.append({"step": idx, **step})
    stop = should_stop_adaptive_irt(se_theta, len(responses))
    return {
        "data": {
            "theta": theta,
            "se_theta": se_theta,
            "items_answered": len(responses),
            "confidence_stopping_recommended": stop,
            "history": history,
        }
    }


@assessments_api.get("/assessments/<session_id>/follow-up")
def get_evidence_aware_followup(session_id: str):
    """Generate an evidence-aware follow-up probe for the weakest or lowest-confidence item in the session."""
    _validate_session_id(session_id)
    with _engine().connect() as conn:
        sess = conn.execute(select(db.sessions).where(db.sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None:
            raise NotFound("Assessment session not found.")
        enforce_learner_ownership(sess["learner_id"])
        attempts = list(
            conn.execute(
                select(db.attempts.c.score, db.assignments.c.skill_id, db.assignments.c.challenge_id)
                .select_from(db.attempts.join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id))
                .where(db.attempts.c.session_id == session_id)
                .order_by(db.attempts.c.score.asc())
            ).mappings()
        )
        weakest = attempts[0] if attempts else None
        skill_id = weakest["skill_id"] if weakest else "S01"
        return {
            "data": {
                "session_id": session_id,
                "target_skill_id": skill_id,
                "trigger_score": weakest["score"] if weakest else None,
                "follow_up_prompt": (
                    f"Explain the edge cases, time/space complexity, and failure handling for your {skill_id} solution."
                ),
                "evidence_anchor": f"Session {session_id} item {weakest['challenge_id'] if weakest else 'initial'}",
            }
        }
