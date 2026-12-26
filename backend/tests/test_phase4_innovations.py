"""Phase 4 comprehensive tests: all 9 Beyond Binary Original Innovations, RBAC, tamper detection, freshness & ownership."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from backend.algorithms.proof_freshness import compute_freshness_score, prioritize_freshness_queue
from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p4") / "test_phase4.sqlite"
    application = create_app(f"sqlite:///{path}")
    engine = application.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    yield application
    engine.dispose()


def test_proof_graph_2_0_dfs_bfs_conflicts_and_filtering(app):
    client = app.test_client()
    # Add an expired cert conflict + claim on L002
    client.post(
        "/api/claims/verify/certificate",
        json={
            "learner_id": "L002",
            "title": "Expired Cloud Cert",
            "issuer": "CloudOrg",
            "issue_date": "2020-01-01",
            "expiry_date": "2022-01-01",
            "skill_ids": ["S01"],
        },
    )
    res = client.get("/api/innovations/proof-graph/L002?role_id=J01&node_type=skill")
    assert res.status_code == 200
    pg = res.json["data"]
    assert any(n["node_type"] == "learner" for n in pg["nodes"])
    assert pg["provenance_paths"]
    assert pg["neighborhoods"]
    assert len(pg["duplicate_or_conflicting_claims"]) >= 1
    assert pg["filtered_node_ids"]


def test_evidence_receipt_2_0_compare_feedback_and_tamper_detection(app):
    client = app.test_client()
    # Mint 2 Evidence Receipts via Project Defence + 2-turn Interview
    df = client.post(
        "/api/claims/project-defence/start",
        json={"learner_id": "L002", "project_title": "SQL API", "project_summary": "Parameterized SQLite API", "claimed_skills": ["S01", "S05"]},
    ).json["data"]
    answers = {q["question_id"]: "Implemented parameterized queries and pytest boundary assertions for input validation." for q in df["questions"]}
    client.post(f"/api/claims/project-defence/{df['defence_id']}/submit", json={"learner_id": "L002", "answers": answers})

    iv = client.post("/api/interviews/start", json={"learner_id": "L002", "language": "en", "duration_turns": 2}).json["data"]
    client.post(f"/api/interviews/{iv['session_id']}/respond", json={"learner_id": "L002", "response_text": "Handled edge cases with empty list guard and unit test."})
    client.post(f"/api/interviews/{iv['session_id']}/respond", json={"learner_id": "L002", "response_text": "Checked error handling and latency boundaries cleanly."})

    rcps = client.get("/api/innovations/evidence-receipts/L002").json["data"]
    assert len(rcps) >= 2
    r0 = rcps[0]
    assert r0["integrity_valid"] is True
    assert r0["verification_signals"]["sha256_integrity_valid"] is True

    # Attach dispute note (must preserve original canonical receipt hash!)
    fb = client.post(
        f"/api/innovations/evidence-receipts/{r0['receipt_id']}/feedback",
        json={"actor_id": "L002", "review_state": "disputed", "comment": "Please review boundary check edge case."},
    )
    assert fb.status_code == 201
    ver = client.get(f"/api/innovations/evidence-receipts/verify/{r0['receipt_id']}").json["data"]
    assert ver["integrity_valid"] is True
    assert ver["human_review_status"] == "disputed"

    cmp_res = client.get(f"/api/innovations/evidence-receipts/L002/compare?ids={rcps[0]['receipt_id']},{rcps[1]['receipt_id']}")
    assert cmp_res.status_code == 200
    assert cmp_res.json["data"]["comparison"]["both_integrity_valid"] is True


def test_proof_freshness_boundaries_and_score_preservation():
    now = datetime(2026, 12, 26, tzinfo=timezone.utc)
    fresh = compute_freshness_score(now - timedelta(days=20), now=now, half_life_days=180.0)
    aging = compute_freshness_score(now - timedelta(days=120), now=now, half_life_days=180.0)
    stale = compute_freshness_score(now - timedelta(days=300), now=now, half_life_days=180.0)
    expired = compute_freshness_score(now - timedelta(days=10), now=now, expires_at=now - timedelta(days=1))
    revoked = compute_freshness_score(now - timedelta(days=10), now=now, revoked=True)

    assert fresh["status"] == "fresh" and fresh["historical_score_preserved"] is True
    assert aging["status"] == "aging" and aging["needs_reassessment"] is True
    assert stale["status"] == "stale"
    assert expired["status"] == "expired_credential"
    assert revoked["status"] == "revoked_credential"

    q = prioritize_freshness_queue(
        {"S01": {"estimated_level": 3, "updated_at": now - timedelta(days=10)}},
        unverified_claim_ids={"S05"},
        now=now,
    )
    assert q["unverified_claims_count"] == 1
    assert any(x["status"] == "unverified_claim" for x in q["priority_queue"])


def test_career_readiness_simulator_strategies_and_non_mutation(app):
    client = app.test_client()
    engine = app.extensions["database"]
    with engine.connect() as conn:
        before = [dict(r) for r in conn.execute(db.learner_skills.select().where(db.learner_skills.c.learner_id == "L002")).mappings()]

    sim = client.post(
        "/api/innovations/readiness-simulator",
        json={"learner_id": "L002", "target_role_id": "J01", "hypothetical_skill_levels": {"S01": 4, "S05": 4}, "weekly_hours": 10, "strategy": "essential_first"},
    )
    assert sim.status_code == 200
    d = sim.json["data"]
    assert d["simulation_only"] is True
    assert d["data_separation"]["actual_persisted_database_unchanged"] is True
    assert len(d["strategy_comparison"]) == 3
    assert "does NOT predict" in d["outcome_claim_notice"]

    with engine.connect() as conn:
        after = [dict(r) for r in conn.execute(db.learner_skills.select().where(db.learner_skills.c.learner_id == "L002")).mappings()]
    assert [(x["skill_id"], x["estimated_level"]) for x in before] == [(x["skill_id"], x["estimated_level"]) for x in after]


def test_role_challenge_studio_2_0_ai_approval_rbacs_and_key_protection(app):
    client = app.test_client()
    # AI-drafted challenge cannot publish directly without admin/reviewer approval
    ai_draft = client.post(
        "/api/innovations/role-challenge-studio",
        json={
            "recruiter_id": "REC01",
            "role_id": "J01",
            "skill_id": "S01",
            "title": "AI-Drafted API Timeout Triage",
            "prompt_en": "Diagnose connection pool exhaustion in Flask API.",
            "question_format": "debugging",
            "ai_generated": True,
            "status": "active",
            "rubric": {"secret_answer_key": "pool_size=20"},
        },
    )
    assert ai_draft.status_code == 201
    ch_id = ai_draft.json["data"]["challenge_id"]
    assert ai_draft.json["data"]["status"] == "pending_review"

    # Recruiter trying to publish unapproved AI draft directly is blocked (403)
    unauth_pub = client.patch(f"/api/innovations/role-challenge-studio/{ch_id}", json={"status": "active"})
    assert unauth_pub.status_code == 403

    # Reviewer approves & publishes with Admin token
    rev = client.post(
        f"/api/innovations/role-challenge-studio/{ch_id}/review",
        headers={"X-Issuer-Admin-Token": "dev-issuer-admin-token"},
        json={"decision": "approve_publish"},
    )
    assert rev.status_code == 200 and rev.json["data"]["status"] == "active"

    # Learner public GET /role-challenge-studio must NOT expose private rubric/answer keys!
    pub_list = client.get("/api/innovations/role-challenge-studio?status=active").json["data"]
    found = next(c for c in pub_list if c["challenge_id"] == ch_id)
    assert "rubric" not in found


def test_portable_bundle_2_0_selective_html_and_tamper_detection(app):
    client = app.test_client()
    # Selective JSON + printable HTML dossier export
    bundle_res = client.post(
        "/api/innovations/portable-bundle/L050",
        json={"selected_credential_ids": [], "selected_receipt_ids": []},
    )
    assert bundle_res.status_code == 200
    bundle = bundle_res.json["data"]
    assert bundle["bundle_version"] == "bb-portable-bundle-v2.0"
    assert "CANNOT confirm live revocation status" in bundle["issuer_info"]["offline_limitation"]
    assert "private_interview_transcripts" in bundle["privacy_exclusions"]

    ver_ok = client.post("/api/innovations/portable-bundle/verify", json=bundle)
    assert ver_ok.status_code == 200 and ver_ok.json["data"]["manifest_integrity_valid"] is True

    # 1-byte tamper in exported bundle fails manifest integrity verification
    tampered = {**bundle, "learner_id": "L001"}
    ver_bad = client.post("/api/innovations/portable-bundle/verify", json=tampered)
    assert ver_bad.status_code == 200 and ver_bad.json["data"]["valid"] is False

    html_res = client.get("/api/innovations/portable-bundle/L050?format=html")
    assert html_res.status_code == 200 and "Beyond Binary Portable Proof Bundle" in html_res.get_data(as_text=True)


def test_binary_evidence_copilot_modes_and_calibration_2_0(app):
    client = app.test_client()
    cs = client.post("/api/chat/sessions", json={"learner_id": "L050", "language": "en", "include_personal_context": True})
    sid = cs.json["data"]["session_id"]

    rec = client.post(
        f"/api/chat/sessions/{sid}/message",
        json={"learner_id": "L050", "copilot_mode": "recruiter", "compare_learner_id": "L030", "message": "Summarize candidate evidence and suggest interview follow-ups"},
    )
    assert rec.status_code == 200
    assert "Advisory only" in rec.json["data"]["answer"]
    assert len(rec.json["data"]["citations"]) >= 1

    # Reviewer Calibration 2.0 rubric version + review queue + anonymization
    cal = client.get("/api/innovations/reviewer-calibration?anonymize=true").json["data"]
    assert cal["active_rubric_version"] == "bb-cal-rubric-v2.0"
    assert "review_assignment_queue" in cal
