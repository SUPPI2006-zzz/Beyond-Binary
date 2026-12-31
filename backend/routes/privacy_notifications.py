"""Notifications center, privacy data export/deletion requests, and real runtime monitoring."""
from __future__ import annotations

import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import delete, func, select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.config import is_production
from backend.middleware.auth import current_auth_user, enforce_learner_ownership
from backend.models import schema as db

privacy_notifications_api = Blueprint("privacy_notifications", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_START_TIME = time.monotonic()


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _enforce_notification_recipient(recipient_id: str) -> None:
    user = current_auth_user()
    if user is None:
        return
    if user["role"] == "admin":
        return
    allowed = {
        i
        for i in (
            user.get("user_id"),
            user.get("learner_id"),
            user.get("recruiter_id"),
            user.get("officer_id"),
        )
        if i
    }
    if recipient_id not in allowed:
        raise Forbidden("Access denied: cannot view or modify another user's notifications.")


@privacy_notifications_api.get("/notifications")
def list_notifications():
    recipient_id = str(request.args.get("recipient_id", "")).strip()
    if not recipient_id:
        raise BadRequest("recipient_id is required.")
    _enforce_notification_recipient(recipient_id)
    with _engine().connect() as conn:
        rows = [
            {
                "notification_id": r["id"],
                "recipient_id": r["recipient_id"],
                "recipient_role": r["recipient_role"],
                "kind": r["kind"],
                "title": r["title"],
                "body": r["body"],
                "link_path": r["link_path"],
                "is_read": bool(r["is_read"]),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.notifications)
                .where(db.notifications.c.recipient_id == recipient_id)
                .order_by(db.notifications.c.created_at.desc())
                .limit(50)
            ).mappings()
        ]
        return {"data": rows, "meta": {"unread_count": sum(1 for r in rows if not r["is_read"])}}


