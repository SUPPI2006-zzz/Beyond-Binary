"""Strict registration validation, auth event monitoring, and MFA-protected CEO admin endpoints."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, current_app, g, request
from sqlalchemy import func, select
from werkzeug.exceptions import BadRequest, Conflict, NotFound

from backend.middleware.auth import require_auth, require_role
from backend.models import schema as db
from backend.services.rag_assistant import generation_provider_status
from backend.services.rag_retrieval import EmbeddingProvider

admin_auth_api = Blueprint("admin_auth", __name__, url_prefix="/api")

_MIN_PASSWORD_LENGTH = 12
_ALLOWED_PUBLIC_ROLES = {"learner", "recruiter"}
_ALLOWED_ADMIN_ROLES = {"learner", "recruiter", "admin"}
_ALLOWED_ACCOUNT_STATUSES = {"active", "suspended", "pending_approval"}


def _engine():
    return current_app.extensions["database"]


def _audit(conn, *, actor_id: str, action: str, target_id: str | None, outcome: str, context: dict[str, Any]):
    corr_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:12]
    conn.execute(
        db.admin_audit_logs.insert().values(
            id=f"AUD-{uuid.uuid4().hex[:12]}",
            actor_id=actor_id,
            action=action,
            target_id=target_id,
            outcome=outcome,
            correlation_id=corr_id,
            context_json=context,
        )
    )


@admin_auth_api.post("/auth/validate-registration")
def validate_registration():
    """Strict server-side validation for learner/recruiter signup before Supabase Auth submission."""
    payload = request.get_json(silent=True) or {}
    errors: dict[str, str] = {}

    raw_email = str(payload.get("email", "")).strip()
    if not raw_email:
        errors["email"] = "Email address is required."
    elif len(raw_email) > 254:
        errors["email"] = "Email address must be 254 characters or fewer."
    else:
        try:
            validated = validate_email(raw_email, check_deliverability=False)
            raw_email = validated.normalized
        except EmailNotValidError as exc:
            errors["email"] = str(exc)

    password = str(payload.get("password", ""))
    confirm = str(payload.get("password_confirm", ""))
    if len(password) < _MIN_PASSWORD_LENGTH:
        errors["password"] = f"Password must be at least {_MIN_PASSWORD_LENGTH} characters."
    if password != confirm:
        errors["password_confirm"] = "Passwords do not match."

    full_name = str(payload.get("full_name", "")).strip()
    if not full_name or len(full_name) > 120:
        errors["full_name"] = "Full name is required (max 120 characters)."

    account_type = str(payload.get("account_type", "learner")).strip().lower()
    if account_type not in _ALLOWED_PUBLIC_ROLES:
        errors["account_type"] = "Public registration only permits 'learner' or 'recruiter'."

    if payload.get("privacy_consent") is not True:
        errors["privacy_consent"] = "Privacy consent is required."

    if errors:
        return {"error": {"code": 400, "message": "Validation failed.", "fields": errors}}, 400

    return {
        "data": {
            "valid": True,
            "normalized_email": raw_email,
            "account_type": account_type,
            "email_confirmation_required": True,
        }
    }


@admin_auth_api.get("/auth/me")
@require_auth
def auth_me():
    """Return the authenticated user's trusted server-managed identity and role."""
    return {"data": g.auth_user}


@admin_auth_api.post("/auth/session-event")
@require_auth
def record_session_event():
    """Record deduplicated authentication activity for the current verified user."""
    payload = request.get_json(silent=True) or {}
    event_type = str(payload.get("event_type", "first_app_access")).strip()
    allowed_events = {"registration_created", "email_verified", "successful_login", "first_app_access", "logout"}
    if event_type not in allowed_events:
        raise BadRequest("Unsupported event_type.")

    user = g.auth_user
    session_key = str(payload.get("session_id") or user.get("session_id") or uuid.uuid4().hex[:12])
    event_key = f"{user['user_id']}:{event_type}:{session_key}"

    with _engine().begin() as conn:
        existing = conn.execute(select(db.auth_events.c.id).where(db.auth_events.c.event_key == event_key)).scalar_one_or_none()
        if existing:
            return {"data": {"recorded": False, "duplicate": True, "event_id": existing}}
        ev_id = f"AE-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.auth_events.insert().values(
                id=ev_id,
                user_id=user["user_id"],
                event_key=event_key,
                event_type=event_type,
                outcome="success",
                correlation_id=request.headers.get("X-Request-Id") or uuid.uuid4().hex[:12],
                metadata_json={"aal": user.get("aal")},
            )
        )
        if event_type in {"successful_login", "first_app_access"}:
            conn.execute(
                db.account_statuses.update()
                .where(db.account_statuses.c.user_id == user["user_id"])
                .values(last_login_at=datetime.now(timezone.utc))
            )
        return {"data": {"recorded": True, "duplicate": False, "event_id": ev_id}}, 201


