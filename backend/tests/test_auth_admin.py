"""Phase 9 tests: Production DB fail-closed, strict registration validation, JWT, RBAC, MFA aal2 & audit logs."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.app import create_app
from backend.config import database_url
from backend.models import schema as db
from backend.scripts.seed import seed

_SECRET = "test-only-hs256-secret-32-bytes-long!"
_ISS = "https://example.supabase.co/auth/v1"
_AUD = "authenticated"


def _make_token(sub: str, *, aal: str = "aal1", role_meta: str = "learner", exp_delta_s: int = 3600, iss: str = _ISS, aud: str = _AUD, secret: str = _SECRET) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": sub,
            "email": f"{sub}@example.com",
            "aud": aud,
            "iss": iss,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(seconds=exp_delta_s)).timestamp()),
            "aal": aal,
            "session_id": f"sess-{sub}",
            "user_metadata": {"role": role_meta},
        },
        secret,
        algorithm="HS256",
    )


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p9") / "test_p9.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("SUPABASE_JWT_SECRET", _SECRET)
        mp.setenv("SUPABASE_JWT_ISSUER", _ISS)
        mp.setenv("SUPABASE_JWT_AUDIENCE", _AUD)
        application = create_app(f"sqlite:///{path}")
        seed(application.extensions["database"])
        with application.extensions["database"].begin() as conn:
            for uid, role, status in (
                ("usr-learner", "learner", "active"),
                ("usr-suspended", "learner", "suspended"),
                ("usr-admin", "admin", "active"),
            ):
                conn.execute(db.users.insert().values(id=uid, login=f"{uid}@example.com", password_hash="supabase-managed"))
                conn.execute(db.account_statuses.insert().values(
                    id=f"ACC-{uid}", user_id=uid, email=f"{uid}@example.com",
                    display_name=uid, role=role, status=status, email_verified=True, is_mock=False,
                ))
        yield application
        application.extensions["database"].dispose()


def test_production_fails_closed_without_database_url(monkeypatch):
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        database_url()


def test_strict_registration_validation(app):
    client = app.test_client()

    # Empty / malformed email / weak password / self-assigned admin / missing consent
    bad = client.post(
        "/api/auth/validate-registration",
        json={
            "email": "not-an-email",
            "password": "short",
            "password_confirm": "mismatch",
            "full_name": "",
            "account_type": "admin",
            "privacy_consent": False,
        },
    )
    assert bad.status_code == 400
    fields = bad.json["error"]["fields"]
    assert {"email", "password", "password_confirm", "full_name", "account_type", "privacy_consent"}.issubset(fields.keys())

    # Valid passphrase with spaces & uncommon domain
    ok = client.post(
        "/api/auth/validate-registration",
        json={
            "email": "learner@example.in",
            "password": "correct horse battery staple",
            "password_confirm": "correct horse battery staple",
            "full_name": "Demo Learner",
            "account_type": "learner",
            "privacy_consent": True,
        },
    )
    assert ok.status_code == 200 and ok.json["data"]["email_confirmation_required"] is True


def test_jwt_negative_cases_rbac_mfa_and_suspension(app):
    client = app.test_client()

    # Missing token -> 401
    assert client.get("/api/admin/overview").status_code == 401
    # Tampered signature -> 401
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {_make_token('usr-admin', aal='aal2', secret='wrong-secret-key-32-bytes-long!!')}"}).status_code == 401
    # Wrong issuer / audience / expired -> 401
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {_make_token('usr-admin', aal='aal2', iss='https://evil.invalid')}"}).status_code == 401
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {_make_token('usr-admin', aal='aal2', aud='other')}"}).status_code == 401
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {_make_token('usr-admin', aal='aal2', exp_delta_s=-10)}"}).status_code == 401

    # Client-side user_metadata.role='admin' escalation ignored -> 403!
    escalate = _make_token("usr-learner", aal="aal2", role_meta="admin")
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {escalate}"}).status_code == 403

    # Suspended account rejected -> 403!
    susp = _make_token("usr-suspended", aal="aal1")
    assert client.post("/api/auth/session-event", headers={"Authorization": f"Bearer {susp}"}, json={"event_type": "successful_login"}).status_code == 403

    # Admin without MFA (aal1) rejected -> 403!
    admin_aal1 = _make_token("usr-admin", aal="aal1")
    assert client.get("/api/admin/overview", headers={"Authorization": f"Bearer {admin_aal1}"}).status_code == 403

    # Valid admin with aal2 succeeds -> 200 & security headers present!
    admin_aal2 = _make_token("usr-admin", aal="aal2")
    hdrs = {"Authorization": f"Bearer {admin_aal2}"}
    ov = client.get("/api/admin/overview", headers=hdrs)
    assert ov.status_code == 200
    assert ov.headers.get("X-Frame-Options") == "DENY"
    assert ov.headers.get("Content-Security-Policy")
    assert ov.json["data"]["accounts"]["total_real_accounts"] == 3

    # Login event deduplication
    ev1 = client.post("/api/auth/session-event", headers=hdrs, json={"event_type": "successful_login", "session_id": "s-1"})
    ev2 = client.post("/api/auth/session-event", headers=hdrs, json={"event_type": "successful_login", "session_id": "s-1"})
    assert ev1.status_code == 201 and ev1.json["data"]["recorded"] is True
    assert ev2.status_code == 200 and ev2.json["data"]["duplicate"] is True

    # Cannot suspend/demote the final active admin -> 409!
    assert client.patch("/api/admin/users/usr-admin", headers=hdrs, json={"status": "suspended"}).status_code == 409

    # Suspend learner creates immutable audit log
    upd = client.patch("/api/admin/users/usr-learner", headers=hdrs, json={"status": "suspended"})
    assert upd.status_code == 200
    logs = client.get("/api/admin/audit-logs", headers=hdrs)
    assert logs.status_code == 200 and any(l["target_id"] == "usr-learner" for l in logs.json["data"])


def test_production_auth_gate_blocks_all_protected_phase2_to_7_routes(app, monkeypatch):
    client = app.test_client()
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    # Public routes stay accessible
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/skills").status_code == 200
    assert client.get("/api/jobs").status_code == 200
    assert client.get("/api/analytics/skill-demand").status_code == 200

    # Protected routes MUST return 401 without Bearer token in production!
    for method, path in (
        ("POST", "/api/resumes/analyze-text"),
        ("POST", "/api/assessments/start"),
        ("POST", "/api/roadmaps/generate"),
        ("POST", "/api/credentials/issue"),
        ("POST", "/api/chat/sessions"),
        ("POST", "/api/jobs"),
        ("GET", "/api/auth/me"),
    ):
        resp = client.open(path, method=method, json={})
        assert resp.status_code == 401, f"Expected 401 for {method} {path}, got {resp.status_code}"

    # Valid Bearer token passes /api/auth/me with server-managed role
    admin_tok = _make_token("usr-admin", aal="aal2")
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_tok}"})
    assert me.status_code == 200 and me.json["data"]["role"] == "admin"