@privacy_notifications_api.patch("/notifications/<notification_id>/read")
def mark_notification_read(notification_id: str):
    with _engine().begin() as conn:
        row = conn.execute(select(db.notifications).where(db.notifications.c.id == notification_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Notification not found.")
        _enforce_notification_recipient(row["recipient_id"])
        conn.execute(db.notifications.update().where(db.notifications.c.id == notification_id).values(is_read=True))
        return {"data": {"notification_id": notification_id, "is_read": True}}


@privacy_notifications_api.get("/privacy/export/<learner_id>")
def export_learner_data(learner_id: str):
    """Complete GDPR/DPDP-aligned personal data export for a learner."""
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
        if learner is None:
            raise NotFound("Learner not found.")

        def _rows(table):
            return [
                {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in dict(r).items()}
                for r in conn.execute(select(table).where(table.c.learner_id == learner_id)).mappings()
            ]

        export_payload = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "learner_id": learner_id,
            "profile": {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in dict(learner).items()},
            "claimed_skills": _rows(db.claims),
            "resume_analyses": _rows(db.resumes),
            "verification_artifacts": _rows(db.verification_artifacts),
            "project_defences": _rows(db.project_defences),
            "demonstrated_skill_profiles": _rows(db.learner_skills),
            "evidence_receipts": _rows(db.evidence_receipts),
            "digital_credentials": _rows(db.credentials),
            "learning_roadmaps": _rows(db.roadmaps),
            "accessibility_profile": _rows(db.accessibility_profiles),
            "placement_consent": _rows(db.placement_consents),
            "engagement": _rows(db.learner_engagement),
        }
        conn.execute(
            db.privacy_requests.insert().values(
                id=f"PRV-{uuid.uuid4().hex[:10]}",
                learner_id=learner_id,
                request_type="export",
                status="completed",
                details_json={"tables_exported": len(export_payload) - 2},
            )
        )
        return {"data": export_payload}


@privacy_notifications_api.post("/privacy/delete-request")
def request_learner_data_deletion():
    """Delete learner-owned optional artifacts/engagement/consents or record deletion request with audit trail."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    confirm = bool(payload.get("confirm", False))
    scope = str(payload.get("scope", "optional_artifacts_and_engagement")).strip()
    if scope not in {"optional_artifacts_and_engagement", "full_purge_request"}:
        raise BadRequest("Invalid deletion scope.")

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.id).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if learner is None:
            raise NotFound("Learner not found.")

        deleted_counts: dict[str, int] = {}
        if confirm and scope == "optional_artifacts_and_engagement":
            for name, tbl in (
                ("verification_artifacts", db.verification_artifacts),
                ("community_posts", db.community_posts),
                ("learner_engagement", db.learner_engagement),
                ("placement_consents", db.placement_consents),
                ("identity_verifications", db.identity_verifications),
                ("accessibility_profiles", db.accessibility_profiles),
            ):
                res = conn.execute(delete(tbl).where(tbl.c.learner_id == learner_id))
                deleted_counts[name] = res.rowcount or 0
            status = "completed"
        else:
            status = "pending_confirmation"

        req_id = f"PRV-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.privacy_requests.insert().values(
                id=req_id,
                learner_id=learner_id,
                request_type="deletion",
                status=status,
                details_json={"scope": scope, "deleted_counts": deleted_counts},
            )
        )
        return {"data": {"request_id": req_id, "learner_id": learner_id, "status": status, "deleted_counts": deleted_counts}}, 201


@privacy_notifications_api.get("/monitoring/metrics")
def monitoring_metrics():
    """Real process uptime and live SQL table counts (no fabricated telemetry)."""
    user = current_auth_user()
    if user is not None and user["role"] != "admin":
        raise Forbidden("Administrator role required for runtime monitoring.")
    if is_production() and (user is None or user.get("aal") != "aal2"):
        raise Forbidden("Administrator MFA (aal2) required for runtime monitoring.")
    t0 = time.perf_counter()
    with _engine().connect() as conn:
        counts = {
            "learners": conn.scalar(select(func.count()).select_from(db.learners)) or 0,
            "assessments": conn.scalar(select(func.count()).select_from(db.sessions)) or 0,
            "evidence_receipts": conn.scalar(select(func.count()).select_from(db.evidence_receipts)) or 0,
            "credentials": conn.scalar(select(func.count()).select_from(db.credentials)) or 0,
            "interviews": conn.scalar(select(func.count()).select_from(db.interview_sessions)) or 0,
            "campus_drives": conn.scalar(select(func.count()).select_from(db.campus_drives)) or 0,
            "role_challenges": conn.scalar(select(func.count()).select_from(db.role_challenges)) or 0,
        }
    db_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "data": {
            "uptime_seconds": round(time.monotonic() - _START_TIME, 1),
            "db_probe_latency_ms": db_ms,
            "live_counts": counts,
            "measured_in_process": True,
        }
    }


@privacy_notifications_api.get("/privacy/audit/<learner_id>")
def get_learner_privacy_audit(learner_id: str):
    """Unified learner privacy & consent audit summary across sharing, placement, identity & accessibility."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        exists = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not exists:
            raise NotFound("Learner not found.")
        pref = conn.execute(select(db.learner_preferences).where(db.learner_preferences.c.learner_id == learner_id)).mappings().one_or_none()
        plc = conn.execute(select(db.placement_consents).where(db.placement_consents.c.learner_id == learner_id)).mappings().one_or_none()
        ident = conn.execute(select(db.identity_verifications).where(db.identity_verifications.c.learner_id == learner_id)).mappings().one_or_none()
        eng = conn.execute(select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)).mappings().one_or_none()
        return {
            "data": {
                "learner_id": learner_id,
                "recruiter_discoverable": bool(pref["discoverable"]) if pref else True,
                "blind_review_preferred": bool(pref["blind_review"]) if pref else False,
                "placement_consent_granted": bool(plc["consent_granted"]) if plc else False,
                "identity_verification_status": ident["status"] if ident else "not_enrolled",
                "leaderboard_opt_in": bool(eng["opt_in_leaderboard"]) if eng else False,
                "data_retention_policy": "90-day integrity telemetry retention; learner-initiated export & deletion supported.",
            }
        }
