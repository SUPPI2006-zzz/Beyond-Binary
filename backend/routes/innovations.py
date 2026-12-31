"""REST API endpoints for the 9 original Beyond Binary 2.0 innovations."""
from __future__ import annotations

from datetime import datetime, timezone
import re
import uuid
from typing import Any

from flask import Blueprint, Response, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.algorithms.proof_freshness import compute_freshness_score, prioritize_freshness_queue
from backend.algorithms.proof_graph import build_proof_graph
from backend.algorithms.readiness_simulator import simulate_career_readiness
from backend.algorithms.reviewer_calibration import (
    adjudicate_calibration_probe,
    record_calibration_score,
    summarize_reviewer_calibration,
)
from backend.middleware.auth import (
    current_auth_user,
    enforce_learner_ownership,
    enforce_recruiter_ownership,
    require_admin_or_issuer_token,
)
from backend.models import schema as db
from backend.services.accessibility_engine import (
    get_or_default_accessibility_profile,
    upsert_accessibility_profile,
)
from backend.services.crypto_keys import load_or_init_issuer_key
from backend.services.evidence_receipts import (
    compare_receipts,
    list_learner_receipts,
    record_receipt_feedback,
    verify_receipt_integrity,
)
from backend.services.portable_bundle import (
    build_portable_proof_bundle,
    render_portable_bundle_html,
    verify_portable_bundle,
)

innovations_api = Blueprint("innovations", __name__, url_prefix="/api/innovations")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_REC_RE = re.compile(r"(?:REC[0-9]{2}|REC-[0-9a-f]{8})")
_RCH_RE = re.compile(r"RCH-[0-9a-f]{10}")
_BIAS_TERMS = ("college tier", "iit", "nit", "gender", "caste", "religion", "marital status")
_ALLOWED_CHALLENGE_FORMATS = {"mcq", "msq", "numerical", "scenario", "debugging", "short_answer", "architecture_design", "practical_exercise", "role_simulation"}


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _trusted_keys(conn) -> dict[str, str]:
    key = current_app.extensions.get("issuer_signing_key")
    if key is None:
        key = load_or_init_issuer_key()
        current_app.extensions["issuer_signing_key"] = key
    keys = {
        r["id"]: r["public_key_pem"]
        for r in conn.execute(select(db.issuer_keys.c.id, db.issuer_keys.c.public_key_pem).where(db.issuer_keys.c.status == "active")).mappings()
    }
    keys[key.key_id] = key.public_key_pem
    return keys


@innovations_api.get("/proof-graph/<learner_id>")
def get_proof_graph(learner_id: str):
    _validate_learner(learner_id)
    role_id = request.args.get("role_id")
    if role_id and not _ROLE_RE.fullmatch(role_id):
        raise BadRequest("Invalid role_id.")
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=role_id)

        # Optional server-side filtering by node_type, proof_state, or search query
        node_type = request.args.get("node_type")
        proof_state = request.args.get("proof_state")
        q = (request.args.get("q") or "").strip().lower()
        if node_type or proof_state or q:
            filtered_nodes = [
                n for n in pg["nodes"]
                if (not node_type or n.get("node_type") == node_type)
                and (not proof_state or n.get("proof_state") == proof_state)
                and (not q or q in f"{n.get('label', '')} {n.get('skill_id', '')} {n.get('id', '')}".lower())
            ]
            pg["filtered_node_ids"] = [n["id"] for n in filtered_nodes]
        return {"data": pg}


