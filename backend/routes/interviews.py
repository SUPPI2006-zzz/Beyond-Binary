"""Text-first multilingual AI interviews (en/kn/hi) with evidence-based follow-ups and structured reports."""
from __future__ import annotations

import json
import re
import uuid
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Conflict, NotFound

from backend.algorithms.proof_graph import build_proof_graph
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.ai_evaluator import EVALUATOR_VERSION, get_evaluator
from backend.services.evidence_receipts import issue_evidence_receipt

interviews_api = Blueprint("interviews", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_INT_RE = re.compile(r"INT-[0-9a-f]{12}")
_ALLOWED_LANGS = {"en", "kn", "hi"}
_ALLOWED_MODES = {"text", "voice_optional", "avatar_assisted"}
_MAX_TURNS = 3


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _build_question_for_anchor(
    anchor: dict[str, Any],
    *,
    ordinal: int,
    language: str,
    prior_answer: str | None = None,
) -> str:
    skill_name = anchor["skill_name"]
    reason = anchor["reason"]
    if language == "kn":
        if ordinal == 1:
            return f"[ಸಾಕ್ಷ್ಯ ಆಧಾರಿತ ಪ್ರಶ್ನೆ · {skill_name}] ನಿಮ್ಮ ಪ್ರೊಫೈಲ್‌ನಲ್ಲಿ {skill_name} ಕುರಿತು ({reason}) ಉಲ್ಲೇಖವಿದೆ. ನೀವು ಇದನ್ನು ಬಳಸಿದ ಒಂದು ನಿಜವಾದ ಸಮಸ್ಯೆ ಮತ್ತು ನಿಮ್ಮ ಪರಿಹಾರವನ್ನು ವಿವರಿಸಿ."
        return f"[ಮುಂದುವರಿದ ಪ್ರಶ್ನೆ · {skill_name}] ನಿಮ್ಮ ಹಿಂದಿನ ಉತ್ತರದ ಆಧಾರದ ಮೇಲೆ: {skill_name} ನಲ್ಲಿ ಒಂದು ಎಡ್ಜ್ ಕೇಸ್ ಅಥವಾ ದೋಷವನ್ನು ನೀವು ಹೇಗೆ ಪರೀಕ್ಷಿಸುತ್ತೀರಿ?"
    if language == "hi":
        if ordinal == 1:
            return f"[साक्ष्य-आधारित प्रश्न · {skill_name}] आपकी प्रोफ़ाइल में {skill_name} ({reason}) का उल्लेख है। कृपया बताएं कि आपने वास्तविक समस्या को हल करने के लिए इसका उपयोग कैसे किया।"
        return f"[अनुवर्ती प्रश्न · {skill_name}] आपके पिछले उत्तर के आधार पर: {skill_name} में किसी एज केस या बग को आप कैसे डिबग और टेस्ट करेंगे?"
    if ordinal == 1:
        return f"[Evidence-Anchored Probe · {skill_name}] Your dossier shows {skill_name} ({reason}). Walk me through a concrete problem where you applied {skill_name}, including the inputs, steps, and outcome."
    snippet = (prior_answer or "").strip()[:80]
    return f"[Follow-up Probe · {skill_name}] Building on '{snippet}...', what concrete edge case, failure mode, or performance bottleneck could break your {skill_name} approach, and how would you verify the fix?"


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

    with _engine().begin() as conn:
        learner = conn.execute(
            select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
            .where(db.learners.c.id == learner_id)
        ).mappings().one_or_none()
        if learner is None or not learner["is_mock"]:
            raise NotFound("Learner not found.")
        effective_role = role_id or learner["target_role"]

        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=effective_role)
        anchors: list[dict[str, Any]] = []
        for b in pg["blockers"][:2]:
            anchors.append({
                "skill_id": b["skill_id"],
                "skill_name": b["skill_name"],
                "evidence_ref": f"BLOCKER:{b['skill_id']}",
                "reason": b["reasons"][0] if b["reasons"] else "role requirement gap",
            })
        for n in pg["nodes"]:
            if len(anchors) >= _MAX_TURNS:
                break
            if n.get("node_type") == "skill" and not any(a["skill_id"] == n["skill_id"] for a in anchors):
                anchors.append({
                    "skill_id": n["skill_id"],
                    "skill_name": n["label"],
                    "evidence_ref": f"SKILL:{n['skill_id']} ({n['proof_state']})",
                    "reason": n["proof_state"].replace("_", " "),
                })
        if not anchors:
            anchors = [{"skill_id": "S01", "skill_name": "Python", "evidence_ref": "SKILL:S01", "reason": "core skill check"}]

        session_id = f"INT-{uuid.uuid4().hex[:12]}"
        first_anchor = anchors[0]
        q1 = _build_question_for_anchor(first_anchor, ordinal=1, language=language)

        conn.execute(
            db.interview_sessions.insert().values(
                id=session_id,
                learner_id=learner_id,
                role_id=effective_role,
                language=language,
                mode=mode,
                status="active",
                evidence_anchors=anchors,
                report_json={},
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
                "text_first_guaranteed": True,
                "voice_avatar_note": "Voice & avatar are optional browser enhancements; full text captions and input are always active.",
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
            expected_evidence=["example", "test", "edge case", "input", "output", "error", "step"],
            difficulty=0.2,
            rubric={"0": "No substance", "2": "Partial", "3": "Clear practical depth", "4": "Deep verified reasoning"},
            language=sess["language"],
            challenge_type="case_reasoning",
        )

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
        if next_ordinal <= _MAX_TURNS:
            anchor = anchors[(next_ordinal - 1) % len(anchors)]
            next_q = _build_question_for_anchor(
                anchor,
                ordinal=next_ordinal,
                language=sess["language"],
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

        # Complete interview and generate structured report + Evidence Receipt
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
        confidence = round(min(0.92, 0.45 + 0.11 * avg_score), 3)
        primary_skill = all_turns[0]["skill_id"] if all_turns else "S01"

        receipt = issue_evidence_receipt(
            conn,
            learner_id=learner_id,
            skill_id=primary_skill,
            source_type="interview",
            source_id=session_id,
            prompt_text=f"Multilingual Interview ({sess['language']}, {sess['mode']})",
            response_text=json.dumps([t["response_text"] for t in all_turns]),
            proficiency_level=proficiency,
            confidence=confidence,
            rubric_breakdown={"turn_scores": scores, "average_score": avg_score, "language": sess["language"]},
            evaluator_version=EVALUATOR_VERSION,
            explanation=f"Completed {len(all_turns)}-turn evidence-anchored interview in {sess['language']}.",
            evidence_count=len(all_turns),
        )

        report = {
            "session_id": session_id,
            "learner_id": learner_id,
            "language": sess["language"],
            "mode": sess["mode"],
            "turns_completed": len(all_turns),
            "average_rubric_score": avg_score,
            "estimated_proficiency_level": proficiency,
            "confidence": confidence,
            "strengths": sorted({s for t in all_turns for s in (t["evaluation_json"] or {}).get("strengths", [])})[:5],
            "improvement_areas": sorted({m for t in all_turns for m in (t["evaluation_json"] or {}).get("missing_understanding", [])})[:5],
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
        return {
            "data": {
                "session_id": sess["id"],
                "learner_id": sess["learner_id"],
                "role_id": sess["role_id"],
                "language": sess["language"],
                "mode": sess["mode"],
                "status": sess["status"],
                "evidence_anchors": sess["evidence_anchors"],
                "report": sess["report_json"],
                "receipt_id": sess["receipt_id"],
                "turns": turns,
            }
        }
