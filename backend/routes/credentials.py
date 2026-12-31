"""REST API endpoints for digital skill passport, Ed25519 credentials, QR codes, and public verification."""
from __future__ import annotations

import hmac
import os
import re
from typing import Any

from flask import Blueprint, Response, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound, Unauthorized

from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.credential_eligibility import evaluate_learner_eligibility
from backend.services.credential_service import (
    ensure_issuer_public_key_registered,
    format_credential_response,
    generate_qr_bytes,
    issue_credential,
    verify_submitted_credential,
)
from backend.services.crypto_keys import load_or_init_issuer_key
from backend.services.rag_context import build_credential_rag_context

credentials_api = Blueprint("credentials", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_CRED_RE = re.compile(r"CRED-[0-9a-f]{16}")


def _engine():
    return current_app.extensions["database"]


def _signing_key():
    key = current_app.extensions.get("issuer_signing_key")
    if key is None:
        key = load_or_init_issuer_key()
        current_app.extensions["issuer_signing_key"] = key
    return key


def _trusted_keys(conn) -> dict[str, str]:
    signing_key = _signing_key()
    ensure_issuer_public_key_registered(conn, signing_key)
    keys = {
        r["id"]: r["public_key_pem"]
        for r in conn.execute(
            select(db.issuer_keys.c.id, db.issuer_keys.c.public_key_pem)
            .where(db.issuer_keys.c.status == "active")
        ).mappings()
    }
    keys[signing_key.key_id] = signing_key.public_key_pem
    return keys


def _validate_learner_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _validate_skill_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _SKILL_RE.fullmatch(raw):
        raise BadRequest("Invalid skill_id format; expected S followed by 2 digits.")
    return raw


def _validate_credential_id(raw: str) -> str:
    if not _CRED_RE.fullmatch(raw):
        raise BadRequest("Invalid credential ID.")
    return raw


def _get_mock_learner(conn, learner_id: str) -> dict[str, Any]:
    row = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
        .where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Learner not found.")
    return dict(row)


def _require_issuer_admin() -> None:
    expected = os.environ.get("ISSUER_ADMIN_TOKEN", "").strip()
    if not expected:
        if os.environ.get("BEYOND_BINARY_ENV", "development").lower() == "production":
            raise Unauthorized("Issuer admin authorization is not configured.")
        expected = "dev-issuer-admin-token"
    provided = request.headers.get("X-Issuer-Admin-Token", "").strip()
    if not provided or not hmac.compare_digest(provided, expected):
        raise Forbidden("Authorized issuer administrator token required.")


@credentials_api.get("/credentials/eligibility/<learner_id>")
def get_credential_eligibility(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        return {"data": evaluate_learner_eligibility(conn, learner_id=learner_id)}


@credentials_api.post("/credentials/issue")
def post_issue_credential():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = _validate_learner_id(payload.get("learner_id"))
    skill_id = _validate_skill_id(payload.get("skill_id"))
    expires_in_days = payload.get("expires_in_days")
    if expires_in_days is not None:
        if isinstance(expires_in_days, bool) or not isinstance(expires_in_days, int) or not (1 <= expires_in_days <= 3650):
            raise BadRequest("expires_in_days must be an integer between 1 and 3650.")
    public_share = bool(payload.get("public_share_enabled", True))

    with _engine().begin() as conn:
        _get_mock_learner(conn, learner_id)
        try:
            cred, created = issue_credential(
                conn,
                learner_id=learner_id,
                skill_id=skill_id,
                signing_key=_signing_key(),
                expires_in_days=expires_in_days,
                public_share_enabled=public_share,
            )
        except ValueError as exc:
            return {"error": {"code": 422, "message": str(exc)}}, 422

        return {"data": cred, "meta": {"duplicate": not created}}, (201 if created else 200)


@credentials_api.get("/learners/<learner_id>/credentials")
def get_learner_passport_and_credentials(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        rows = conn.execute(
            select(db.credentials, db.verification.c.revoked, db.verification.c.revocation_reason)
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.learner_id == learner_id)
            .order_by(db.credentials.c.issued_at.desc())
        ).mappings().all()

        issued = [
            format_credential_response(dict(r), revoked=r["revoked"], revocation_reason=r["revocation_reason"])
            for r in rows
        ]
        elig = evaluate_learner_eligibility(conn, learner_id=learner_id)
        awaiting = [s for s in elig["skills"] if s["status"] in {"eligible", "insufficient_evidence", "review_required"} and s["confirmed_evidence_count"] > 0]
        provisional = [s for s in elig["skills"] if s["status"] == "provisional_only"]

        latest_resume_id = conn.execute(
            select(db.resumes.c.id).where(db.resumes.c.learner_id == learner_id).order_by(db.resumes.c.created_at.desc()).limit(1)
        ).scalar_one_or_none()
        unverified_claims = []
        if latest_resume_id:
            unverified_claims = [
                dict(r)
                for r in conn.execute(
                    select(db.resume_skills.c.skill_id, db.skills.c.name, db.resume_skills.c.status)
                    .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
                    .where(db.resume_skills.c.resume_id == latest_resume_id)
                    .order_by(db.resume_skills.c.skill_id)
                ).mappings()
            ]

        return {
            "data": {
                "learner_id": learner_id,
                "verified_credentials": issued,
                "demonstrated_awaiting_eligibility": awaiting,
                "provisional_assessments": provisional,
                "unverified_resume_claims": unverified_claims,
                "rag_context": build_credential_rag_context(conn, learner_id=learner_id),
            }
        }


@credentials_api.get("/credentials/<credential_id>/download")
def download_credential(credential_id: str):
    _validate_credential_id(credential_id)
    with _engine().connect() as conn:
        row = conn.execute(
            select(db.credentials, db.learners.c.is_mock, db.verification.c.revoked, db.verification.c.revocation_reason)
            .select_from(
                db.credentials.join(db.learners, db.credentials.c.learner_id == db.learners.c.id)
                .join(db.verification, db.credentials.c.id == db.verification.c.credential_id)
            )
            .where(db.credentials.c.id == credential_id)
        ).mappings().one_or_none()
        if row is None or not row["is_mock"]:
            raise NotFound("Credential not found.")

        data = format_credential_response(dict(row), revoked=row["revoked"], revocation_reason=row["revocation_reason"])
        payload_json = current_app.json.dumps(data["signed_credential"])
        return Response(
            payload_json,
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{credential_id}.json"'},
        )


@credentials_api.get("/credentials/<credential_id>/qr")
def get_credential_qr(credential_id: str):
    _validate_credential_id(credential_id)
    fmt = request.args.get("format", "png").lower()
    if fmt not in {"png", "svg"}:
        raise BadRequest("Unsupported QR format; use 'png' or 'svg'.")

    with _engine().connect() as conn:
        row = conn.execute(
            select(db.credentials.c.id, db.learners.c.is_mock)
            .select_from(db.credentials.join(db.learners, db.credentials.c.learner_id == db.learners.c.id))
            .where(db.credentials.c.id == credential_id)
        ).mappings().one_or_none()
        if row is None or not row["is_mock"]:
            raise NotFound("Credential not found.")

    raw_bytes, mimetype = generate_qr_bytes(credential_id, fmt=fmt)
    return Response(raw_bytes, mimetype=mimetype)


@credentials_api.get("/verify/<credential_id>")
def verify_credential_public(credential_id: str):
    short_m = re.fullmatch(r"BB-([0-9A-Fa-f]{8})", credential_id or "")
    if not short_m:
        _validate_credential_id(credential_id)
    with _engine().begin() as conn:
        trusted = _trusted_keys(conn)
        if short_m:
            prefix = f"CRED-{short_m.group(1).lower()}"
            row = conn.execute(
                select(db.credentials, db.learners.c.is_mock)
                .select_from(db.credentials.join(db.learners, db.credentials.c.learner_id == db.learners.c.id))
                .where(db.credentials.c.id.like(f"{prefix}%"))
            ).mappings().first()
        else:
            row = conn.execute(
                select(db.credentials, db.learners.c.is_mock)
                .select_from(db.credentials.join(db.learners, db.credentials.c.learner_id == db.learners.c.id))
                .where(db.credentials.c.id == credential_id)
            ).mappings().one_or_none()
        if row is None or not row["is_mock"] or not row["public_share_enabled"]:
            return {"data": {"valid": False, "status": "not_registered", "credential_id": credential_id}}, 404

        submitted = {**dict(row["signed_payload"]), "signature": row["signature"]}
        result = verify_submitted_credential(conn, submitted, trusted_keys=trusted)
        import json as _json
        cid = row["id"]
        result["short_verification_code"] = f"BB-{cid.replace('CRED-', '')[:8].upper()}"
        result["canonical_payload"] = _json.dumps(dict(row["signed_payload"]), sort_keys=True, separators=(",", ":"))
        result["signature"] = row["signature"]
        return {"data": result}


@credentials_api.post("/verify")
def verify_credential_post():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be a valid JSON credential.")
    with _engine().begin() as conn:
        trusted = _trusted_keys(conn)
        result = verify_submitted_credential(conn, payload, trusted_keys=trusted)
        return {"data": result}


@credentials_api.get("/issuer/public-keys")
def list_issuer_public_keys():
    with _engine().begin() as conn:
        _trusted_keys(conn)
        rows = [
            {
                "key_id": r["id"],
                "issuer_id": r["issuer_id"],
                "algorithm": r["algorithm"],
                "public_key_pem": r["public_key_pem"],
                "status": r["status"],
            }
            for r in conn.execute(select(db.issuer_keys).order_by(db.issuer_keys.c.id)).mappings()
        ]
        return {"data": rows}


@credentials_api.post("/credentials/<credential_id>/revoke")
def revoke_credential(credential_id: str):
    _validate_credential_id(credential_id)
    _require_issuer_admin()
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")
    reason = str(payload.get("reason", "Revoked by authorized issuer.")).strip()[:200]

    with _engine().begin() as conn:
        reg = conn.execute(
            select(db.verification).where(db.verification.c.credential_id == credential_id)
        ).mappings().one_or_none()
        if reg is None:
            raise NotFound("Credential not found.")

        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        conn.execute(
            db.verification.update()
            .where(db.verification.c.credential_id == credential_id)
            .values(revoked=True, revoked_at=now, revocation_reason=reason)
        )
        return {
            "data": {
                "credential_id": credential_id,
                "revoked": True,
                "revoked_at": now.isoformat(),
                "revocation_reason": reason,
            }
        }


@credentials_api.patch("/credentials/<credential_id>/sharing")
def update_credential_sharing(credential_id: str):
    _validate_credential_id(credential_id)
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner_id(payload.get("learner_id"))
    if "public_share_enabled" not in payload or not isinstance(payload["public_share_enabled"], bool):
        raise BadRequest("public_share_enabled boolean is required.")

    with _engine().begin() as conn:
        row = conn.execute(select(db.credentials).where(db.credentials.c.id == credential_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Credential not found.")
        if row["learner_id"] != learner_id:
            raise Forbidden("Only the owning learner can toggle credential sharing.")
        conn.execute(
            db.credentials.update()
            .where(db.credentials.c.id == credential_id)
            .values(public_share_enabled=payload["public_share_enabled"])
        )
        return {
            "data": {
                "credential_id": credential_id,
                "learner_id": learner_id,
                "public_share_enabled": payload["public_share_enabled"],
            }
        }


@credentials_api.get("/credentials/<credential_id>/history")
def get_credential_history(credential_id: str):
    _validate_credential_id(credential_id)
    with _engine().connect() as conn:
        row = conn.execute(
            select(db.credentials, db.verification.c.revoked, db.verification.c.revoked_at, db.verification.c.revocation_reason)
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.id == credential_id)
        ).mappings().one_or_none()
        if row is None:
            raise NotFound("Credential not found.")
        issued_iso = row["issued_at"].isoformat() if hasattr(row["issued_at"], "isoformat") else str(row["issued_at"])
        events = [
            {
                "event": "credential_issued",
                "timestamp": issued_iso,
                "details": f"Signed with {row['public_key_id']} (Level {row['proficiency_level']}).",
            }
        ]
        if row["expires_at"]:
            exp_iso = row["expires_at"].isoformat() if hasattr(row["expires_at"], "isoformat") else str(row["expires_at"])
            events.append({"event": "expiry_scheduled", "timestamp": exp_iso, "details": "Scheduled validity boundary."})
        if row["revoked"]:
            rev_iso = row["revoked_at"].isoformat() if hasattr(row["revoked_at"], "isoformat") else str(row["revoked_at"])
            events.append({"event": "credential_revoked", "timestamp": rev_iso, "details": row["revocation_reason"] or "Revoked."})
        return {"data": {"credential_id": credential_id, "skill_id": row["skill_id"], "events": events}}