@innovations_api.get("/evidence-receipts/<learner_id>")
def get_evidence_receipts(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        return {"data": list_learner_receipts(conn, learner_id)}


@innovations_api.get("/evidence-receipts/<learner_id>/compare")
def get_compare_evidence_receipts(learner_id: str):
    _validate_learner(learner_id)
    ids_raw = request.args.get("ids", "")
    ids = [s.strip() for s in ids_raw.split(",") if s.strip()]
    if len(ids) < 2:
        raise BadRequest("Provide at least two comma-separated receipt IDs in `ids`.")
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        try:
            return {"data": compare_receipts(conn, learner_id=learner_id, receipt_ids=ids)}
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc


@innovations_api.post("/evidence-receipts/<receipt_id>/feedback")
def post_evidence_receipt_feedback(receipt_id: str):
    payload = request.get_json(silent=True) or {}
    review_state = str(payload.get("review_state", "note")).strip().lower()
    comment = str(payload.get("comment", "")).strip()
    if not comment:
        raise BadRequest("comment is required.")

    user = current_auth_user()
    if review_state in {"human_approved", "superseded"}:
        actor_id = require_admin_or_issuer_token()
    else:
        actor_id = (user or {}).get("user_id") or str(payload.get("actor_id", "learner"))
        with _engine().connect() as c_conn:
            row = c_conn.execute(select(db.evidence_receipts.c.learner_id).where(db.evidence_receipts.c.id == receipt_id)).scalar_one_or_none()
            if row is None:
                raise NotFound("Evidence receipt not found.")
            if not user or user["role"] == "learner":
                enforce_learner_ownership(row)

    with _engine().begin() as conn:
        try:
            res = record_receipt_feedback(conn, receipt_id=receipt_id, actor_id=actor_id, review_state=review_state, comment=comment)
        except LookupError as exc:
            raise NotFound(str(exc)) from exc
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}, 201


