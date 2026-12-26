"""Phase 0 Security & RBAC Regression Suite: default-deny, cross-account/cross-org isolation, MFA, and expired JWT."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment

_SECRET = "phase0-security-test-secret-32b!"
_ISS = "https://sec-test.supabase.co/auth/v1"
_AUD = "authenticated"


def _tok(
    sub: str,
    *,
    aal: str = "aal1",
    role_meta: str = "learner",
    exp_delta_s: int = 3600,
) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": sub,
            "email": f"{sub}@example.invalid",
            "aud": _AUD,
            "iss": _ISS,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(seconds=exp_delta_s)).timestamp()),
            "aal": aal,
            "session_id": f"sess-{sub}",
            "user_metadata": {"role": role_meta, "requested_account_type": role_meta},
        },
        _SECRET,
        algorithm="HS256",
    )


@pytest.fixture(scope="module")
def sec_app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_sec0") / "sec0.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("SUPABASE_JWT_SECRET", _SECRET)
        mp.setenv("SUPABASE_JWT_ISSUER", _ISS)
        mp.setenv("SUPABASE_JWT_AUDIENCE", _AUD)
        mp.setenv("BEYOND_BINARY_ENV", "production")

        app = create_app(f"sqlite:///{path}")
        engine = app.extensions["database"]
        seed(engine)
        seed_recruitment(engine)

        with engine.begin() as conn:
            # Isolated synthetic test accounts mapped to mock learners, recruiters across 2 orgs, placement officer, admin, suspended
            accounts = (
                ("usr-sec-l1", "learner", "active"),
                ("usr-sec-l2", "learner", "active"),
                ("usr-sec-rec1", "recruiter", "active"),
                ("usr-sec-rec2", "recruiter", "active"),
                ("usr-sec-po", "learner", "active"),  # officer linked via placement_officers
                ("usr-sec-admin", "admin", "active"),
                ("usr-sec-susp", "learner", "suspended"),
            )
            for uid, role, status in accounts:
                conn.execute(db.users.insert().values(id=uid, login=f"{uid}@example.invalid", password_hash="jwt-managed"))
                conn.execute(db.account_statuses.insert().values(
                    id=f"ACC-{uid}",
                    user_id=uid,
                    email=f"{uid}@example.invalid",
                    display_name=uid,
                    role=role,
                    status=status,
                    email_verified=True,
                    is_mock=False,
                ))

            # Bind usr-sec-l1 -> L001, usr-sec-l2 -> L002
            conn.execute(db.learners.update().where(db.learners.c.id == "L001").values(user_id="usr-sec-l1"))
            conn.execute(db.learners.update().where(db.learners.c.id == "L002").values(user_id="usr-sec-l2"))
            # Bind usr-sec-rec1 -> REC01 (ORG01), usr-sec-rec2 -> REC03 (ORG03)
            conn.execute(db.recruiters.update().where(db.recruiters.c.id == "REC01").values(user_id="usr-sec-rec1"))
            conn.execute(db.recruiters.update().where(db.recruiters.c.id == "REC03").values(user_id="usr-sec-rec2"))
            # Bind placement officer
            conn.execute(db.placement_officers.insert().values(
                id="PO-SEC-01",
                user_id="usr-sec-po",
                institution_name="Sec Test Institute",
                display_name="Officer One",
                department="Placement",
                is_mock=True,
            ))
            # Create an application by L001 on JOB01 (owned by REC01 / ORG01)
            conn.execute(db.job_applications.insert().values(
                id="APP-SEC000000001",
                posting_id="JOB01",
                learner_id="L001",
                status="submitted",
                cover_note="Test",
            ))

        yield app
        engine.dispose()


def test_default_deny_public_endpoints_and_expired_tokens(sec_app, monkeypatch):
    monkeypatch.setenv("SUPABASE_JWT_SECRET", _SECRET)
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", _ISS)
    monkeypatch.setenv("SUPABASE_JWT_AUDIENCE", _AUD)
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    client = sec_app.test_client()

    # Legitimate public endpoints remain accessible
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/skills").status_code == 200
    assert client.get("/api/jobs").status_code == 200
    assert client.get("/api/issuer/public-keys").status_code == 200
    assert client.get("/api/resumes/ocr-capabilities").status_code == 200

    # Candidate discovery MUST NOT be public in production
    assert client.get("/api/jobs/JOB01/candidates").status_code == 401
    assert client.get("/api/privacy/export/L001").status_code == 401
    assert client.get("/api/placement/dashboard").status_code == 401
    assert client.get("/api/monitoring/metrics").status_code == 401
    assert client.get("/api/notifications?recipient_id=L001").status_code == 401

    # Expired token rejected (401)
    expired = _tok("usr-sec-l1", exp_delta_s=-30)
    assert client.get("/api/learners/L001/skills", headers={"Authorization": f"Bearer {expired}"}).status_code == 401

    # Suspended user rejected (403)
    susp = _tok("usr-sec-susp")
    assert client.get("/api/skills", headers={"Authorization": f"Bearer {susp}"}).status_code == 200
    assert client.get("/api/notifications?recipient_id=usr-sec-susp", headers={"Authorization": f"Bearer {susp}"}).status_code == 403


def test_cross_account_learner_isolation_and_role_escalation_blocked(sec_app, monkeypatch):
    monkeypatch.setenv("SUPABASE_JWT_SECRET", _SECRET)
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", _ISS)
    monkeypatch.setenv("SUPABASE_JWT_AUDIENCE", _AUD)
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    client = sec_app.test_client()
    # Learner L001 tries client-side role escalation via user_metadata.role='admin'/'recruiter'
    l1_escalated = {"Authorization": f"Bearer {_tok('usr-sec-l1', aal='aal2', role_meta='admin')}"}

    # Own data works
    assert client.get("/api/learners/L001/skills", headers=l1_escalated).status_code == 200
    assert client.get("/api/privacy/export/L001", headers=l1_escalated).status_code == 200
    assert client.get("/api/notifications?recipient_id=L001", headers=l1_escalated).status_code == 200

    # Cross-account learner access blocked (403)
    assert client.get("/api/learners/L002/skills", headers=l1_escalated).status_code == 403
    assert client.get("/api/privacy/export/L002", headers=l1_escalated).status_code == 403
    assert client.post("/api/privacy/delete-request", headers=l1_escalated, json={"learner_id": "L002", "confirm": True}).status_code == 403
    assert client.post("/api/assessments/start", headers=l1_escalated, json={"learner_id": "L002", "mode": "quick"}).status_code == 403
    assert client.get("/api/claims/classified/L002", headers=l1_escalated).status_code == 403
    assert client.get("/api/notifications?recipient_id=L002", headers=l1_escalated).status_code == 403

    # Learner cannot execute recruiter, placement, reviewer, or admin mutations (403)
    assert client.post("/api/jobs", headers=l1_escalated, json={"recruiter_id": "REC01", "role_id": "J01", "title": "Hack", "description": "Hack", "salary_min": 100, "salary_max": 200, "requirements": [{"skill_id": "S01"}]}).status_code == 403
    assert client.post("/api/innovations/role-challenge-studio", headers=l1_escalated, json={"recruiter_id": "REC01", "skill_id": "S01", "title": "T", "prompt_en": "P"}).status_code == 403
    assert client.post("/api/innovations/reviewer-calibration", headers=l1_escalated, json={"reviewer_id": "REV", "probe_id": "1", "reviewer_score": 4}).status_code == 403
    assert client.post("/api/placement/drives", headers=l1_escalated, json={"organization_name": "X", "role_id": "J01", "title": "Drive", "drive_date": "2027-01-01"}).status_code == 403
    assert client.patch("/api/integrity/appeals/APL-MISSING", headers=l1_escalated, json={"status": "upheld_cleared"}).status_code == 403
    assert client.get("/api/monitoring/metrics", headers=l1_escalated).status_code == 403


def test_cross_organization_recruiter_and_admin_mfa_enforcement(sec_app, monkeypatch):
    monkeypatch.setenv("SUPABASE_JWT_SECRET", _SECRET)
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", _ISS)
    monkeypatch.setenv("SUPABASE_JWT_AUDIENCE", _AUD)
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    client = sec_app.test_client()
    rec1_hdrs = {"Authorization": f"Bearer {_tok('usr-sec-rec1')}"}  # REC01 / ORG01
    rec2_hdrs = {"Authorization": f"Bearer {_tok('usr-sec-rec2')}"}  # REC03 / ORG03
    po_hdrs = {"Authorization": f"Bearer {_tok('usr-sec-po')}"}
    admin_aal1 = {"Authorization": f"Bearer {_tok('usr-sec-admin', aal='aal1')}"}
    admin_aal2 = {"Authorization": f"Bearer {_tok('usr-sec-admin', aal='aal2')}"}

    # REC01 owns JOB01 (ORG01) & APP-SEC000000001
    assert client.get("/api/jobs/JOB01/candidates", headers=rec1_hdrs).status_code == 200
    assert client.patch("/api/applications/APP-SEC000000001/pipeline", headers=rec1_hdrs, json={"stage": "screening"}).status_code == 200

    # Cross-organization: REC03 (ORG03) CANNOT access JOB01 candidates, edit JOB01, or mutate APP-SEC000000001 (403)
    assert client.get("/api/jobs/JOB01/candidates", headers=rec2_hdrs).status_code == 403
    assert client.patch("/api/jobs/JOB01", headers=rec2_hdrs, json={"recruiter_id": "REC01", "title": "Hijacked"}).status_code == 403
    assert client.patch("/api/applications/APP-SEC000000001/pipeline", headers=rec2_hdrs, json={"stage": "rejected"}).status_code == 403

    # Recruiter cannot access learner-only assessment/export routes (403)
    assert client.get("/api/privacy/export/L001", headers=rec1_hdrs).status_code == 403

    # Registered placement officer can access /api/placement/*
    assert client.get("/api/placement/dashboard", headers=po_hdrs).status_code == 200
    assert client.post("/api/placement/drives", headers=po_hdrs, json={"organization_name": "SecOrg", "role_id": "J01", "title": "Sec Drive", "drive_date": "2027-04-01"}).status_code == 201

    # Admin MFA (aal2) preserved on admin & monitoring routes
    assert client.get("/api/admin/overview", headers=admin_aal1).status_code == 403
    assert client.get("/api/monitoring/metrics", headers=admin_aal1).status_code == 403
    assert client.get("/api/admin/overview", headers=admin_aal2).status_code == 200
    assert client.get("/api/monitoring/metrics", headers=admin_aal2).status_code == 200
