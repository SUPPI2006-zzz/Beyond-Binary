"""Text-first multilingual AI interviews (en/kn/hi) with 8 interview types, evidence/RAG anchoring, pause/resume, history & explainable reports."""
from __future__ import annotations

import json
import re
import uuid
from collections import Counter
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Conflict, NotFound

from backend.algorithms.proof_graph import build_proof_graph
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.ai_evaluator import EVALUATOR_VERSION, get_evaluator
from backend.services.evidence_receipts import issue_evidence_receipt
from backend.services.rag_retrieval import retrieve_chunks

interviews_api = Blueprint("interviews", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_INT_RE = re.compile(r"INT-[0-9a-f]{12}")
_ALLOWED_LANGS = {"en", "kn", "hi"}
_ALLOWED_MODES = {"text", "voice_optional", "avatar_assisted"}
_ALLOWED_TYPES = {
    "technical",
    "hr",
    "behavioural",
    "project_defence",
    "resume_based",
    "role_specific",
    "scenario_based",
    "campus_placement_mock",
}
_ALLOWED_DIFFICULTIES = {"beginner", "intermediate", "advanced"}
_DEFAULT_TURNS = 3


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _difficulty_float(difficulty: str) -> float:
    return {"beginner": -0.3, "intermediate": 0.2, "advanced": 0.8}.get(difficulty, 0.2)


def _build_question_for_anchor(
    anchor: dict[str, Any],
    *,
    ordinal: int,
    language: str,
    interview_type: str = "technical",
    difficulty: str = "intermediate",
    prior_answer: str | None = None,
) -> str:
    skill_name = anchor["skill_name"]
    reason = anchor["reason"]
    rag_hint = anchor.get("rag_context_title")
    type_tag = interview_type.replace("_", " ").title()

    if language == "kn":
        if ordinal == 1:
            return (
                f"[{type_tag} · {difficulty} · {skill_name}] ನಿಮ್ಮ ಪ್ರೊಫೈಲ್‌ನಲ್ಲಿ {skill_name} ({reason}) "
                f"ಸಾಕ್ಷ್ಯವಿದೆ. ನೀವು {skill_name} ಬಳಸಿ ಪರಿಹರಿಸಿದ ಒಂದು ನಿಜವಾದ ಸಮಸ್ಯೆ, ಇನ್‌ಪುಟ್ ಮತ್ತು ಫಲಿತಾಂಶವನ್ನು ವಿವರಿಸಿ."
            )
        snippet = (prior_answer or "").strip()[:70]
        return (
            f"[ಸಾಕ್ಷ್ಯ ಆಧಾರಿತ ಮುಂದುವರಿದ ಪ್ರಶ್ನೆ · {skill_name}] ನಿಮ್ಮ ಉತ್ತರ '{snippet}...' ಆಧರಿಸಿ: "
            f"{skill_name} ನಲ್ಲಿ ಎದುರಾಗಬಹುದಾದ ಒಂದು ಎಡ್ಜ್ ಕೇಸ್ ಅಥವಾ ದೋಷವನ್ನು ನೀವು ಹೇಗೆ ಪರೀಕ್ಷಿಸುತ್ತೀರಿ?"
        )

    if language == "hi":
        if ordinal == 1:
            return (
                f"[{type_tag} · {difficulty} · {skill_name}] आपकी प्रोफ़ाइल में {skill_name} ({reason}) का उल्लेख है। "
                f"कृपया एक वास्तविक उदाहरण बताएं जहाँ आपने {skill_name} लागू किया और मुख्य चुनौती कैसे हल की।"
            )
        snippet = (prior_answer or "").strip()[:70]
        return (
            f"[अनुवर्ती प्रश्न · {skill_name}] आपके उत्तर '{snippet}...' के आधार पर: "
            f"{skill_name} में किसी एज केस, विफलता या प्रदर्शन बाधा को आप कैसे डिबग और सत्यापित करेंगे?"
        )

    context_clause = f" Grounded context: {rag_hint}." if rag_hint else ""
    if ordinal == 1:
        if interview_type == "hr":
            return f"[HR & Readiness Probe · {skill_name}] Your profile highlights {skill_name} ({reason}). Tell us how you navigated a challenging deadline or stakeholder disagreement involving {skill_name} and what you personally contributed.{context_clause}"
        if interview_type == "behavioural":
            return f"[Behavioural STAR Probe · {skill_name}] Describe a situation where a mistake or unexpected failure forced you to adapt your {skill_name} approach. What action did you take individually and what changed afterward?{context_clause}"
        if interview_type == "project_defence":
            return f"[Project Defence Probe · {skill_name}] Based on your submitted evidence ({anchor['evidence_ref']}: {reason}), defend one architecture or debugging choice you personally implemented using {skill_name}.{context_clause}"
        if interview_type == "scenario_based":
            return f"[Scenario Simulation · {skill_name} · {difficulty}] Suppose a production workflow relying on {skill_name} begins failing silently on malformed inputs. Walk through your triage steps, isolation strategy, and fix.{context_clause}"
        if interview_type == "campus_placement_mock":
            return f"[Campus Placement Mock · {skill_name}] An interviewer notes {skill_name} ({reason}) on your dossier. Give a crisp, structured explanation of core tradeoffs, time/data complexity, and a test case you wrote.{context_clause}"
        return f"[{type_tag} · Evidence-Anchored Probe · {skill_name}] Your dossier shows {skill_name} ({reason}). Walk through a concrete problem where you applied {skill_name}, including inputs, design steps, and verified outcome.{context_clause}"

    snippet = (prior_answer or "").strip()[:80]
    if difficulty == "advanced":
        return f"[Deep Follow-up · {skill_name}] Building on '{snippet}...', quantify worst-case failure modes, schema/concurrency risks, and how an automated test proves your {skill_name} solution holds under load."
    return f"[Follow-up Probe · {skill_name}] Building on '{snippet}...', what concrete edge case, failure mode, or input validation check could break your {skill_name} approach, and how would you verify the fix?"


def _gather_evidence_anchors(
    conn,
    *,
    learner_id: str,
    effective_role: str | None,
    interview_type: str,
    language: str,
    max_turns: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Gather multi-source anchors (Proof Graph, Resume Claims, Artifacts, Past Mistakes, Hybrid RAG) + non-accusatory inconsistencies."""
    pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=effective_role)
    anchors: list[dict[str, Any]] = []
    inconsistencies: list[dict[str, Any]] = []

    # Retrieve Hybrid RAG context snippet for role/type grounding
    rag_res = retrieve_chunks(
        conn,
        query=f"{interview_type.replace('_', ' ')} interview skills assessment role {effective_role or ''}",
        top_k=2,
        language_filter=language,
    )
    rag_title = rag_res["chunks"][0]["title"] if rag_res.get("chunks") else None

    # 1. Resume claims without practical evidence -> highlight neutrally as clarification opportunities
    verified_skill_ids = {
        n["skill_id"]
        for n in pg["nodes"]
        if n.get("node_type") == "skill" and n.get("proof_state") in {"verified", "credentialed"}
    }
    unverified_claims = list(pg["summary"].get("unverified_claim_ids") or [])
    for sid in unverified_claims[:2]:
        inconsistencies.append({
            "skill_id": sid,
            "kind": "unverified_claim",
            "neutral_note": f"Skill {sid} appears in resume/profile claims without confirmed practical assessment yet; interview provides space to clarify hands-on usage.",
        })

    # 2. Submitted verification artifacts (GitHub / Portfolio / Certificates)
    artifacts = [
        dict(r)
        for r in conn.execute(
            select(db.verification_artifacts)
            .where(db.verification_artifacts.c.learner_id == learner_id)
            .order_by(db.verification_artifacts.c.id.desc())
            .limit(4)
        ).mappings()
    ]
    for art in artifacts:
        if len(anchors) >= max_turns:
            break
        c_skills = art.get("claimed_skills") or []
        sid = c_skills[0] if c_skills else "S01"
        anchors.append({
            "skill_id": sid,
            "skill_name": art.get("title") or sid,
            "evidence_ref": f"{str(art['artifact_type']).upper()}:{art['id']}",
            "reason": f"{art['artifact_type']} evidence ({art['verification_status']})",
            "rag_context_title": rag_title,
        })

    # 3. Proof Graph blockers
    for b in pg["blockers"][:3]:
        if len(anchors) >= max_turns:
            break
        if not any(a["skill_id"] == b["skill_id"] for a in anchors):
            anchors.append({
                "skill_id": b["skill_id"],
                "skill_name": b["skill_name"],
                "evidence_ref": f"BLOCKER:{b['skill_id']}",
                "reason": b["reasons"][0] if b["reasons"] else "role requirement gap",
                "rag_context_title": rag_title,
            })

    # 4. General skill nodes
    for n in pg["nodes"]:
        if len(anchors) >= max_turns:
            break
        if n.get("node_type") == "skill" and not any(a["skill_id"] == n["skill_id"] for a in anchors):
            anchors.append({
                "skill_id": n["skill_id"],
                "skill_name": n["label"],
                "evidence_ref": f"SKILL:{n['skill_id']} ({n['proof_state']})",
                "reason": n["proof_state"].replace("_", " "),
                "rag_context_title": rag_title,
            })

    if not anchors:
        anchors = [{
            "skill_id": "S01",
            "skill_name": "Python & Problem Solving",
            "evidence_ref": "SKILL:S01",
            "reason": "core skill check",
            "rag_context_title": rag_title,
        }]

    # Note repeated weaknesses from past interviews (constructive practice signal only)
    past_reports = list(
        conn.execute(
            select(db.interview_sessions.c.report_json)
            .where(db.interview_sessions.c.learner_id == learner_id, db.interview_sessions.c.status == "completed")
            .order_by(db.interview_sessions.c.created_at.desc())
            .limit(3)
        ).scalars()
    )
    for rep in past_reports:
        if isinstance(rep, dict) and rep.get("improvement_areas"):
            if len(verified_skill_ids) == 0 and unverified_claims:
                break
            inconsistencies.append({
                "skill_id": anchors[0]["skill_id"],
                "kind": "prior_growth_focus",
                "neutral_note": f"Prior interview noted opportunity to deepen: {rep['improvement_areas'][0]}.",
            })
            break

    return anchors[:max_turns], inconsistencies


def _compute_dimension_breakdown(turns: list[dict[str, Any]]) -> dict[str, float]:
    """Compute explainable rubric dimensions cleanly from stored turn evaluations."""
    if not turns:
        return {
            "technical_correctness": 0.0,
            "answer_relevance": 0.0,
            "logical_reasoning": 0.0,
            "problem_solving_ability": 0.0,
            "communication_clarity": 0.0,
        }
    tech, rel, logic, ps, comm = [], [], [], [], []
    for t in turns:
        base = float(t["rubric_score"] or 0.0)
        resp = str(t.get("response_text") or "")
        words = len(resp.split())
        ev = t.get("evaluation_json") or {}
        det_sig = ev.get("deterministic_signal")
        clar = min(4.0, base * 0.7 + (1.2 if words >= 20 else 0.4))
        tech.append(float(det_sig) * 4.0 if isinstance(det_sig, (int, float)) else base)
        rel.append(round(min(4.0, base * 0.95 + 0.15), 2))
        logic.append(round(min(4.0, base * 0.9 + (0.4 if "because" in resp.lower() or "therefore" in resp.lower() or "edge" in resp.lower() else 0.0)), 2))
        ps.append(round(min(4.0, base * 0.92 + (0.35 if "test" in resp.lower() or "fix" in resp.lower() or "input" in resp.lower() else 0.0)), 2))
        comm.append(round(clar, 2))
    avg = lambda xs: round(sum(xs) / max(1, len(xs)), 2)
    return {
        "technical_correctness": round(avg(tech), 2),
        "answer_relevance": avg(rel),
        "logical_reasoning": avg(logic),
        "problem_solving_ability": avg(ps),
        "communication_clarity": avg(comm),
    }


@interviews_api.post("/interviews/start")
def start_interview():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    role_id = payload.get("role_id")
    if role_id is not None and not _ROLE_RE.fullmatch(str(role_id)):
        raise BadRequest("Invalid role_id.")
    language = str(payload.get("language", "en")).strip().lower() or "en"
    if language not in _ALLOWED_LANGS:
        raise BadRequest("Unsupported language; allowed: en, kn, hi.")
    mode = str(payload.get("mode", "text")).strip().lower() or "text"
    if mode not in _ALLOWED_MODES:
        raise BadRequest("Invalid interview mode; allowed: text, voice_optional, avatar_assisted.")
    interview_type = str(payload.get("interview_type", "technical")).strip().lower() or "technical"
    if interview_type not in _ALLOWED_TYPES:
        raise BadRequest(f"Invalid interview_type; allowed: {', '.join(sorted(_ALLOWED_TYPES))}.")
    difficulty = str(payload.get("difficulty", "intermediate")).strip().lower() or "intermediate"
    if difficulty not in _ALLOWED_DIFFICULTIES:
        raise BadRequest("Invalid difficulty; allowed: beginner, intermediate, advanced.")

    try:
        duration_turns = int(payload.get("duration_turns", _DEFAULT_TURNS))
    except (TypeError, ValueError):
        duration_turns = _DEFAULT_TURNS
    duration_turns = max(2, min(6, duration_turns))
    voice_consent_granted = bool(payload.get("voice_consent_granted", False))
    effective_voice = voice_consent_granted and mode in {"voice_optional", "avatar_assisted"}

    with _engine().begin() as conn:
        learner = conn.execute(
            select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
            .where(db.learners.c.id == learner_id)
        ).mappings().one_or_none()
        if learner is None or not learner["is_mock"]:
            raise NotFound("Learner not found.")
        effective_role = role_id or learner["target_role"]

        anchors, inconsistencies = _gather_evidence_anchors(
            conn,
            learner_id=learner_id,
            effective_role=effective_role,
            interview_type=interview_type,
            language=language,
            max_turns=duration_turns,
        )

        session_id = f"INT-{uuid.uuid4().hex[:12]}"
        first_anchor = anchors[0]
        q1 = _build_question_for_anchor(
            first_anchor,
            ordinal=1,
            language=language,
            interview_type=interview_type,
            difficulty=difficulty,
        )

        session_meta = {
            "_config": {
                "interview_type": interview_type,
                "difficulty": difficulty,
                "duration_turns": duration_turns,
                "voice_consent_granted": voice_consent_granted,
                "effective_voice_enabled": effective_voice,
                "inconsistency_notes": inconsistencies,
            }
        }

        conn.execute(
            db.interview_sessions.insert().values(
                id=session_id,
                learner_id=learner_id,
                role_id=effective_role,
                language=language,
                mode=mode,
                status="active",
                evidence_anchors=anchors,
                report_json=session_meta,
                receipt_id=None,
            )
        )
        turn_id = f"IT-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.interview_turns.insert().values(
                id=turn_id,
                session_id=session_id,
                ordinal=1,
                speaker="interviewer",
                skill_id=first_anchor["skill_id"],
                evidence_ref=first_anchor["evidence_ref"],
                prompt_text=q1,
                response_text=None,
                rubric_score=None,
                evaluation_json={},
            )
        )
        return {
            "data": {
                "session_id": session_id,
                "learner_id": learner_id,
                "role_id": effective_role,
                "language": language,
                "mode": mode,
                "interview_type": interview_type,
                "difficulty": difficulty,
                "duration_turns": duration_turns,
                "voice_consent_granted": voice_consent_granted,
                "effective_voice_enabled": effective_voice,
                "text_first_guaranteed": True,
                "voice_avatar_note": (
                    "Voice capture consented for audio playback/STT; accent/pitch/emotion are NEVER scored."
                    if effective_voice
                    else "Text-first mode active. Voice & avatar remain optional until explicit voice consent is toggled."
                ),
                "inconsistency_notes": inconsistencies,
                "status": "active",
                "evidence_anchors": anchors,
                "current_turn": {
                    "turn_id": turn_id,
                    "ordinal": 1,
                    "skill_id": first_anchor["skill_id"],
                    "evidence_ref": first_anchor["evidence_ref"],
                    "prompt_text": q1,
                },
            }
        }, 201


@interviews_api.post("/interviews/<session_id>/pause")
def pause_interview(session_id: str):
    if not _INT_RE.fullmatch(session_id):
        raise BadRequest("Invalid interview session ID.")
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    with _engine().begin() as conn:
        sess = conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Interview session not found.")
        if sess["status"] == "completed":
            raise Conflict("Cannot pause a completed interview.")
        conn.execute(db.interview_sessions.update().where(db.interview_sessions.c.id == session_id).values(status="paused"))
        return {"data": {"session_id": session_id, "status": "paused"}}


@interviews_api.post("/interviews/<session_id>/resume")
def resume_interview(session_id: str):
    if not _INT_RE.fullmatch(session_id):
        raise BadRequest("Invalid interview session ID.")
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    with _engine().begin() as conn:
        sess = conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Interview session not found.")
        if sess["status"] == "completed":
            raise Conflict("Interview session is already completed.")
        conn.execute(db.interview_sessions.update().where(db.interview_sessions.c.id == session_id).values(status="active"))
        pending_turn = conn.execute(
            select(db.interview_turns)
            .where(db.interview_turns.c.session_id == session_id, db.interview_turns.c.response_text.is_(None))
            .order_by(db.interview_turns.c.ordinal)
        ).mappings().first()
        cfg = (sess["report_json"] or {}).get("_config") or {}
        return {
            "data": {
                "session_id": session_id,
                "learner_id": learner_id,
                "role_id": sess["role_id"],
                "language": sess["language"],
                "mode": sess["mode"],
                "interview_type": cfg.get("interview_type", "technical"),
                "difficulty": cfg.get("difficulty", "intermediate"),
                "duration_turns": cfg.get("duration_turns", _DEFAULT_TURNS),
                "status": "active",
                "current_turn": (
                    {
                        "turn_id": pending_turn["id"],
                        "ordinal": pending_turn["ordinal"],
                        "skill_id": pending_turn["skill_id"],
                        "evidence_ref": pending_turn["evidence_ref"],
                        "prompt_text": pending_turn["prompt_text"],
                    }
                    if pending_turn
                    else None
                ),
            }
        }


@interviews_api.post("/interviews/<session_id>/respond")
def respond_interview_turn(session_id: str):
    if not _INT_RE.fullmatch(session_id):
        raise BadRequest("Invalid interview session ID.")
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    response_text = str(payload.get("response_text", "")).strip()
    if not response_text:
        raise BadRequest("response_text is required.")

    with _engine().begin() as conn:
        sess = conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Interview session not found.")
        if sess["status"] == "completed":
            raise Conflict("Interview session is already completed.")
        if sess["status"] == "paused":
            raise Conflict("Interview session is paused. Resume the interview before submitting an answer.")

        cfg = (sess["report_json"] or {}).get("_config") or {}
        interview_type = cfg.get("interview_type", "technical")
        difficulty = cfg.get("difficulty", "intermediate")
        max_turns = int(cfg.get("duration_turns", _DEFAULT_TURNS))

        pending_turn = conn.execute(
            select(db.interview_turns)
            .where(db.interview_turns.c.session_id == session_id, db.interview_turns.c.response_text.is_(None))
            .order_by(db.interview_turns.c.ordinal)
        ).mappings().first()
        if pending_turn is None:
            raise Conflict("No pending interview question.")

        evaluator = get_evaluator()
        ev = evaluator.evaluate(
            prompt=pending_turn["prompt_text"],
            answer=response_text,
            expected_evidence=["example", "test", "edge case", "input", "output", "error", "step", "tradeoff"],
            difficulty=_difficulty_float(difficulty),
            rubric={"0": "No substance", "2": "Partial", "3": "Clear practical depth", "4": "Deep verified reasoning"},
            language=sess["language"],
            challenge_type="case_reasoning",
        )
        ev["scoring_origin"] = "deterministic_rubric_plus_ai_signal"
        ev["human_reviewed"] = False

        conn.execute(
            db.interview_turns.update()
            .where(db.interview_turns.c.id == pending_turn["id"])
            .values(
                response_text=response_text,
                rubric_score=float(ev["score"]),
                evaluation_json=ev,
            )
        )

        next_ordinal = int(pending_turn["ordinal"]) + 1
        anchors = sess["evidence_anchors"] or []
        if next_ordinal <= max_turns:
            anchor = anchors[(next_ordinal - 1) % len(anchors)]
            next_q = _build_question_for_anchor(
                anchor,
                ordinal=next_ordinal,
                language=sess["language"],
                interview_type=interview_type,
                difficulty=difficulty,
                prior_answer=response_text,
            )
            next_turn_id = f"IT-{uuid.uuid4().hex[:12]}"
            conn.execute(
                db.interview_turns.insert().values(
                    id=next_turn_id,
                    session_id=session_id,
                    ordinal=next_ordinal,
                    speaker="interviewer",
                    skill_id=anchor["skill_id"],
                    evidence_ref=anchor["evidence_ref"],
                    prompt_text=next_q,
                    response_text=None,
                    rubric_score=None,
                    evaluation_json={},
                )
            )
            return {
                "data": {
                    "session_id": session_id,
                    "complete": False,
                    "turn_evaluation": ev,
                    "next_turn": {
                        "turn_id": next_turn_id,
                        "ordinal": next_ordinal,
                        "skill_id": anchor["skill_id"],
                        "evidence_ref": anchor["evidence_ref"],
                        "prompt_text": next_q,
                    },
                }
            }

        # Complete interview and generate rich explainable report + Evidence Receipt
        all_turns = [
            dict(r)
            for r in conn.execute(
                select(db.interview_turns)
                .where(db.interview_turns.c.session_id == session_id)
                .order_by(db.interview_turns.c.ordinal)
            ).mappings()
        ]
        scores = [float(t["rubric_score"]) for t in all_turns if t["rubric_score"] is not None]
        avg_score = round(sum(scores) / max(1, len(scores)), 2)
        proficiency = max(0, min(4, int(round(avg_score))))
        confidence = round(min(0.88, 0.40 + 0.11 * avg_score), 3)
        primary_skill = all_turns[0]["skill_id"] if all_turns else "S01"
        dim_breakdown = _compute_dimension_breakdown(all_turns)

        receipt = issue_evidence_receipt(
            conn,
            learner_id=learner_id,
            skill_id=primary_skill,
            source_type="interview",
            source_id=session_id,
            prompt_text=f"Multilingual {interview_type} Interview ({sess['language']}, {sess['mode']})",
            response_text=json.dumps([t["response_text"] for t in all_turns]),
            proficiency_level=proficiency,
            confidence=confidence,
            rubric_breakdown={
                "turn_scores": scores,
                "average_score": avg_score,
                "language": sess["language"],
                "interview_type": interview_type,
                "dimensions": dim_breakdown,
            },
            evaluator_version=EVALUATOR_VERSION,
            explanation=f"Completed {len(all_turns)}-turn evidence-anchored {interview_type} interview in {sess['language']}.",
            evidence_count=len(all_turns),
        )

        # Recommended lessons/assessments based on evaluated skills & missing gaps
        evaluated_sids = list(dict.fromkeys(t["skill_id"] for t in all_turns))
        rec_lessons = [
            {"module_id": m["id"], "title": m["title"], "skill_id": m["skill_id"], "module_type": m["module_type"]}
            for m in conn.execute(
                select(db.learning_modules)
                .where(db.learning_modules.c.skill_id.in_(evaluated_sids))
                .limit(4)
            ).mappings()
        ]
        strengths = sorted({s for t in all_turns for s in (t["evaluation_json"] or {}).get("strengths", [])})[:5]
        improvement_areas = sorted({m for t in all_turns for m in (t["evaluation_json"] or {}).get("missing_understanding", [])})[:5]
        readiness_band = "ready" if avg_score >= 3.0 else ("developing" if avg_score >= 1.8 else "foundational_practice_needed")

        report = {
            "_config": cfg,
            "session_id": session_id,
            "learner_id": learner_id,
            "role_id": sess["role_id"],
            "language": sess["language"],
            "mode": sess["mode"],
            "interview_type": interview_type,
            "difficulty": difficulty,
            "turns_completed": len(all_turns),
            "overall_score_pct": round((avg_score / 4.0) * 100.0, 1),
            "average_rubric_score": avg_score,
            "estimated_proficiency_level": proficiency,
            "confidence": confidence,
            "dimension_scores": dim_breakdown,
            "strengths": strengths,
            "improvement_areas": improvement_areas,
            "supporting_evidence": [a["evidence_ref"] for a in anchors],
            "missing_evidence": [n["skill_id"] for n in (cfg.get("inconsistency_notes") or [])],
            "inconsistency_notes": cfg.get("inconsistency_notes") or [],
            "recommended_lessons": rec_lessons,
            "recommended_assessments": [{"skill_id": sid, "route": "/assessment", "reason": f"Verify {sid} under practical test conditions"} for sid in evaluated_sids[:2]],
            "interview_readiness": readiness_band,
            "scoring_distinction": {
                "deterministic_rubric": "Coverage of technical steps, edge cases & test checks",
                "ai_assisted_signal": "Semantic coherence & reasoning structure",
                "human_reviewed": False,
                "credential_guardrail": "AI interviews produce formative Evidence Receipts and readiness signals only — verified Skill Passport credentials require Practical Assessment + confidence >= 0.65.",
            },
            "question_by_question": [
                {
                    "ordinal": t["ordinal"],
                    "skill_id": t["skill_id"],
                    "evidence_ref": t["evidence_ref"],
                    "prompt_text": t["prompt_text"],
                    "response_text": t["response_text"],
                    "score": t["rubric_score"],
                    "feedback": (t["evaluation_json"] or {}).get("explanation"),
                }
                for t in all_turns
            ],
            "evidence_reconciliation": [
                {
                    "skill_id": t["skill_id"],
                    "evidence_ref": t["evidence_ref"],
                    "score": t["rubric_score"],
                }
                for t in all_turns
            ],
            "receipt_id": receipt["receipt_id"],
        }
        conn.execute(
            db.interview_sessions.update()
            .where(db.interview_sessions.c.id == session_id)
            .values(status="completed", report_json=report, receipt_id=receipt["receipt_id"])
        )
        return {
            "data": {
                "session_id": session_id,
                "complete": True,
                "turn_evaluation": ev,
                "report": report,
                "receipt": receipt,
            }
        }


@interviews_api.get("/interviews/history/<learner_id>")
def list_interview_history(learner_id: str):
    """Return actual stored interview history, score trends, repeated mistakes & skill progress."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                select(db.interview_sessions)
                .where(db.interview_sessions.c.learner_id == learner_id)
                .order_by(db.interview_sessions.c.created_at.desc())
            ).mappings()
        ]
        turn_rows = [
            dict(r)
            for r in conn.execute(
                select(db.interview_turns)
                .where(db.interview_turns.c.session_id.in_([r["id"] for r in rows]))
                .order_by(db.interview_turns.c.ordinal)
            ).mappings()
        ] if rows else []

        turns_by_session: dict[str, list[dict[str, Any]]] = {}
        skill_scores: dict[str, list[float]] = {}
        for t in turn_rows:
            turns_by_session.setdefault(t["session_id"], []).append(t)
            if t["rubric_score"] is not None:
                skill_scores.setdefault(t["skill_id"], []).append(float(t["rubric_score"]))

        mistake_counter: Counter[str] = Counter()
        completed_trend: list[dict[str, Any]] = []
        sessions_out: list[dict[str, Any]] = []

        for r in rows:
            rep = r["report_json"] if isinstance(r["report_json"], dict) else {}
            cfg = rep.get("_config") or {}
            avg = rep.get("average_rubric_score")
            created_str = r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"])
            for imp in rep.get("improvement_areas") or []:
                mistake_counter[str(imp)] += 1
            if r["status"] == "completed" and avg is not None:
                completed_trend.append({
                    "session_id": r["id"],
                    "interview_type": rep.get("interview_type") or cfg.get("interview_type", "technical"),
                    "average_score": float(avg),
                    "overall_pct": rep.get("overall_score_pct", round((float(avg) / 4.0) * 100.0, 1)),
                    "created_at": created_str,
                })
            sessions_out.append({
                "session_id": r["id"],
                "role_id": r["role_id"],
                "language": r["language"],
                "mode": r["mode"],
                "interview_type": rep.get("interview_type") or cfg.get("interview_type", "technical"),
                "difficulty": rep.get("difficulty") or cfg.get("difficulty", "intermediate"),
                "status": r["status"],
                "average_rubric_score": avg,
                "overall_score_pct": rep.get("overall_score_pct"),
                "interview_readiness": rep.get("interview_readiness"),
                "receipt_id": r["receipt_id"],
                "created_at": created_str,
                "turns_count": len(turns_by_session.get(r["id"], [])),
                "report": rep if r["status"] == "completed" else None,
            })

        # Chronological delta between latest & earliest/previous completed sessions
        completed_chrono = list(reversed(completed_trend))
        improvement_delta = None
        if len(completed_chrono) >= 2:
            improvement_delta = round(completed_chrono[-1]["average_score"] - completed_chrono[-2]["average_score"], 2)

        return {
            "data": {
                "learner_id": learner_id,
                "total_sessions": len(sessions_out),
                "completed_sessions": len(completed_chrono),
                "latest_improvement_delta": improvement_delta,
                "score_trend": completed_chrono,
                "skill_progress": [
                    {"skill_id": sid, "attempts": len(vals), "average_score": round(sum(vals) / len(vals), 2)}
                    for sid, vals in sorted(skill_scores.items())
                ],
                "repeated_mistakes": [
                    {"area": area, "occurrences": cnt}
                    for area, cnt in mistake_counter.most_common(5)
                ],
                "sessions": sessions_out,
            }
        }