@innovations_api.get("/evidence-receipts/verify/<receipt_id>")
def verify_single_receipt(receipt_id: str):
    with _engine().connect() as conn:
        row = conn.execute(select(db.evidence_receipts).where(db.evidence_receipts.c.id == receipt_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Evidence receipt not found.")
        user = current_auth_user()
        if user and user["role"] not in {"admin", "recruiter"}:
            enforce_learner_ownership(row["learner_id"])
        valid = verify_receipt_integrity(dict(row))
        enriched = next(
            (r for r in list_learner_receipts(conn, row["learner_id"], limit=100) if r["receipt_id"] == receipt_id),
            None,
        )
        return {
            "data": {
                "receipt_id": row["id"],
                "learner_id": row["learner_id"],
                "skill_id": row["skill_id"],
                "source_type": row["source_type"],
                "evidence_hash": row["evidence_hash"],
                "integrity_valid": valid,
                "human_review_status": enriched["human_review_status"] if enriched else "not_reviewed",
                "verification_signals": enriched["verification_signals"] if enriched else {"sha256_integrity_valid": valid},
                "proficiency_level": row["proficiency_level"],
                "confidence_interval": row["confidence_interval"],
            }
        }


@innovations_api.post("/readiness-simulator")
def post_readiness_simulator():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    hypothetical = payload.get("hypothetical_skill_levels") or {}
    if not isinstance(hypothetical, dict):
        raise BadRequest("hypothetical_skill_levels must be an object.")
    target_role_id = payload.get("target_role_id")
    if target_role_id and not _ROLE_RE.fullmatch(str(target_role_id)):
        raise BadRequest("Invalid target_role_id.")
    weekly_hours = int(payload.get("weekly_hours", 8))
    strategy = str(payload.get("strategy", "balanced_weekly")).strip()

    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        return {
            "data": simulate_career_readiness(
                conn,
                learner_id=learner_id,
                hypothetical_skill_levels=hypothetical,
                target_role_id=target_role_id,
                weekly_hours=weekly_hours,
                strategy=strategy,
            )
        }


def _serialize_studio_challenge(r: dict[str, Any], *, include_private: bool, attempts_count: int = 0) -> dict[str, Any]:
    rj = r.get("rubric_json") if isinstance(r.get("rubric_json"), dict) else {}
    out: dict[str, Any] = {
        "challenge_id": r["id"],
        "recruiter_id": r["recruiter_id"],
        "role_id": r["role_id"],
        "skill_id": r["skill_id"],
        "title": r["title"],
        "challenge_type": r["challenge_type"],
        "difficulty": r["difficulty"],
        "prompt_en": r["prompt_en"],
        "prompt_kn": r["prompt_kn"],
        "fairness_checked": r["fairness_checked"],
        "status": r["status"],
        "question_format": rj.get("question_format", r["challenge_type"]),
        "time_limit_minutes": rj.get("time_limit_minutes", 15),
        "variants_count": len(rj.get("variants") or []),
        "accessibility_options": rj.get("accessibility_options") or {"text_first": True, "extended_time_supported": True},
        "ai_generated": bool(rj.get("ai_generated", False)),
        "version_history": rj.get("version_history") or [],
        "analytics": {"usage_count": attempts_count},
    }
    if include_private:
        # Expose full rubric & answer criteria ONLY to permitted recruiters/admins
        out["rubric"] = rj
        out["expected_evidence"] = rj.get("expected_evidence") or []
        out["variants"] = rj.get("variants") or []
    return out


@innovations_api.get("/role-challenge-studio")
def list_role_challenges():
    skill_id = request.args.get("skill_id")
    status_filter = request.args.get("status", "active")
    recruiter_id = request.args.get("recruiter_id")
    user = current_auth_user()
    is_privileged = bool(user and user["role"] in {"recruiter", "admin"})
    # Never expose draft/pending challenges or private grading rubrics unless privileged
    if status_filter == "all" and not is_privileged and not recruiter_id:
        status_filter = "active"

    with _engine().connect() as conn:
        stmt = select(db.role_challenges)
        if status_filter != "all":
            stmt = stmt.where(db.role_challenges.c.status == status_filter)
        if skill_id:
            stmt = stmt.where(db.role_challenges.c.skill_id == skill_id)
        if recruiter_id:
            if not _REC_RE.fullmatch(recruiter_id):
                raise BadRequest("Invalid recruiter_id.")
            enforce_recruiter_ownership(recruiter_id)
            stmt = stmt.where(db.role_challenges.c.recruiter_id == recruiter_id)

        rows = [
            _serialize_studio_challenge(dict(r), include_private=bool(is_privileged or recruiter_id))
            for r in conn.execute(stmt.order_by(db.role_challenges.c.created_at.desc())).mappings()
        ]
        return {"data": rows}


@innovations_api.post("/role-challenge-studio")
def create_role_challenge():
    payload = request.get_json(silent=True) or {}
    recruiter_id = str(payload.get("recruiter_id", "REC01")).strip()
    if not _REC_RE.fullmatch(recruiter_id):
        raise BadRequest("Invalid recruiter_id.")
    enforce_recruiter_ownership(recruiter_id)
    skill_id = str(payload.get("skill_id", "")).strip()
    if not _SKILL_RE.fullmatch(skill_id):
        raise BadRequest("Invalid skill_id.")
    title = str(payload.get("title", "")).strip()
    prompt_en = str(payload.get("prompt_en", "")).strip()
    if not title or not prompt_en:
        raise BadRequest("title and prompt_en are required.")

    lowered = f"{title} {prompt_en}".lower()
    flagged_bias = [t for t in _BIAS_TERMS if t in lowered]
    if flagged_bias:
        raise BadRequest(f"Fairness guardrail blocked challenge containing non-skill bias terms: {', '.join(flagged_bias)}.")

    role_id = payload.get("role_id")
    if role_id and not _ROLE_RE.fullmatch(str(role_id)):
        raise BadRequest("Invalid role_id.")
    difficulty = max(-2.0, min(2.0, float(payload.get("difficulty", 0.3))))
    q_format = str(payload.get("question_format") or payload.get("challenge_type") or "role_simulation").strip().lower()
    if q_format not in _ALLOWED_CHALLENGE_FORMATS:
        q_format = "role_simulation"

    ai_generated = bool(payload.get("ai_generated", False))
    requested_status = str(payload.get("status", "active")).strip().lower()
    if requested_status not in {"draft", "pending_review", "active"}:
        requested_status = "draft" if ai_generated else "active"
    # AI-generated challenges must always go through human review/approval before publishing
    if ai_generated and requested_status == "active" and not bool(payload.get("human_approved", False)):
        requested_status = "pending_review"

    now_iso = datetime.now(timezone.utc).isoformat()
    base_rubric = dict(payload.get("rubric") or {})
    rubric_payload = {
        **base_rubric,
        "question_format": q_format,
        "time_limit_minutes": max(5, min(120, int(payload.get("time_limit_minutes", 20)))),
        "expected_evidence": payload.get("expected_evidence") or base_rubric.get("expected_evidence") or ["input", "output", "edge case"],
        "variants": payload.get("variants") or [],
        "accessibility_options": payload.get("accessibility_options") or {"text_first": True, "extended_time_supported": True, "keyboard_accessible": True},
        "ai_generated": ai_generated,
        "human_approved": not ai_generated or bool(payload.get("human_approved", False)),
        "version_history": [{"version": 1, "action": "created", "status": requested_status, "actor": recruiter_id, "at": now_iso}],
    }

    with _engine().begin() as conn:
        sk = conn.execute(select(db.skills.c.id).where(db.skills.c.id == skill_id)).scalar_one_or_none()
        if not sk:
            raise NotFound("Skill not found.")
        ch_id = f"RCH-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.role_challenges.insert().values(
                id=ch_id,
                recruiter_id=recruiter_id,
                role_id=role_id,
                skill_id=skill_id,
                title=title[:120],
                challenge_type=q_format[:40],
                difficulty=difficulty,
                prompt_en=prompt_en[:3000],
                prompt_kn=str(payload.get("prompt_kn", "")).strip()[:3000] or None,
                rubric_json=rubric_payload,
                fairness_checked=True,
                status=requested_status,
            )
        )
        return {
            "data": {
                "challenge_id": ch_id,
                "skill_id": skill_id,
                "title": title[:120],
                "question_format": q_format,
                "fairness_checked": True,
                "status": requested_status,
                "ai_generated": ai_generated,
            }
        }, 201