@admin_auth_api.get("/admin/overview")
@require_role("admin", require_mfa=True)
def admin_overview():
    """CEO Control Panel metrics separating real accounts from synthetic demo data."""
    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)
    month_ago = now - timedelta(days=30)

    with _engine().connect() as conn:
        real_accounts = db.account_statuses.c.is_mock.is_(False)
        total_accounts = conn.scalar(select(func.count()).select_from(db.account_statuses).where(real_accounts)) or 0
        verified_accounts = conn.scalar(select(func.count()).select_from(db.account_statuses).where(real_accounts, db.account_statuses.c.email_verified.is_(True))) or 0
        suspended_accounts = conn.scalar(select(func.count()).select_from(db.account_statuses).where(real_accounts, db.account_statuses.c.status == "suspended")) or 0
        by_role = dict(
            conn.execute(select(db.account_statuses.c.role, func.count()).where(real_accounts).group_by(db.account_statuses.c.role)).all()
        )
        new_today = conn.scalar(select(func.count()).select_from(db.account_statuses).where(real_accounts, db.account_statuses.c.created_at >= day_ago)) or 0
        dau = conn.scalar(select(func.count(func.distinct(db.auth_events.c.user_id))).where(db.auth_events.c.created_at >= day_ago, db.auth_events.c.outcome == "success")) or 0
        mau = conn.scalar(select(func.count(func.distinct(db.auth_events.c.user_id))).where(db.auth_events.c.created_at >= month_ago, db.auth_events.c.outcome == "success")) or 0

        platform = {
            "completed_assessments": conn.scalar(select(func.count()).select_from(db.sessions).where(db.sessions.c.status == "completed")) or 0,
            "confirmed_skill_profiles": conn.scalar(select(func.count()).select_from(db.learner_skills)) or 0,
            "roadmaps_generated": conn.scalar(select(func.count()).select_from(db.roadmaps)) or 0,
            "credentials_issued": conn.scalar(select(func.count()).select_from(db.credentials)) or 0,
            "credentials_revoked": conn.scalar(select(func.count()).select_from(db.verification).where(db.verification.c.revoked.is_(True))) or 0,
            "fictional_organizations": conn.scalar(select(func.count()).select_from(db.organizations)) or 0,
            "active_job_postings": conn.scalar(select(func.count()).select_from(db.postings).where(db.postings.c.status == "active")) or 0,
            "applications": conn.scalar(select(func.count()).select_from(db.job_applications)) or 0,
            "shortlists": conn.scalar(select(func.count()).select_from(db.recruiter_shortlists)) or 0,
            "chat_sessions": conn.scalar(select(func.count()).select_from(db.chats)) or 0,
            "rag_documents": conn.scalar(select(func.count()).select_from(db.documents)) or 0,
        }

        return {
            "data": {
                "accounts": {
                    "total_real_accounts": total_accounts,
                    "verified_accounts": verified_accounts,
                    "unverified_accounts": max(0, total_accounts - verified_accounts),
                    "suspended_accounts": suspended_accounts,
                    "by_role": by_role,
                    "new_registrations_24h": new_today,
                    "daily_active_users_24h": dau,
                    "monthly_active_users_30d": mau,
                    "active_user_definition": "Distinct authenticated users with a successful app-access or login event in the window.",
                },
                "platform_activity": platform,
                "ai_status": {
                    "generation": generation_provider_status(),
                    "embeddings": EmbeddingProvider.status(),
                },
                "system_health": {"database": "ok", "api": "ok", "as_of": now.isoformat()},
            }
        }