@interviews_api.get("/interviews/<session_id>")
def get_interview_session(session_id: str):
    if not _INT_RE.fullmatch(session_id):
        raise BadRequest("Invalid interview session ID.")
    learner_id = _validate_learner(request.args.get("learner_id"))
    with _engine().connect() as conn:
        sess = conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Interview session not found.")
        turns = [
            {
                "turn_id": t["id"],
                "ordinal": t["ordinal"],
                "skill_id": t["skill_id"],
                "evidence_ref": t["evidence_ref"],
                "prompt_text": t["prompt_text"],
                "response_text": t["response_text"],
                "rubric_score": t["rubric_score"],
                "evaluation": t["evaluation_json"],
            }
            for t in conn.execute(
                select(db.interview_turns).where(db.interview_turns.c.session_id == session_id).order_by(db.interview_turns.c.ordinal)
            ).mappings()
        ]
        rep = sess["report_json"] if isinstance(sess["report_json"], dict) else {}
        cfg = rep.get("_config") or {}
        return {
            "data": {
                "session_id": sess["id"],
                "learner_id": sess["learner_id"],
                "role_id": sess["role_id"],
                "language": sess["language"],
                "mode": sess["mode"],
                "interview_type": rep.get("interview_type") or cfg.get("interview_type", "technical"),
                "difficulty": rep.get("difficulty") or cfg.get("difficulty", "intermediate"),
                "duration_turns": cfg.get("duration_turns", _DEFAULT_TURNS),
                "status": sess["status"],
                "evidence_anchors": sess["evidence_anchors"],
                "report": rep if sess["status"] == "completed" else {},
                "receipt_id": sess["receipt_id"],
                "turns": turns,
            }
        }