@innovations_api.patch("/role-challenge-studio/<challenge_id>")
def update_role_challenge(challenge_id: str):
    if not _RCH_RE.fullmatch(challenge_id):
        raise BadRequest("Invalid challenge_id.")
    payload = request.get_json(silent=True) or {}
    with _engine().begin() as conn:
        row = conn.execute(select(db.role_challenges).where(db.role_challenges.c.id == challenge_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Role challenge not found.")
        enforce_recruiter_ownership(row["recruiter_id"])

        new_title = str(payload.get("title", row["title"])).strip()[:120]
        new_prompt = str(payload.get("prompt_en", row["prompt_en"])).strip()[:3000]
        lowered = f"{new_title} {new_prompt}".lower()
        flagged_bias = [t for t in _BIAS_TERMS if t in lowered]
        if flagged_bias:
            raise BadRequest(f"Fairness guardrail blocked challenge containing non-skill bias terms: {', '.join(flagged_bias)}.")

        rj = dict(row["rubric_json"] or {})
        history = list(rj.get("version_history") or [])
        next_status = str(payload.get("status", row["status"])).strip().lower()
        if next_status not in {"draft", "pending_review", "active", "archived"}:
            raise BadRequest("Invalid status; allowed: draft, pending_review, active, archived.")
        if rj.get("ai_generated") and next_status == "active" and not rj.get("human_approved"):
            raise Forbidden("AI-generated challenges must pass review approval before publishing.")

        if "expected_evidence" in payload:
            rj["expected_evidence"] = payload["expected_evidence"]
        if "variants" in payload:
            rj["variants"] = payload["variants"]
        if "time_limit_minutes" in payload:
            rj["time_limit_minutes"] = max(5, min(120, int(payload["time_limit_minutes"])))
        history.append({
            "version": len(history) + 1,
            "action": "updated",
            "status": next_status,
            "actor": row["recruiter_id"],
            "at": datetime.now(timezone.utc).isoformat(),
        })
        rj["version_history"] = history[-10:]

        conn.execute(
            db.role_challenges.update()
            .where(db.role_challenges.c.id == challenge_id)
            .values(title=new_title, prompt_en=new_prompt, status=next_status, rubric_json=rj)
        )
        return {"data": {"challenge_id": challenge_id, "title": new_title, "status": next_status, "version": len(history)}}


@innovations_api.post("/role-challenge-studio/<challenge_id>/review")
def review_role_challenge(challenge_id: str):
    if not _RCH_RE.fullmatch(challenge_id):
        raise BadRequest("Invalid challenge_id.")
    actor = require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    decision = str(payload.get("decision", "approve_publish")).strip().lower()
    if decision not in {"approve_publish", "reject_archive"}:
        raise BadRequest("decision must be approve_publish or reject_archive.")

    with _engine().begin() as conn:
        row = conn.execute(select(db.role_challenges).where(db.role_challenges.c.id == challenge_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Role challenge not found.")
        rj = dict(row["rubric_json"] or {})
        history = list(rj.get("version_history") or [])
        next_status = "active" if decision == "approve_publish" else "archived"
        rj["human_approved"] = decision == "approve_publish"
        rj["reviewed_by"] = actor
        history.append({
            "version": len(history) + 1,
            "action": decision,
            "status": next_status,
            "actor": actor,
            "at": datetime.now(timezone.utc).isoformat(),
        })
        rj["version_history"] = history[-10:]
        conn.execute(
            db.role_challenges.update()
            .where(db.role_challenges.c.id == challenge_id)
            .values(status=next_status, rubric_json=rj)
        )
        return {"data": {"challenge_id": challenge_id, "status": next_status, "human_approved": rj["human_approved"], "reviewed_by": actor}}


@innovations_api.get("/proof-freshness/<learner_id>")
def get_proof_freshness(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        skills_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()}
        ev_map = {r["skill_id"]: dict(r) for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()}
        claimed = set(conn.scalars(select(db.claims.c.skill_id).where(db.claims.c.learner_id == learner_id)))
        creds_by_skill: dict[str, list[dict[str, Any]]] = {}
        for c in conn.execute(
            select(db.credentials, db.verification.c.revoked)
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.learner_id == learner_id)
        ).mappings():
            creds_by_skill.setdefault(c["skill_id"], []).append({**dict(c), "revoked": bool(c["revoked"])})
        return {
            "data": prioritize_freshness_queue(
                ev_map,
                credentials_by_skill=creds_by_skill,
                skills_by_id=skills_by_id,
                unverified_claim_ids=claimed,
            )
        }


@innovations_api.get("/reviewer-calibration")
def get_reviewer_calibrations():
    reviewer_id = request.args.get("reviewer_id")
    anonymize = str(request.args.get("anonymize", "false")).lower() == "true"
    with _engine().connect() as conn:
        probes = [
            {
                "probe_id": r["id"],
                "probe_set": r["probe_set"],
                "answer_text": r["answer_text"],
                "reference_expected_level": (r.get("profile") or {}).get("expected_level", 3),
                "reference_response": f"Reference Level {(r.get('profile') or {}).get('expected_level', 3)} explanation demonstrating core mechanism, validation, and concrete edge cases.",
            }
            for r in conn.execute(select(db.probes).order_by(db.probes.c.id).limit(12)).mappings()
        ]
        summary = summarize_reviewer_calibration(conn, reviewer_id=reviewer_id, anonymize_peer_identities=anonymize)
        return {"data": {**summary, "available_anchor_probes": probes}}


@innovations_api.post("/reviewer-calibration")
def post_reviewer_calibration():
    actor = require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    reviewer_id = actor if actor != "issuer-admin-token" else str(payload.get("reviewer_id", "")).strip()
    probe_id = str(payload.get("probe_id", "")).strip()
    if not reviewer_id or not probe_id or "reviewer_score" not in payload:
        raise BadRequest("reviewer_id, probe_id, and reviewer_score (0..4) are required.")
    with _engine().begin() as conn:
        try:
            res = record_calibration_score(
                conn,
                reviewer_id=reviewer_id,
                probe_id=probe_id,
                reviewer_score=int(payload["reviewer_score"]),
                notes=str(payload.get("notes", "")).strip()[:400] or None,
            )
        except ValueError as exc:
            raise NotFound(str(exc)) from exc
        summary = summarize_reviewer_calibration(conn, reviewer_id=reviewer_id)
        return {"data": {"recorded": res, "reviewer_summary": summary}}, 201


@innovations_api.post("/reviewer-calibration/adjudicate")
def post_adjudicate_calibration():
    actor = require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    probe_id = str(payload.get("probe_id", "")).strip()
    rationale = str(payload.get("rationale", "")).strip()
    if not probe_id or not rationale or "final_score" not in payload:
        raise BadRequest("probe_id, final_score (0..4), and rationale are required.")
    with _engine().begin() as conn:
        try:
            res = adjudicate_calibration_probe(
                conn,
                probe_id=probe_id,
                adjudicated_by=actor,
                final_score=int(payload["final_score"]),
                rationale=rationale,
            )
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}, 201


@innovations_api.get("/portable-bundle/<learner_id>")
def get_portable_bundle(learner_id: str):
    _validate_learner(learner_id)
    fmt = str(request.args.get("format", "json")).strip().lower()
    with _engine().begin() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        trusted = _trusted_keys(conn)
        bundle = build_portable_proof_bundle(conn, learner_id=learner_id, trusted_keys=trusted)
        if fmt == "html":
            return Response(render_portable_bundle_html(bundle), mimetype="text/html")
        return {"data": bundle}


@innovations_api.post("/portable-bundle/<learner_id>")
def post_custom_portable_bundle(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    sel_creds = payload.get("selected_credential_ids")
    sel_rcps = payload.get("selected_receipt_ids")
    fmt = str(payload.get("format", "json")).strip().lower()
    with _engine().begin() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        trusted = _trusted_keys(conn)
        bundle = build_portable_proof_bundle(
            conn,
            learner_id=learner_id,
            trusted_keys=trusted,
            selected_credential_ids=sel_creds if isinstance(sel_creds, list) else None,
            selected_receipt_ids=sel_rcps if isinstance(sel_rcps, list) else None,
        )
        if fmt == "html":
            return Response(render_portable_bundle_html(bundle), mimetype="text/html")
        return {"data": bundle}


@innovations_api.post("/portable-bundle/verify")
def post_verify_portable_bundle():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Bundle JSON object is required.")
    with _engine().begin() as conn:
        trusted = _trusted_keys(conn)
        return {"data": verify_portable_bundle(conn, payload, trusted_keys=trusted)}


@innovations_api.get("/accessibility/<learner_id>")
def get_accessibility_profile(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        return {"data": get_or_default_accessibility_profile(conn, learner_id)}


@innovations_api.put("/accessibility/<learner_id>")
def put_accessibility_profile(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    with _engine().begin() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        try:
            res = upsert_accessibility_profile(conn, learner_id, payload)
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}


@innovations_api.get("/freshness-forecast/<learner_id>")
def get_freshness_forecast(learner_id: str):
    """30/60/90-day Skill Decay Forecasting & Re-Certification Radar without mutating earned scores."""
    _validate_learner(learner_id)
    from datetime import timedelta

    now = datetime.now(timezone.utc)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        skills_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()}
        ev_rows = list(conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings())
        forecasts = []
        for ev in ev_rows:
            sid = ev["skill_id"]
            verified_at = ev.get("updated_at") or ev.get("created_at") or now
            f_now = compute_freshness_score(verified_at, now=now)
            f_30 = compute_freshness_score(verified_at, now=now + timedelta(days=30))
            f_60 = compute_freshness_score(verified_at, now=now + timedelta(days=60))
            f_90 = compute_freshness_score(verified_at, now=now + timedelta(days=90))
            forecasts.append({
                "skill_id": sid,
                "skill_name": skills_by_id.get(sid, {}).get("name", sid),
                "current_level": int(ev["estimated_level"]),
                "now_score": f_now["freshness_score"],
                "day_30_score": f_30["freshness_score"],
                "day_60_score": f_60["freshness_score"],
                "day_90_score": f_90["freshness_score"],
                "day_90_status": f_90["status"],
                "historical_score_preserved": True,
            })
        return {"data": {"learner_id": learner_id, "forecasts": forecasts}}


@innovations_api.post("/proof-graph/<learner_id>/resolve-conflict")
def post_resolve_proof_conflict(learner_id: str):
    """Generate an explainable conflict-resolution action plan for unverified claims & expired artifacts."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        pg = build_proof_graph(conn, learner_id=learner_id)
        actions = []
        for c in pg.get("duplicate_or_conflicting_claims") or []:
            kind = c.get("kind", "")
            if "expired" in kind:
                step = "Upload a renewed certificate or complete a targeted practical reassessment at /assessment."
                route = "/journey"
            else:
                step = "Verify this self-reported skill via a practical assessment or Project Defence at /assessment."
                route = "/assessment"
            actions.append({"kind": kind, "skills": c.get("skills", []), "reason": c.get("reason"), "recommended_action": step, "route": route})
        return {"data": {"learner_id": learner_id, "conflicts_count": len(actions), "resolution_plan": actions}}


@innovations_api.get("/digital-twin/<learner_id>")
def get_skill_digital_twin(learner_id: str):
    """Skill Digital Twin combining verified levels, freshness decay, claims & target-role gap."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=learner.get("target_role"))
        skills = [
            {
                "skill_id": n.get("skill_id") or n.get("id"),
                "label": n.get("label", ""),
                "level": n.get("level", 0),
                "freshness": n.get("freshness_status", "fresh"),
            }
            for n in pg["nodes"]
            if n.get("kind") == "skill"
        ]
        return {
            "data": {
                "learner_id": learner_id,
                "target_role": learner.get("target_role"),
                "skills_snapshot": skills,
                "blockers_count": len(pg.get("blockers") or []),
                "summary": pg.get("summary", {}),
            }
        }


@innovations_api.post("/career-path-optimizer")
def post_career_path_optimizer():
    """Multi-step topological + greedy career transition optimizer."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    target_role_id = str(payload.get("target_role_id", "J01")).strip()
    hours_per_week = max(2, min(40, int(payload.get("hours_per_week", 8))))
    with _engine().connect() as conn:
        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=target_role_id)
        blockers = pg.get("blockers") or []
        plan = []
        total_hours = 0
        for idx, b in enumerate(blockers, start=1):
            est_h = max(3, int(b.get("gap_levels", 1)) * 4)
            total_hours += est_h
            plan.append({
                "step": idx,
                "skill_id": b["skill_id"],
                "skill_name": b.get("skill_name", b["skill_id"]),
                "estimated_hours": est_h,
                "recommended_route": "/journey",
            })
        return {
            "data": {
                "learner_id": learner_id,
                "target_role_id": target_role_id,
                "total_estimated_hours": total_hours,
                "estimated_weeks": max(1, (total_hours + hours_per_week - 1) // hours_per_week),
                "ordered_steps": plan,
            }
        }


@innovations_api.get("/skill-transfer-map/<learner_id>")
def get_skill_transfer_map(learner_id: str):
    """Cross-domain skill transferability map across all target roles."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        ev = {
            r["skill_id"]: int(r["estimated_level"])
            for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
        }
        roles = list(conn.execute(select(db.roles)).mappings())
        reqs = list(conn.execute(select(db.requirements)).mappings())
        req_by_role: dict[str, list[dict[str, Any]]] = {}
        for rq in reqs:
            req_by_role.setdefault(rq["role_id"], []).append(dict(rq))
        transfers = []
        for r in roles:
            r_reqs = req_by_role.get(r["id"], [])
            matched = [rq["skill_id"] for rq in r_reqs if ev.get(rq["skill_id"], 0) >= int(rq["min_level"])]
            pct = round((len(matched) / max(1, len(r_reqs))) * 100.0, 1)
            transfers.append({"role_id": r["id"], "role_title": r["title"], "transferable_skills": matched, "transfer_coverage_pct": pct})
        transfers.sort(key=lambda x: -x["transfer_coverage_pct"])
        return {"data": {"learner_id": learner_id, "role_transfers": transfers}}


@innovations_api.get("/mistake-library/<learner_id>")
def get_personalized_mistake_library(learner_id: str):
    """Aggregate low-scoring assessment attempts & interview weak points for targeted revision."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        rows = list(
            conn.execute(
                select(db.attempts.c.id, db.attempts.c.score, db.attempts.c.response, db.assignments.c.skill_id, db.assignments.c.challenge_id)
                .select_from(db.attempts.join(db.sessions, db.attempts.c.session_id == db.sessions.c.id).join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id))
                .where(db.sessions.c.learner_id == learner_id, db.attempts.c.score <= 2)
                .order_by(db.attempts.c.created_at.desc())
                .limit(20)
            ).mappings()
        )
        entries = [
            {
                "attempt_id": r["id"],
                "skill_id": r["skill_id"],
                "challenge_id": r["challenge_id"],
                "score": r["score"],
                "diagnostic_note": f"Review edge cases for {r['skill_id']} ({r['challenge_id']}).",
                "remediation_route": "/journey",
            }
            for r in rows
        ]
        return {"data": {"learner_id": learner_id, "mistakes_count": len(entries), "entries": entries}}


@innovations_api.get("/confidence-proof/<learner_id>")
def get_confidence_aware_proof(learner_id: str):
    """Confidence intervals & corroboration tiers per verified skill."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        rows = list(conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings())
        items = []
        for r in rows:
            conf = float(r["confidence"] or 0.0)
            ev_cnt = int(r["evidence_count"] or 0)
            margin = round(max(0.05, 0.35 - 0.06 * ev_cnt), 3)
            items.append({
                "skill_id": r["skill_id"],
                "estimated_level": int(r["estimated_level"]),
                "confidence": conf,
                "confidence_interval": [round(max(0.0, conf - margin), 3), round(min(1.0, conf + margin), 3)],
                "evidence_count": ev_cnt,
                "corroboration_tier": "multi_source_verified" if ev_cnt >= 2 and conf >= 0.65 else "provisional",
            })
        return {"data": {"learner_id": learner_id, "skills": items}}


@innovations_api.get("/explain-ranking/<learner_id>")
def get_explain_my_ranking(learner_id: str):
    """Transparent decomposition of candidate ranking factors (verified skills & evidence only; zero XP/demographics)."""
    _validate_learner(learner_id)
    role_id = request.args.get("role_id")
    with _engine().connect() as conn:
        learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        eff_role = role_id or learner.get("target_role") or "J01"
        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=eff_role)
        ev_cnt = sum(1 for n in pg["nodes"] if str(n.get("kind", "")).startswith(("assessment", "artifact", "receipt", "credential")))
        return {
            "data": {
                "learner_id": learner_id,
                "role_id": eff_role,
                "verified_evidence_nodes": ev_cnt,
                "blockers_remaining": len(pg.get("blockers") or []),
                "excluded_factors": ["xp", "streaks", "community_posts", "demographics", "accessibility_accommodations"],
                "explanation": f"Ranking for {eff_role} is derived strictly from {ev_cnt} verified evidence node(s) and {len(pg.get('blockers') or [])} remaining skill gap(s).",
            }
        }


@innovations_api.get("/fairness-eval-lab")
def get_fairness_evaluation_lab():
    """Run reproducible Fairness Evaluation Lab benchmarks on synthetic probes."""
    from backend.services.fairness_eval_lab import run_fairness_evaluation_lab

    return {"data": run_fairness_evaluation_lab()}
