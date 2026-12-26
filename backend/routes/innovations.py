"""REST API endpoints for the 9 original Beyond Binary 2.0 innovations."""
from __future__ import annotations

import re
import uuid
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, NotFound

from backend.algorithms.proof_freshness import prioritize_freshness_queue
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
from backend.services.evidence_receipts import list_learner_receipts, verify_receipt_integrity
from backend.services.portable_bundle import build_portable_proof_bundle, verify_portable_bundle

innovations_api = Blueprint("innovations", __name__, url_prefix="/api/innovations")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_REC_RE = re.compile(r"(?:REC[0-9]{2}|REC-[0-9a-f]{8})")
_BIAS_TERMS = ("college tier", "iit", "nit", "gender", "caste", "religion", "marital status")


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
        return {"data": build_proof_graph(conn, learner_id=learner_id, target_role_id=role_id)}


@innovations_api.get("/evidence-receipts/<learner_id>")
def get_evidence_receipts(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        return {"data": list_learner_receipts(conn, learner_id)}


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
        return {
            "data": {
                "receipt_id": row["id"],
                "learner_id": row["learner_id"],
                "skill_id": row["skill_id"],
                "source_type": row["source_type"],
                "evidence_hash": row["evidence_hash"],
                "integrity_valid": valid,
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
            )
        }


@innovations_api.get("/role-challenge-studio")
def list_role_challenges():
    skill_id = request.args.get("skill_id")
    with _engine().connect() as conn:
        stmt = select(db.role_challenges).where(db.role_challenges.c.status == "active")
        if skill_id:
            stmt = stmt.where(db.role_challenges.c.skill_id == skill_id)
        rows = [
            {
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
            }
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
                challenge_type=str(payload.get("challenge_type", "role_simulation"))[:40],
                difficulty=difficulty,
                prompt_en=prompt_en[:3000],
                prompt_kn=str(payload.get("prompt_kn", "")).strip()[:3000] or None,
                rubric_json=payload.get("rubric") or {"expected_evidence": ["input", "output", "edge case"]},
                fairness_checked=True,
                status="active",
            )
        )
        return {"data": {"challenge_id": ch_id, "skill_id": skill_id, "title": title[:120], "fairness_checked": True, "status": "active"}}, 201


@innovations_api.get("/proof-freshness/<learner_id>")
def get_proof_freshness(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        skills_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()}
        ev_map = {r["skill_id"]: dict(r) for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()}
        creds_by_skill: dict[str, list[dict[str, Any]]] = {}
        for c in conn.execute(select(db.credentials).where(db.credentials.c.learner_id == learner_id)).mappings():
            creds_by_skill.setdefault(c["skill_id"], []).append(dict(c))
        return {"data": prioritize_freshness_queue(ev_map, credentials_by_skill=creds_by_skill, skills_by_id=skills_by_id)}


@innovations_api.get("/reviewer-calibration")
def get_reviewer_calibrations():
    reviewer_id = request.args.get("reviewer_id")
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
        summary = summarize_reviewer_calibration(conn, reviewer_id=reviewer_id)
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
    with _engine().begin() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        trusted = _trusted_keys(conn)
        return {"data": build_portable_proof_bundle(conn, learner_id=learner_id, trusted_keys=trusted)}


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