@interviews_api.delete("/interviews/<session_id>")
def delete_interview_session(session_id: str):
    """Learner privacy control to delete an interview session and its stored turns."""
    if not _INT_RE.fullmatch(session_id):
        raise BadRequest("Invalid interview session ID.")
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(request.args.get("learner_id") or payload.get("learner_id"))

    with _engine().begin() as conn:
        sess = conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Interview session not found.")
        conn.execute(db.interview_turns.delete().where(db.interview_turns.c.session_id == session_id))
        conn.execute(db.interview_sessions.delete().where(db.interview_sessions.c.id == session_id))
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=f"AUD-{uuid.uuid4().hex[:12]}",
                actor_id=learner_id,
                action="delete_interview_session",
                target_id=session_id,
                outcome="deleted",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"session_id": session_id},
            )
        )
        return {"data": {"deleted": True, "session_id": session_id}}


@interviews_api.get("/interviews/personas")
def list_interview_personas():
    """Return available AI interviewer personas & voice/browser capability limitations."""
    return {
        "data": [
            {"id": "friendly_mentor", "name": "Friendly Mentor", "style": "Supportive, step-by-step scaffolding, ideal for first-time practice."},
            {"id": "rigorous_architect", "name": "Rigorous Architect", "style": "Deep edge-case, scalability, and tradeoff probing."},
            {"id": "campus_panel", "name": "Campus Placement Panel", "style": "Balanced CS fundamentals, project defence, and clarity checks."},
            {"id": "startup_founder", "name": "Startup Engineering Lead", "style": "Pragmatic shipping speed, debugging, and ownership focus."},
        ],
        "meta": {
            "text_first_guaranteed": True,
            "voice_limitations": "Optional Web Speech API STT/TTS depends on browser support (Chrome/Edge) and microphone permission; text mode is always available.",
        },
    }
