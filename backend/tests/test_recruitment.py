"""Phase 6 tests: Recruitment, Job Matching, Inverted-Index Search, Applications, Shortlists & Skill Demand."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.services.crypto_keys import generate_ed25519_keypair


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    key_dir = tmp_path_factory.mktemp("keys_p6")
    key_path = key_dir / "issuer.pem"
    priv, _ = generate_ed25519_keypair()
    key_path.write_bytes(priv)

    path = tmp_path_factory.mktemp("db_p6") / "test_p6.sqlite"
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("ISSUER_PRIVATE_KEY_PATH", str(key_path))
        mp.setenv("ISSUER_ADMIN_TOKEN", "p6-admin")
        application = create_app(f"sqlite:///{path}")
        seed(application.extensions["database"])
        res1 = seed_recruitment(application.extensions["database"])
        res2 = seed_recruitment(application.extensions["database"])
        assert res1 == {"organizations": 6, "recruiters": 6, "job_postings": 12}
        assert res2 == {"organizations": 0, "recruiters": 0, "job_postings": 0}
        yield application
        application.extensions["database"].dispose()


def test_job_crud_ownership_and_validation(app):
    client = app.test_client()

    # All 12 seeded fictional jobs returned
    jobs = client.get("/api/jobs")
    assert jobs.status_code == 200 and len(jobs.json["data"]) == 12
    assert jobs.json["meta"]["fictional_demo_data"] is True

    # Salary validation (max < min -> 400)
    bad = client.post(
        "/api/jobs",
        json={
            "recruiter_id": "REC01", "role_id": "J01", "title": "Bad Job",
            "description": "Test", "salary_min": 500000, "salary_max": 300000,
            "requirements": [{"skill_id": "S01", "min_level": 2, "requirement_type": "required"}],
        },
    )
    assert bad.status_code == 400

    # Valid create
    created = client.post(
        "/api/jobs",
        json={
            "recruiter_id": "REC01", "role_id": "J01", "title": "Python API Dev (Demo)",
            "description": "Build Python SQL Git services.", "work_mode": "remote",
            "location": "Hubballi", "salary_min": 300000, "salary_max": 500000,
            "requirements": [
                {"skill_id": "S01", "min_level": 2, "requirement_type": "required"},
                {"skill_id": "S04", "min_level": 2, "requirement_type": "required"},
                {"skill_id": "S05", "min_level": 2, "requirement_type": "required"},
            ],
        },
    )
    assert created.status_code == 201
    jid = created.json["data"]["id"]

    # Non-owning recruiter cannot edit or archive
    assert client.patch(f"/api/jobs/{jid}", json={"recruiter_id": "REC02", "title": "Hijack"}).status_code == 403
    assert client.delete(f"/api/jobs/{jid}?recruiter_id=REC02").status_code == 403

    # Owning recruiter can edit & archive
    upd = client.patch(f"/api/jobs/{jid}", json={"recruiter_id": "REC01", "title": "Updated Python API Dev"})
    assert upd.status_code == 200 and upd.json["data"]["title"] == "Updated Python API Dev"

    arch = client.delete(f"/api/jobs/{jid}?recruiter_id=REC01")
    assert arch.status_code == 200 and arch.json["data"]["status"] == "archived"


def test_matching_credentials_consent_blind_review_and_organizer_queries(app):
    client = app.test_client()

    # Seed confirmed objective evidence + active credential for L060 on S01
    with app.extensions["database"].begin() as conn:
        sid = f"AS-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.sessions.insert().values(
                id=sid, learner_id="L060", language="en", target_role_id="J01",
                target_skill_id="S01", mode="quick", max_challenges=5, status="completed",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1), state_json={},
            )
        )
        for idx, item_id in enumerate(("I001", "I002"), start=1):
            aid, atid, evid = f"AA-{uuid.uuid4().hex[:12]}", f"AT-{uuid.uuid4().hex[:12]}", f"EV-{uuid.uuid4().hex[:12]}"
            conn.execute(db.assignments.insert().values(
                id=aid, session_id=sid, ordinal=idx, challenge_id=item_id,
                source_kind="organizer_item", skill_id="S01", challenge_type="predict_output",
                difficulty=-1.6 + idx * 0.2, selection_reason="test", status="submitted",
            ))
            conn.execute(db.attempts.insert().values(
                id=atid, session_id=sid, item_id=item_id, assignment_id=aid,
                language="en", response="12", score=4.0,
            ))
            conn.execute(db.feedback.insert().values(
                id=f"AF-{uuid.uuid4().hex[:12]}", attempt_id=atid,
                rubric={"score": 4, "evaluation_method": "deterministic_objective", "review_status": "evaluated"},
                evaluator_version="bb-eval-v1.0",
            ))
            conn.execute(db.evidence.insert().values(
                id=evid, attempt_id=atid, skill_id="S01", level=2,
                confidence=0.85, evidence_count=idx, explanation="Confirmed.",
            ))
        conn.execute(db.learner_skills.insert().values(
            id=f"LSP-{uuid.uuid4().hex[:12]}", learner_id="L060", skill_id="S01",
            estimated_level=2, confidence=0.85, evidence_count=2, explanation="Level 2.",
        ))

    iss = client.post("/api/credentials/issue", json={"learner_id": "L060", "skill_id": "S01"})
    assert iss.status_code == 201
    cid = iss.json["data"]["credential_id"]

    # L060 matches JOB01 with active credential contributing
    cands = client.get("/api/jobs/JOB01/candidates?blind_review=true&active_credentials_only=true")
    assert cands.status_code == 200
    assert cands.json["meta"]["total_matching"] == 1
    top = cands.json["data"][0]
    assert top["candidate_id"] == "CAND-L060"
    assert top["blind_review"] is True
    assert top["compatibility"]["overall_compatibility"] > 0

    # Revoked credential must NOT count as active
    client.post(f"/api/credentials/{cid}/revoke", headers={"X-Issuer-Admin-Token": "p6-admin"}, json={"reason": "test"})
    cands_after_rev = client.get("/api/jobs/JOB01/candidates?active_credentials_only=true")
    assert cands_after_rev.json["meta"]["total_matching"] == 0

    # Sharing consent: discoverable=False hides L060 from recruiter search
    pref = client.patch("/api/learners/L060/sharing-preferences", json={"discoverable": False})
    assert pref.status_code == 200
    search = client.post("/api/recruiters/search", json={"skill_ids": ["S01"]})
    assert all(c["candidate_id"] not in {"L060", "CAND-L060"} for c in search.json["data"])

    # Restore discoverable=True for downstream tests
    client.patch("/api/learners/L060/sharing-preferences", json={"discoverable": True})

    # Learner job recommendations
    jmatch = client.get("/api/learners/L060/job-matches")
    assert jmatch.status_code == 200 and len(jmatch.json["data"]["job_matches"]) == 12

    # All 6 organizer recruiter queries Q1..Q6
    for qid in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
        qr = client.post("/api/recruiters/query", json={"query_id": qid})
        assert qr.status_code == 200
        assert qr.json["data"]["parsed"]["fairness_guardrail"]["note"]


def test_applications_shortlists_and_distinct_org_demand(app):
    client = app.test_client()

    # Apply + duplicate rejected + authorization
    a1 = client.post("/api/jobs/JOB01/apply", json={"learner_id": "L061", "cover_note": "Interested"})
    assert a1.status_code == 201
    app_id = a1.json["data"]["application_id"]
    assert client.post("/api/jobs/JOB01/apply", json={"learner_id": "L061"}).status_code == 409

    # Wrong recruiter cannot update status
    assert client.patch(f"/api/applications/{app_id}", json={"recruiter_id": "REC02", "status": "shortlisted"}).status_code == 403
    # Owning recruiter updates status
    assert client.patch(f"/api/applications/{app_id}", json={"recruiter_id": "REC01", "status": "shortlisted", "recruiter_notes": "Strong evidence"}).status_code == 200
    assert len(client.get("/api/learners/L061/applications").json["data"]) == 1

    # Shortlist create / duplicate / delete
    sl = client.post("/api/recruiters/REC01/shortlist", json={"posting_id": "JOB01", "learner_id": "L061", "notes": "Top pick"})
    assert sl.status_code == 201
    sl_id = sl.json["data"]["id"]
    assert client.post("/api/recruiters/REC01/shortlist", json={"posting_id": "JOB01", "learner_id": "L061"}).status_code == 409
    assert len(client.get("/api/recruiters/REC01/shortlist").json["data"]) == 1
    assert client.delete(f"/api/recruiters/REC01/shortlist/{sl_id}").status_code == 200

    # Skill demand: duplicate postings by the SAME org (REC01/ORG01) must NOT inflate distinct_organizations_requiring!
    before = client.get("/api/analytics/skill-demand/S01").json["data"]["distinct_organizations_requiring"]
    dup_job = client.post(
        "/api/jobs",
        json={
            "recruiter_id": "REC01", "role_id": "J01", "title": "Another Python Role (Same Org)",
            "description": "Same org duplicate test.", "salary_min": 300000, "salary_max": 450000,
            "requirements": [{"skill_id": "S01", "min_level": 2, "requirement_type": "required"}],
        },
    )
    assert dup_job.status_code == 201
    after = client.get("/api/analytics/skill-demand/S01").json["data"]["distinct_organizations_requiring"]
    assert after == before  # Distinct org count unchanged!

    # Archive the duplicate job
    client.delete(f"/api/jobs/{dup_job.json['data']['id']}?recruiter_id=REC01")

    full_demand = client.get("/api/analytics/skill-demand")
    assert full_demand.status_code == 200
    assert full_demand.json["data"]["active_organizations_count"] == 6
    assert full_demand.json["data"]["scope"] == "demonstration_platform_demand"
