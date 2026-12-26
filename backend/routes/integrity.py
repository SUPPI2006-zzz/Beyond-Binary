"""Privacy-aware integrity monitoring, consent-based identity checks, human review, and learner appeals."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.middleware.auth import (
    current_auth_user,
    enforce_learner_ownership,
    require_admin_or_issuer_token,
)
from backend.models import schema as db

integrity_api = Blueprint("integrity", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ALLOWED_EVENT_TYPES = {
    "tab_switch",
    "focus_loss",
    "paste_burst",
    "time_extension_used",
    "offline_sync",
    "unusual_timing",
    "duplicate_answer",
}
_ALLOWED_APPEAL_STATUSES = {"pending_review", "upheld_cleared", "confirmed_flag", "more_evidence_requested"}
DEFAULT_INTEGRITY_RETENTION_DAYS = 90


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


@integrity_api.post("/integrity/events")
def log_integrity_event():
    """Record consent-based non-invasive integrity telemetry (never alters proficiency scores)."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    session_id = str(payload.get("session_id", "")).strip()
    event_type = str(payload.get("event_type", "")).strip()
    consent_granted = bool(payload.get("consent_granted", False))
    if event_type not in _ALLOWED_EVENT_TYPES:
        raise BadRequest("Invalid integrity event_type.")

    with _engine().begin() as conn:
        sess = conn.execute(select(db.sessions).where(db.sessions.c.id == session_id)).mappings().one_or_none()
        if sess is None or sess["learner_id"] != learner_id:
            raise NotFound("Assessment session not found.")
        if not consent_granted:
            return {
                "data": {
                    "recorded": False,
                    "privacy_guardrail": "Telemetry skipped because explicit learner consent was not granted.",
                }
            }, 200

        ev_id = f"IE-{uuid.uuid4().hex[:12]}"
        retention_days = max(7, min(365, int(payload.get("retention_days", DEFAULT_INTEGRITY_RETENTION_DAYS))))
        event_details = {
            **(payload.get("details") or {}),
            "retention_days": retention_days,
            "non_punitive_explanation": (
                "Tab switching, focus loss, connectivity loss, or accessibility tools never automatically reduce scores or trigger disqualification."
            ),
        }
        conn.execute(
            db.integrity_events.insert().values(
                id=ev_id,
                session_id=session_id,
                learner_id=learner_id,
                event_type=event_type,
                consent_granted=True,
                details=event_details,
            )
        )
        return {
            "data": {
                "event_id": ev_id,
                "recorded": True,
                "retention_days": retention_days,
                "proficiency_unaffected": True,
                "non_punitive_guarantee": True,
            }
        }, 201


@integrity_api.get("/integrity/identity-check/<learner_id>")
def get_identity_check(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        row = conn.execute(
            select(db.identity_verifications).where(db.identity_verifications.c.learner_id == learner_id)
        ).mappings().one_or_none()
        if row is None:
            return {
                "data": {
                    "learner_id": learner_id,
                    "consent_granted": False,
                    "status": "not_enrolled",
                    "optional_note": "Identity check is strictly optional and consent-based.",
                }
            }
        return {
            "data": {
                "id": row["id"],
                "learner_id": row["learner_id"],
                "consent_granted": bool(row["consent_granted"]),
                "verification_method": row["verification_method"],
                "status": row["status"],
                "metadata": row["metadata_json"],
            }
        }


@integrity_api.post("/integrity/identity-check")
def upsert_identity_check():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    consent_granted = bool(payload.get("consent_granted", False))
    method = str(payload.get("verification_method", "opt_in_attestation")).strip()
    if method not in {"opt_in_attestation", "institution_sso", "government_id_simulation"}:
        raise BadRequest("Invalid verification_method.")
    if not consent_granted:
        raise BadRequest("Explicit consent_granted=true is required for optional identity check.")

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        existing = conn.execute(
            select(db.identity_verifications.c.id).where(db.identity_verifications.c.learner_id == learner_id)
        ).scalar_one_or_none()
        meta = {
            "institution": payload.get("institution", "Local Demo Institution"),
            "consented_at": datetime.now(timezone.utc).isoformat(),
            "simulation_notice": method == "government_id_simulation",
        }
        if existing:
            conn.execute(
                db.identity_verifications.update()
                .where(db.identity_verifications.c.id == existing)
                .values(consent_granted=True, verification_method=method, status="verified", metadata_json=meta)
            )
            vid = existing
        else:
            vid = f"IDV-{uuid.uuid4().hex[:12]}"
            conn.execute(
                db.identity_verifications.insert().values(
                    id=vid,
                    learner_id=learner_id,
                    consent_granted=True,
                    verification_method=method,
                    status="verified",
                    metadata_json=meta,
                )
            )
        return {"data": {"id": vid, "learner_id": learner_id, "consent_granted": True, "verification_method": method, "status": "verified"}}


@integrity_api.delete("/integrity/identity-check/<learner_id>")
def revoke_identity_check(learner_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        existing = conn.execute(
            select(db.identity_verifications.c.id).where(db.identity_verifications.c.learner_id == learner_id)
        ).scalar_one_or_none()
        if existing:
            conn.execute(
                db.identity_verifications.update()
                .where(db.identity_verifications.c.id == existing)
                .values(consent_granted=False, status="revoked")
            )
        return {"data": {"learner_id": learner_id, "status": "revoked", "consent_granted": False}}


@integrity_api.get("/integrity/flags")
def list_integrity_flags():
    learner_id = request.args.get("learner_id")
    user = current_auth_user()
    if learner_id:
        _validate_learner(learner_id)
    elif user and user["role"] != "admin":
        raise Forbidden("learner_id query or administrator role required.")
    with _engine().connect() as conn:
        stmt = select(
            db.integrity_flags.c.id.label("flag_id"),
            db.integrity_flags.c.session_id,
            db.integrity_flags.c.attempt_id,
            db.integrity_flags.c.flag_type,
            db.integrity_flags.c.severity,
            db.integrity_flags.c.details,
            db.integrity_flags.c.review_status,
            db.sessions.c.learner_id,
        ).select_from(db.integrity_flags.join(db.sessions, db.integrity_flags.c.session_id == db.sessions.c.id))
        if learner_id:
            stmt = stmt.where(db.sessions.c.learner_id == learner_id)
        rows = [dict(r) for r in conn.execute(stmt.order_by(db.integrity_flags.c.created_at.desc())).mappings()]
        return {"data": rows}


@integrity_api.post("/integrity/appeals")
def submit_appeal():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    flag_id = str(payload.get("flag_id", "")).strip()
    reason = str(payload.get("reason", "")).strip()
    if not flag_id or not reason:
        raise BadRequest("flag_id and reason are required.")

    with _engine().begin() as conn:
        flag = conn.execute(
            select(db.integrity_flags.c.id, db.sessions.c.learner_id)
            .select_from(db.integrity_flags.join(db.sessions, db.integrity_flags.c.session_id == db.sessions.c.id))
            .where(db.integrity_flags.c.id == flag_id)
        ).mappings().one_or_none()
        if flag is None:
            raise NotFound("Integrity flag not found.")
        if flag["learner_id"] != learner_id:
            raise Forbidden("You may only appeal your own integrity flags.")

        appeal_id = f"APL-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.integrity_appeals.insert().values(
                id=appeal_id,
                flag_id=flag_id,
                learner_id=learner_id,
                reason=reason[:1500],
                supporting_evidence=payload.get("supporting_evidence") or [],
                status="pending_review",
                reviewer_id=None,
                resolution_note=None,
                resolved_at=None,
            )
        )
        return {"data": {"appeal_id": appeal_id, "flag_id": flag_id, "learner_id": learner_id, "status": "pending_review"}}, 201


