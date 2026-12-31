"""Comprehensive test suite for Beyond Binary 2.0 modules, 9 original innovations, DSA invariants & privacy guardrails."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io

import pytest

from backend.algorithms.proof_freshness import compute_freshness_score, prioritize_freshness_queue
from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_v2") / "test_v2.sqlite"
    application = create_app(f"sqlite:///{path}")
    engine = application.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    yield application
    engine.dispose()


def test_module1_ocr_claims_github_portfolio_certificate_and_project_defence(app):
    client = app.test_client()

    # OCR capability reporting (truthful runtime check)
    caps = client.get("/api/resumes/ocr-capabilities")
    assert caps.status_code == 200
    assert "live_ocr_ready" in caps.json["data"]

    # Image OCR with user-confirmed fallback transcript
    ocr = client.post(
        "/api/resumes/ocr",
        data={
            "learner_id": "L001",
            "ocr_text_fallback": "Skills: Python, SQL, Git. Built REST API with pytest.",
            "file": (io.BytesIO(b"fake-png-bytes"), "resume.png"),
        },
        content_type="multipart/form-data",
    )
    assert ocr.status_code == 200
    assert ocr.json["data"]["ocr_metadata"]["ocr_used"] is True
    assert any(s["skill_id"] == "S01" for s in ocr.json["data"]["extracted_skills"])

    # GitHub offline manifest verification
    gh = client.post(
        "/api/claims/verify/github",
        json={
            "learner_id": "L001",
            "github_url": "https://github.com/demo-learner/flask-sql-tracker",
            "claimed_skills": ["S01", "S05"],
            "repo_manifest": {
                "languages": ["Python", "SQL"],
                "has_tests": True,
                "has_readme": True,
                "commit_count": 14,
                "summary": "Flask API with PostgreSQL queries and pytest suite",
            },
            "fetch_live": False,
        },
    )
    assert gh.status_code == 201
    assert gh.json["data"]["verification_mode"] == "offline_manifest_check"
    assert gh.json["data"]["verification_status"] == "verified"

    # Portfolio check
    pf = client.post(
        "/api/claims/verify/portfolio",
        json={
            "learner_id": "L001",
            "portfolio_url": "https://demo-learner.example.dev",
            "project_summaries": ["Built responsive HTML/CSS frontend and SQL analytics dashboard"],
            "claimed_skills": ["S03", "S05"],
        },
    )
    assert pf.status_code == 201
    assert pf.json["data"]["verification_status"] in {"verified", "partial"}

    # External Certificate metadata verification
    cert = client.post(
        "/api/claims/verify/certificate",
        json={
            "learner_id": "L001",
            "title": "SQL Foundations",
            "issuer": "OpenLearn Demo",
            "skill_ids": ["S05"],
            "certificate_url": "https://openlearn.example.org/certs/123",
        },
    )
    assert cert.status_code == 201
    assert cert.json["data"]["verification_status"] == "partial"

    # Claim classification
    cls = client.get("/api/claims/classified/L001")
    assert cls.status_code == 200
    assert len(cls.json["data"]["artifacts"]) >= 3

    # Project Defence workflow -> mints Evidence Receipt
    pd_start = client.post(
        "/api/claims/project-defence/start",
        json={
            "learner_id": "L001",
            "project_title": "Attendance API",
            "project_summary": "Flask REST API with SQLite and pytest",
            "claimed_skills": ["S01", "S05"],
        },
    )
    assert pd_start.status_code == 201
    def_id = pd_start.json["data"]["defence_id"]
    pd_sub = client.post(
        f"/api/claims/project-defence/{def_id}/submit",
        json={
            "learner_id": "L001",
            "answers": {
                "PDQ1": "The Flask endpoint validates JSON input and queries SQLite via parameterized statements.",
                "PDQ2": "I caught a duplicate attendance bug and added a pytest validation edge case test to fix it.",
                "PDQ3": "At 10x traffic the SQLite write lock is a bottleneck, so I would add an index and connection pooling tradeoff.",
            },
        },
    )
    assert pd_sub.status_code == 200
    assert pd_sub.json["data"]["receipt"]["receipt_id"].startswith("RCP-")
    assert pd_sub.json["data"]["evaluation"]["passed"] is True


def test_module2_4_9_accessibility_assessment_receipts_integrity_and_appeals(app):
    client = app.test_client()

    # Configure Accessibility-First Assessment profile (1.5x time, dyslexia font, screen reader mode)
    acc = client.put(
        "/api/innovations/accessibility/L003",
        json={
            "time_multiplier": 1.5,
            "dyslexia_font": True,
            "screen_reader_mode": True,
            "text_first_no_audio": True,
            "reduced_cognitive_load": True,
            "preferred_language": "en",
        },
    )
    assert acc.status_code == 200
    assert acc.json["data"]["time_multiplier"] == 1.5

    # Role Challenge Studio: bias check blocks discriminatory prompt, allows fair prompt
    bad_rc = client.post(
        "/api/innovations/role-challenge-studio",
        json={"recruiter_id": "REC01", "skill_id": "S01", "title": "IIT only test", "prompt_en": "Only IIT grads"},
    )
    assert bad_rc.status_code == 400
    good_rc = client.post(
        "/api/innovations/role-challenge-studio",
        json={
            "recruiter_id": "REC01",
            "role_id": "J01",
            "skill_id": "S01",
            "title": "API Pagination Edge Cases",
            "prompt_en": "Explain how to validate page and limit parameters in a Python API endpoint.",
        },
    )
    assert good_rc.status_code == 201

    # Start role simulation assessment with accessibility applied
    start = client.post(
        "/api/assessments/start",
        json={"learner_id": "L003", "role_id": "J01", "mode": "role_simulation", "language": "en"},
    )
    assert start.status_code == 201
    sid = start.json["data"]["session_id"]
    ch = start.json["data"]["next_challenge"]
    assert ch["accessibility_applied"]["time_multiplier"] == 1.5
    assert isinstance(ch["accessibility_applied"]["screen_reader_steps"], list)

    # Submit coding answer -> static AST + Evidence Receipt + confidence interval
    sub = client.post(
        f"/api/assessments/{sid}/submit",
        json={
            "learner_id": "L003",
            "item_id": ch["item_id"],
            "response": "```python\ndef total_even(nums):\n    return sum(n for n in nums if n % 2 == 0)\n```\nReturns 12 for [1,2,3,4,6] and 0 for empty list because sum over empty iterable is 0.",
        },
    )
    assert sub.status_code == 200
    assert sub.json["data"]["receipt_id"].startswith("RCP-")
    assert "low" in sub.json["data"]["confidence_interval"]
    assert sub.json["data"]["ast_static_analysis"]["syntax_valid"] is True

    # Verify receipt integrity via API
    rcp_id = sub.json["data"]["receipt_id"]
    ver_rcp = client.get(f"/api/innovations/evidence-receipts/verify/{rcp_id}")
    assert ver_rcp.status_code == 200
    assert ver_rcp.json["data"]["integrity_valid"] is True

    # Privacy-aware integrity telemetry requires explicit consent
    no_consent = client.post(
        "/api/integrity/events",
        json={"learner_id": "L003", "session_id": sid, "event_type": "tab_switch", "consent_granted": False},
    )
    assert no_consent.status_code == 200 and no_consent.json["data"]["recorded"] is False

    # Optional identity check consent & revocation
    idv = client.post(
        "/api/integrity/identity-check",
        json={"learner_id": "L003", "consent_granted": True, "verification_method": "opt_in_attestation"},
    )
    assert idv.status_code == 200 and idv.json["data"]["status"] == "verified"

    # Integrity flag & appeal workflow
    with app.extensions["database"].begin() as conn:
        conn.execute(
            db.integrity_flags.insert().values(
                id="IF-TESTAPPEAL1",
                session_id=sid,
                attempt_id=sub.json["data"]["attempt_id"],
                flag_type="high_similarity_to_reference_sample",
                severity="review",
                details={"note": "test flag"},
                review_status="pending_review",
            )
        )
    apl = client.post(
        "/api/integrity/appeals",
        json={"learner_id": "L003", "flag_id": "IF-TESTAPPEAL1", "reason": "I wrote this Python code independently during the session."},
    )
    assert apl.status_code == 201
    apl_id = apl.json["data"]["appeal_id"]
    # Unauthenticated appeal resolution must fail with 403
    assert client.patch(
        f"/api/integrity/appeals/{apl_id}",
        json={"status": "upheld_cleared", "reviewer_id": "REV-01"},
    ).status_code == 403

    res_apl = client.patch(
        f"/api/integrity/appeals/{apl_id}",
        headers={"X-Issuer-Admin-Token": "dev-issuer-admin-token"},
        json={"status": "upheld_cleared", "reviewer_id": "REV-01", "resolution_note": "Verified authentic reasoning."},
    )
    assert res_apl.status_code == 200
    assert res_apl.json["data"]["flag_review_status"] == "cleared"


def test_module3_multilingual_ai_interview_and_report(app):
    client = app.test_client()
    start = client.post(
        "/api/interviews/start",
        json={"learner_id": "L001", "role_id": "J01", "language": "en", "mode": "avatar_assisted"},
    )
    assert start.status_code == 201
    assert start.json["data"]["text_first_guaranteed"] is True
    sid = start.json["data"]["session_id"]

    for i in range(3):
        resp = client.post(
            f"/api/interviews/{sid}/respond",
            json={
                "learner_id": "L001",
                "response_text": f"In turn {i+1}, I validate input types, handle edge case errors, and verify output with unit tests.",
            },
        )
        assert resp.status_code == 200
        if i == 2:
            assert resp.json["data"]["complete"] is True
            assert resp.json["data"]["report"]["receipt_id"].startswith("RCP-")


def test_module5_9_journey_and_engagement_strictly_isolated_from_evidence(app):
    client = app.test_client()

    # Next-action engine & virtual lab completion
    nxt = client.get("/api/journey/L004/next-action")
    assert nxt.status_code == 200
    assert len(nxt.json["data"]["recommended_actions"]) >= 1

    prog = client.get("/api/journey/L004/progress")
    assert prog.status_code == 200
    mod_id = prog.json["data"]["modules"][0]["module_id"]
    comp = client.post(
        f"/api/journey/modules/{mod_id}/complete",
        json={"learner_id": "L004", "submission_text": "Use cache=None and if items is None inside the function."},
    )
    assert comp.status_code == 200 and comp.json["data"]["status"] == "completed"

    # Engagement XP & streaks MUST NOT grant any skill eligibility or demonstrated skill level
    chk = client.post("/api/engagement/checkin", json={"learner_id": "L004", "xp_gain": 50, "opt_in_leaderboard": True})
    assert chk.status_code == 200 and chk.json["data"]["xp"] >= 50

    elig = client.get("/api/credentials/eligibility/L004")
    assert elig.status_code == 200
    assert all(s["status"] != "eligible" for s in elig.json["data"]["skills"])

    post = client.post(
        "/api/engagement/community",
        json={"learner_id": "L004", "post_type": "study_note", "title": "Practiced Python mutable defaults", "body": "Completed lab!"},
    )
    assert post.status_code == 201
    lb = client.get("/api/engagement/leaderboard")
    assert lb.status_code == 200 and any(r["learner_id"] == "L004" for r in lb.json["data"])


def test_innovations_proof_graph_freshness_simulator_calibration_and_portable_bundle(app):
    client = app.test_client()

    # Proof Graph
    pg = client.get("/api/innovations/proof-graph/L001?role_id=J01")
    assert pg.status_code == 200
    assert len(pg.json["data"]["topological_unlock_order"]) >= 1

    # Proof Freshness DSA Min-Heap ordering
    now = datetime.now(timezone.utc)
    q = prioritize_freshness_queue(
        {
            "S01": {"estimated_level": 3, "created_at": now - timedelta(days=5)},
            "S05": {"estimated_level": 2, "created_at": now - timedelta(days=300)},
        },
        required_skill_ids={"S05"},
        now=now,
    )
    assert q["priority_queue"][0]["skill_id"] == "S05"
    assert q["priority_queue"][0]["status"] == "stale"
    assert compute_freshness_score(now)["freshness_score"] == 1.0

    # Targeted re-assessment from freshness queue
    reass = client.post("/api/assessments/reassess-stale", json={"learner_id": "L003", "language": "en"})
    assert reass.status_code == 201
    assert reass.json["data"]["max_challenges"] == 3

    # Career Readiness Simulator (non-mutating What-If)
    sim = client.post(
        "/api/innovations/readiness-simulator",
        json={"learner_id": "L004", "hypothetical_skill_levels": {"S01": 3, "S05": 3}, "target_role_id": "J01", "weekly_hours": 10},
    )
    assert sim.status_code == 200
    assert sim.json["data"]["simulation_only"] is True
    assert any(r["delta_pct"] > 0 for r in sim.json["data"]["role_comparisons"])

    # Reviewer Calibration System (requires admin/reviewer authorization)
    assert client.post(
        "/api/innovations/reviewer-calibration",
        json={"reviewer_id": "REV-01", "probe_id": "1", "reviewer_score": 3},
    ).status_code == 403

    cal = client.post(
        "/api/innovations/reviewer-calibration",
        headers={"X-Issuer-Admin-Token": "dev-issuer-admin-token"},
        json={"reviewer_id": "REV-01", "probe_id": "1", "reviewer_score": 3, "notes": "Consistent rubric alignment"},
    )
    assert cal.status_code == 201
    assert cal.json["data"]["reviewer_summary"]["reviewers"][0]["calibration_status"] == "calibrated"

    # Portable Proof Bundle export + offline verification + tamper check
    bundle_res = client.get("/api/innovations/portable-bundle/L003")
    assert bundle_res.status_code == 200
    bundle = bundle_res.json["data"]
    ver = client.post("/api/innovations/portable-bundle/verify", json=bundle)
    assert ver.status_code == 200 and ver.json["data"]["valid"] is True

    tampered = {**bundle, "learner_id": "L999"}
    ver_bad = client.post("/api/innovations/portable-bundle/verify", json=tampered)
    assert ver_bad.status_code == 200 and ver_bad.json["data"]["valid"] is False


def test_module7_8_11_recruitment_pro_placement_consent_privacy_and_copilot(app):
    client = app.test_client()

    # Candidate Comparison (blind-safe)
    cmp_res = client.post("/api/recruiters/compare", json={"learner_ids": ["L001", "L003"], "blind_review": True})
    assert cmp_res.status_code == 200
    assert all(c["candidate_id"].startswith("BLIND-") for c in cmp_res.json["data"]["candidates"])

    # Talent Pools & Saved Searches
    pool = client.post("/api/recruiters/REC01/pools", json={"name": "Hubballi Python Cohort", "description": "Verified S01"})
    assert pool.status_code == 201
    pool_id = pool.json["data"]["pool_id"]
    assert client.post(f"/api/recruiters/pools/{pool_id}/members", json={"learner_id": "L003", "recruiter_id": "REC01"}).status_code == 201
    assert client.post("/api/recruiters/REC01/saved-searches", json={"name": "Python + SQL", "raw_query": "Python and SQL"}).status_code == 201

    # Full Application -> Pipeline -> Scorecard -> Schedule -> Message -> Offer -> Rejection Feedback
    app_res = client.post("/api/jobs/JOB01/apply", json={"learner_id": "L003", "cover_note": "Verified Python"})
    assert app_res.status_code == 201
    app_id = app_res.json["data"]["application_id"]
    assert client.patch(f"/api/applications/{app_id}/pipeline", json={"stage": "interview", "updated_by": "REC01", "note": "Strong receipt"}).status_code == 200
    assert client.post(f"/api/applications/{app_id}/scorecards", json={"reviewer_id": "REC01", "overall_recommendation": "hire", "evidence_reasons": ["Receipt verified S01"]}).status_code == 201
    assert client.post(f"/api/applications/{app_id}/schedules", json={"scheduled_for": "2027-01-10T10:00:00Z", "format": "text_multilingual"}).status_code == 201
    assert client.post(f"/api/applications/{app_id}/messages", json={"sender_role": "recruiter", "sender_id": "REC01", "body": "Looking forward to speaking."}).status_code == 201
    ofr = client.post(f"/api/applications/{app_id}/offer", json={"salary_offered": 420000, "currency": "INR", "start_date": "2027-02-01"})
    assert ofr.status_code == 201
    assert client.patch(f"/api/offers/{ofr.json['data']['offer_id']}", json={"learner_id": "L003", "status": "accepted"}).status_code == 200
    assert client.get(f"/api/applications/{app_id}/dossier").status_code == 200

    # Placement Officer Consent Guardrail
    drv = client.post(
        "/api/placement/drives",
        json={"organization_name": "Kalyani Tech Demo", "role_id": "J01", "title": "2027 Campus Drive", "drive_date": "2027-03-01"},
    )
    assert drv.status_code == 201
    drv_id = drv.json["data"]["drive_id"]

    # Non-consenting student CANNOT be nominated (403)
    assert client.post(f"/api/placement/drives/{drv_id}/nominate", json={"learner_id": "L003"}).status_code == 403
    # Grant consent -> nomination succeeds + dashboard includes student
    assert client.put("/api/placement/consent/L003", json={"consent_granted": True, "share_readiness": True}).status_code == 200
    assert client.post(f"/api/placement/drives/{drv_id}/nominate", json={"learner_id": "L003"}).status_code == 201
    dash = client.get("/api/placement/dashboard")
    assert dash.status_code == 200
    assert any(s["learner_id"] == "L003" for s in dash.json["data"]["student_records"])

    # Notifications, Privacy Export & Monitoring
    notifs = client.get("/api/notifications?recipient_id=L003")
    assert notifs.status_code == 200 and len(notifs.json["data"]) >= 1
    exp = client.get("/api/privacy/export/L003")
    assert exp.status_code == 200 and exp.json["data"]["learner_id"] == "L003"
    mon = client.get("/api/monitoring/metrics")
    assert mon.status_code == 200 and mon.json["data"]["measured_in_process"] is True

    # Binary Evidence Copilot RAG grounded explanation
    chat = client.post("/api/chat/sessions", json={"learner_id": "L003", "language": "en"})
    assert chat.status_code == 201
    csid = chat.json["data"]["session_id"]
    reply = client.post(f"/api/chat/sessions/{csid}/message", json={"learner_id": "L003", "message": "Explain my proof graph and evidence receipts."})
    assert reply.status_code == 200
    assert "Proof Graph" in reply.json["data"]["answer"]