@admin_auth_api.get("/admin/users")
@require_role("admin", require_mfa=True)
def admin_list_users():
    q = (request.args.get("q") or "").strip().lower()
    role_filter = request.args.get("role")
    status_filter = request.args.get("status")

    with _engine().connect() as conn:
        stmt = select(db.account_statuses).where(db.account_statuses.c.is_mock.is_(False))
        if role_filter in _ALLOWED_ADMIN_ROLES:
            stmt = stmt.where(db.account_statuses.c.role == role_filter)
        if status_filter in _ALLOWED_ACCOUNT_STATUSES:
            stmt = stmt.where(db.account_statuses.c.status == status_filter)
        rows = conn.execute(stmt.order_by(db.account_statuses.c.created_at.desc()).limit(100)).mappings().all()
        items = []
        for r in rows:
            if q and q not in r["email"].lower() and q not in r["display_name"].lower():
                continue
            items.append({
                "user_id": r["user_id"],
                "email": r["email"],
                "display_name": r["display_name"],
                "role": r["role"],
                "status": r["status"],
                "email_verified": r["email_verified"],
                "last_login_at": r["last_login_at"].isoformat() if r["last_login_at"] else None,
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            })
        return {"data": items}


@admin_auth_api.patch("/admin/users/<user_id>")
@require_role("admin", require_mfa=True)
def admin_update_user(user_id: str):
    payload = request.get_json(silent=True) or {}
    actor = g.auth_user["user_id"]

    with _engine().begin() as conn:
        target = conn.execute(select(db.account_statuses).where(db.account_statuses.c.user_id == user_id)).mappings().one_or_none()
        if target is None:
            raise NotFound("Account not found.")

        updates: dict[str, Any] = {}
        new_role = payload.get("role")
        new_status = payload.get("status")

        if new_role is not None:
            if new_role not in _ALLOWED_ADMIN_ROLES:
                raise BadRequest("Invalid role.")
            updates["role"] = new_role
        if new_status is not None:
            if new_status not in _ALLOWED_ACCOUNT_STATUSES:
                raise BadRequest("Invalid status.")
            updates["status"] = new_status

        if not updates:
            raise BadRequest("No valid updates supplied.")

        # Prevent removing or suspending the final active administrator
        if target["role"] == "admin" and target["status"] == "active":
            demoting = updates.get("role") not in (None, "admin")
            suspending = updates.get("status") in ("suspended", "pending_approval")
            if demoting or suspending:
                active_admins = conn.scalar(
                    select(func.count()).select_from(db.account_statuses).where(
                        db.account_statuses.c.role == "admin",
                        db.account_statuses.c.status == "active",
                    )
                ) or 0
                if active_admins <= 1:
                    raise Conflict("Cannot remove or suspend the final active administrator.")

        conn.execute(db.account_statuses.update().where(db.account_statuses.c.user_id == user_id).values(**updates))
        _audit(conn, actor_id=actor, action="admin_update_account", target_id=user_id, outcome="success", context=updates)
        return {"data": {"user_id": user_id, **updates}}


@admin_auth_api.get("/admin/activity")
@require_role("admin", require_mfa=True)
def admin_activity():
    with _engine().connect() as conn:
        rows = [
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "event_type": r["event_type"],
                "outcome": r["outcome"],
                "metadata": r["metadata_json"],
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(select(db.auth_events).order_by(db.auth_events.c.created_at.desc()).limit(50)).mappings()
        ]
        return {"data": rows, "meta": {"delivery": "protected_polling"}}


@admin_auth_api.get("/admin/audit-logs")
@require_role("admin", require_mfa=True)
def admin_audit_logs():
    with _engine().connect() as conn:
        rows = [
            {
                "id": r["id"],
                "actor_id": r["actor_id"],
                "action": r["action"],
                "target_id": r["target_id"],
                "outcome": r["outcome"],
                "correlation_id": r["correlation_id"],
                "context": r["context_json"],
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(select(db.admin_audit_logs).order_by(db.admin_audit_logs.c.created_at.desc()).limit(100)).mappings()
        ]
        return {"data": rows}
