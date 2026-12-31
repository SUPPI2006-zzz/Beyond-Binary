"""Phase 6.5D final internal verification: E2E Learner/Recruitment/Placement workflows, migrations, games/labs, and idempotency."""
from __future__ import annotations

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.models.migrations import apply_migrations
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.scripts.seed_v2 import seed_v2_demo


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "phase6_5d.sqlite3"
    app = create_app(f"sqlite:///{db_file}")
    app.config["TESTING"] = True
    engine = app.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    seed_v2_demo(engine)
    with app.test_client() as c:
        yield c, engine
    engine.dispose()


def test_versioned_migrations_idempotent(client):
    _, engine = client
    first = apply_migrations(engine)
    assert "0001_initial_schema_baseline" in first
    assert "0002_verify_mentor_and_rag_columns" in first
    second = apply_migrations(engine)
    assert second == []


def test_14_games_8_labs_and_module_idempotency(client):
    c, _ = client
    games = c.get("/api/journey/games").get_json()["data"]
    assert len(games) == 14
    labs = c.get("/api/journey/experiments").get_json()["data"]
    assert len(labs) == 8

    mods = c.get("/api/journey/modules").get_json()["data"]
    mod_id = mods[0]["module_id"]
    headers = {"X-Idempotency-Key": "idem-mod-65d-1"}
    body = {"learner_id": "L050", "action": "complete", "submission_text": "Normalized tables to 3NF with foreign keys."}
    r1 = c.post(f"/api/journey/modules/{mod_id}/complete", json=body, headers=headers)
    assert r1.status_code == 200
    assert r1.get_json()["data"].get("idempotent_replay") is not True
    r2 = c.post(f"/api/journey/modules/{mod_id}/complete", json=body, headers=headers)
    assert r2.status_code == 200
    assert r2.get_json()["data"]["idempotent_replay"] is True


def test_impossible_workload_triggers_realistic_tradeoff_warning(client):
    c, _ = client
    today = date.today()
    c.put(
        "/api/mentor/profile/L050",
        json={"daily_study_hours": 1.0, "prep_start_date": today.isoformat(), "prep_deadline": (today + timedelta(days=2)).isoformat()},
    )
    c.post(
        "/api/mentor/courses/L050",
        json={"course_name": "Heavy Systems Course", "provider": "Custom", "subject": "Systems", "total_lectures": 50, "completed_lectures": 0, "estimated_hours_remaining": 40.0},
    )
    plan = c.post("/api/mentor/planner/generate", json={"learner_id": "L050"}).get_json()["data"]
    assert plan["feasibility_status"] == "overloaded"
    assert len(plan["tradeoff_notes"]) >= 1


def test_complete_learner_recruitment_and_placement_workflows(client):
    c, _ = client

    # 1. Learner workflow: Resume -> Skill Gap -> Proof Graph -> Receipts -> Passport
    res = c.post("/api/resumes/analyze-text", json={"learner_id": "L050", "text": "Python, SQL, REST APIs, Docker"})
    assert res.status_code == 201
    gap = c.post("/api/skill-gap/analyze", json={"learner_id": "L050", "role_id": "J01"})
    assert gap.status_code == 200
    pg = c.get("/api/innovations/proof-graph/L050?role_id=J01")
    assert pg.status_code == 200
    rcp = c.get("/api/innovations/evidence-receipts/L050")
    assert rcp.status_code == 200
    creds = c.get("/api/learners/L050/credentials")
    assert creds.status_code == 200

    # 2. Recruitment workflow: Dashboard (blind) -> Compare -> Scorecard
    dash = c.get("/api/recruiters/REC01/dashboard?blind_review=true").get_json()["data"]
    assert dash["blind_review"] is True
    assert all(a["candidate_id"].startswith("BLIND-") for a in dash["applications"])
    if dash["applications"]:
        app_id = dash["applications"][0]["application_id"]
        sc = c.post(
            f"/api/applications/{app_id}/scorecards",
            json={"reviewer_id": "REC01", "overall_recommendation": "hire", "evidence_reasons": ["Verified SQL + Python proof"]},
        )
        assert sc.status_code == 201

    # 3. Placement workflow: Consent -> Dashboard -> Withdraw Consent
    c.put("/api/placement/consent/L050", json={"consent_granted": True, "share_readiness": True, "institution_name": "Hubballi Institute of Technology (Demo)"})
    po = c.get("/api/placement/dashboard")
    assert po.status_code == 200
    c.put("/api/placement/consent/L050", json={"consent_granted": False, "institution_name": "Hubballi Institute of Technology (Demo)"})
    po_after = c.get("/api/placement/dashboard").get_json()["data"]
    assert all(s["learner_id"] != "L050" for s in (po_after.get("students") or po_after.get("consented_learners") or []))