@integrity_api.get("/integrity/appeals")
def list_appeals():
    learner_id = request.args.get("learner_id")
    user = current_auth_user()
    if learner_id:
        _validate_learner(learner_id)
    elif user and user["role"] != "admin":
        raise Forbidden("learner_id query or administrator role required.")
    with _engine().connect() as conn:
        stmt = select(db.integrity_appeals)
        if learner_id:
            stmt = stmt.where(db.integrity_appeals.c.learner_id == learner_id)
        rows = [
            {
                **dict(r),
                "appeal_id": r["id"],
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
                "resolved_at": r["resolved_at"].isoformat() if hasattr(r["resolved_at"], "isoformat") else r["resolved_at"],
            }
            for r in conn.execute(stmt.order_by(db.integrity_appeals.c.created_at.desc())).mappings()
        ]
        return {"data": rows}


@integrity_api.patch("/integrity/appeals/<appeal_id>")
def resolve_appeal(appeal_id: str):
    reviewer_actor = require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    new_status = str(payload.get("status", "")).strip()
    if new_status not in _ALLOWED_APPEAL_STATUSES:
        raise BadRequest("Invalid appeal status.")
    reviewer_id = reviewer_actor if reviewer_actor != "issuer-admin-token" else str(payload.get("reviewer_id", "REV-HUMAN-01")).strip()
    resolution_note = str(payload.get("resolution_note", "")).strip()

    with _engine().begin() as conn:
        appeal = conn.execute(select(db.integrity_appeals).where(db.integrity_appeals.c.id == appeal_id)).mappings().one_or_none()
        if appeal is None:
            raise NotFound("Appeal not found.")
        now = datetime.now(timezone.utc)
        conn.execute(
            db.integrity_appeals.update()
            .where(db.integrity_appeals.c.id == appeal_id)
            .values(
                status=new_status,
                reviewer_id=reviewer_id,
                resolution_note=resolution_note,
                resolved_at=now,
            )
        )
        # Update underlying integrity flag review status
        flag_status = "cleared" if new_status == "upheld_cleared" else ("confirmed" if new_status == "confirmed_flag" else "pending_review")
        conn.execute(
            db.integrity_flags.update()
            .where(db.integrity_flags.c.id == appeal["flag_id"])
            .values(review_status=flag_status)
        )
        # Notify learner
        conn.execute(
            db.notifications.insert().values(
                id=f"NOTIF-{uuid.uuid4().hex[:12]}",
                recipient_id=appeal["learner_id"],
                recipient_role="learner",
                kind="appeal_resolution",
                title="Integrity Appeal Updated",
                body=f"Your appeal {appeal_id} was marked '{new_status}'. {resolution_note}",
                link_path="/assessment",
                is_read=False,
            )
        )
        return {
            "data": {
                "appeal_id": appeal_id,
                "status": new_status,
                "flag_review_status": flag_status,
                "reviewer_id": reviewer_id,
                "resolution_note": resolution_note,
            }
        }
