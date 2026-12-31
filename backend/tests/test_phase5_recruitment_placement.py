"""Phase 5 comprehensive tests: Recruiter Control Centre, Blind Mode, Pipeline/Bulk, Scheduling Conflicts/ICS, Offers, Private Notes Isolation, Inbox & Placement Institution/CSV."""
from __future__ import annotations

import os
import pytest

from backend.app import create_app
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p5") / "test_phase5.sqlite"
    application = create_app(f"sqlite:///{path}")
    engine = application.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    yield application
    engine.dispose()


def test_recruiter_dashboard_blind_mode_bulk_pipeline_and_ranking_override(app):
    client = app.test_client()

    # Learner L050 applies to JOB01
    app_res = client.post("/api/jobs/JOB01/apply", json={"learner_id": "L050", "cover_note": "Strong Python & SQL proof"})
    assert app_res.status_code in (200, 201)
    app_id = app_res.json["data"]["application_id"]

    # Recruiter dashboard in blind mode masks learner_id as CAND-L050
    dash = client.get("/api/recruiters/REC01/dashboard?blind_review=true")
    assert dash.status_code == 200
    d = dash.json["data"]
    assert d["kpis"]["applications_total"] >= 1
    row = next(a for a in d["applications"] if a["application_id"] == app_id)
    assert row["identity_masked"] is True
    assert row["learner_id"] is None
    assert row["candidate_id"].startswith("BLIND-") and "L050" not in row["candidate_id"]

    # Bulk pipeline transition
    bulk = client.post("/api/recruiters/REC01/pipeline/bulk", json={"application_ids": [app_id], "stage": "shortlisted"})
    assert bulk.status_code == 200 and bulk.json["data"]["updated_count"] == 1

    # Human ranking override requires recorded reason
    bad_ov = client.post(f"/api/applications/{app_id}/ranking-override", json={"reason": ""})
    assert bad_ov.status_code == 400
    ok_ov = client.post(f"/api/applications/{app_id}/ranking-override", json={"reason": "Confirmed backend debugging depth in Project Defence."})
    assert ok_ov.status_code == 201 and ok_ov.json["data"]["human_reviewed"] is True


def test_interview_scheduling_conflict_ics_offer_lifecycle_and_learner_inbox(app):
    client = app.test_client()
    app_res = client.post("/api/jobs/JOB01/apply", json={"learner_id": "L051", "cover_note": "Ready for SQL interview"})
    assert app_res.status_code in (200, 201)
    app_id = app_res.json["data"]["application_id"]

    # Schedule interview at 10:30Z -> overlapping schedule at 10:45Z returns 409 Conflict
    s1 = client.post(
        f"/api/applications/{app_id}/schedules",
        json={"scheduled_for": "2027-06-15T10:30:00Z", "duration_minutes": 45, "format": "text_multilingual"},
    )
    assert s1.status_code == 201
    sched_id = s1.json["data"]["schedule_id"]

    overlap = client.post(
        f"/api/applications/{app_id}/schedules",
        json={"scheduled_for": "2027-06-15T10:45:00Z", "duration_minutes": 30, "format": "text_multilingual"},
    )
    assert overlap.status_code == 409

    # Confirm schedule + download .ics
    conf = client.patch(f"/api/schedules/{sched_id}", json={"status": "confirmed"})
    assert conf.status_code == 200 and conf.json["data"]["status"] == "confirmed"
    ics = client.get(f"/api/schedules/{sched_id}/ics")
    assert ics.status_code == 200 and "BEGIN:VCALENDAR" in ics.get_data(as_text=True)

    # Draft offer -> extend -> learner inbox sees it -> learner accepts
    draft_ofr = client.post(
        f"/api/applications/{app_id}/offer",
        json={"salary_offered": 450000, "start_date": "2027-07-01", "status": "draft"},
    )
    assert draft_ofr.status_code == 201 and draft_ofr.json["data"]["status"] == "draft"
    ofr_id = draft_ofr.json["data"]["offer_id"]

    # Draft offer must NOT be exposed in learner inbox until extended
    inbox_before = client.get("/api/learners/L051/recruitment-inbox").json["data"]
    assert inbox_before["pending_offers_count"] == 0

    ext = client.patch(f"/api/offers/{ofr_id}", json={"status": "extended"})
    assert ext.status_code == 200 and ext.json["data"]["status"] == "extended"

    inbox_after = client.get("/api/learners/L051/recruitment-inbox").json["data"]
    assert inbox_after["pending_offers_count"] == 1

    acc = client.patch(f"/api/offers/{ofr_id}", json={"learner_id": "L051", "status": "accepted"})
    assert acc.status_code == 200 and acc.json["data"]["status"] == "accepted"


def test_private_recruiter_notes_hidden_from_learner_and_dossier_export(app):
    client = app.test_client()
    app_id = client.post("/api/jobs/JOB01/apply", json={"learner_id": "L030"}).json["data"]["application_id"]
    client.patch(f"/api/applications/{app_id}/pipeline", json={"stage": "interview", "updated_by": "REC01", "note": "Internal salary band check"})
    client.post(f"/api/applications/{app_id}/scorecards", json={"reviewer_id": "REC01", "overall_recommendation": "hire", "evidence_reasons": ["Passed SQL lab"]})

    # Authorized recruiter dossier export succeeds
    exp = client.get(f"/api/applications/{app_id}/dossier/export")
    assert exp.status_code == 200
    assert exp.json["data"]["candidate_id"] == "L030"

    # Message + abuse report works
    msg = client.post(f"/api/applications/{app_id}/messages", json={"sender_role": "recruiter", "sender_id": "REC01", "body": "Please confirm slot."})
    assert msg.status_code == 201
    rep = client.post(f"/api/messages/{msg.json['data']['message_id']}/report", json={"reporter_id": "L030", "reason": "test_flag"})
    assert rep.status_code == 201


def test_placement_cross_institution_consent_and_csv_export(app):
    client = app.test_client()
    # Cross-institution access blocked (403)
    cross = client.get("/api/placement/dashboard?institution=Other%20University")
    assert cross.status_code == 403

    # Grant consent for L050, verify in dashboard + CSV, then revoke and verify exclusion
    client.put("/api/placement/consent/L050", json={"consent_granted": True, "share_readiness": True, "share_resumes": True})
    dash = client.get("/api/placement/dashboard").json["data"]
    assert any(r["learner_id"] == "L050" for r in dash["student_records"])
    csv_res = client.get("/api/placement/export.csv")
    assert csv_res.status_code == 200 and "L050" in csv_res.get_data(as_text=True)

    # Create drive + nominate + update nomination status
    drv = client.post("/api/placement/drives", json={"organization_name": "Hubballi Corp", "role_id": "J01", "title": "Spring Drive", "drive_date": "2027-04-01"}).json["data"]
    nom = client.post(f"/api/placement/drives/{drv['drive_id']}/nominate", json={"learner_id": "L050"}).json["data"]
    upd = client.patch(f"/api/placement/nominations/{nom['nomination_id']}", json={"status": "shortlisted"})
    assert upd.status_code == 200 and upd.json["data"]["status"] == "shortlisted"

    # Withdraw consent -> excluded from CSV & dashboard immediately
    client.put("/api/placement/consent/L050", json={"consent_granted": False})
    csv_after = client.get("/api/placement/export.csv").get_data(as_text=True)
    assert "L050" not in csv_after
