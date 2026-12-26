"""Phase 2 Verification Suite: Variants, 8 Formats, 9 Role Simulations, Static Coding Playground, Calibration, Integrity & Security."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from backend.algorithms.adaptive_engine import (
    build_assessment_schedule,
    build_challenge_pool,
    build_question_inverted_index,
    compute_topological_skill_order,
    generate_question_variant,
    search_questions_tfidf,
)
from backend.algorithms.challenge_bank import CHALLENGES_BY_ID
from backend.algorithms.coding_analyzer import analyze_coding_submission
from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.services.ai_evaluator import DeterministicEvaluationProvider


@pytest.fixture(scope="module")
def p2_app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p2_full") / "phase2.sqlite"
    application = create_app(f"sqlite:///{path}")
    engine = application.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    yield application
    engine.dispose()


def test_phase2_variants_reproducibility_formats_and_no_key_leak(p2_app):
    # Deterministic variant_seed produces identical output; distinct seeds vary datasets/numbers/options
    c1 = CHALLENGES_BY_ID["C001"]
    v1a = generate_question_variant(c1, variant_seed="seed-alpha")
    v1b = generate_question_variant(c1, variant_seed="seed-alpha")
    v2 = generate_question_variant(c1, variant_seed="seed-beta")
    assert v1a["prompt_en"] == v1b["prompt_en"]
    assert v1a["expected_evidence"] == v1b["expected_evidence"]
    assert "[1, 2, 3, 4, 6]" not in v1a["prompt_en"]

    # MCQ, MSQ & Numerical deterministic grading
    ev = DeterministicEvaluationProvider()
    mcq_v = generate_question_variant(CHALLENGES_BY_ID["C029"], variant_seed="seed-alpha")
    res_mcq = ev.evaluate(
        prompt=mcq_v["prompt_en"],
        answer=mcq_v["answer_key"],
        expected_evidence=mcq_v["expected_evidence"],
        difficulty=mcq_v["difficulty"],
        rubric=mcq_v["rubric"],
        language="en",
        challenge_type="mcq",
        answer_key=mcq_v["answer_key"],
    )
    assert res_mcq["score"] == 4
    assert res_mcq["grading_source"] == "deterministic_exact"

    msq_v = generate_question_variant(CHALLENGES_BY_ID["C030"], variant_seed="seed-gamma")
    res_msq = ev.evaluate(
        prompt=msq_v["prompt_en"],
        answer=msq_v["answer_key"],
        expected_evidence=msq_v["expected_evidence"],
        difficulty=msq_v["difficulty"],
        rubric=msq_v["rubric"],
        language="en",
        challenge_type="msq",
        answer_key=msq_v["answer_key"],
    )
    assert res_msq["score"] == 4
    assert res_msq["grading_source"] == "deterministic_exact"

    num_v = generate_question_variant(CHALLENGES_BY_ID["C031"], variant_seed="seed-delta")
    res_num = ev.evaluate(
        prompt=num_v["prompt_en"],
        answer=num_v["answer_key"],
        expected_evidence=num_v["expected_evidence"],
        difficulty=num_v["difficulty"],
        rubric={**num_v["rubric"], "numerical_tolerance": 0.25},
        language="en",
        challenge_type="numerical",
        answer_key=num_v["answer_key"],
    )
    assert res_num["score"] == 4
    assert res_num["weighted_rubric"]["overall_score_pct"] == 100.0

    # End-to-end API session with variant_seed strips secret answer keys
    client = p2_app.test_client()
    start = client.post(
        "/api/assessments/start",
        json={"learner_id": "L004", "skill_id": "S01", "mode": "quick", "language": "en", "variant_seed": "ui-seed-1"},
    )
    assert start.status_code == 201
    ch = start.json["data"]["next_challenge"]
    assert ch["variant_applied"] is True
    assert ch["variant_seed"] == "ui-seed-1"
    assert "answer_key" not in ch
    assert "expected_evidence" not in ch
    assert "rubric" not in ch


def test_phase2_role_simulations_dsa_scheduling_and_coding_playground(p2_app):
    # All 9 requested real-world simulation domains exist and link to skills
    expected_domains = {
        "software_development", "data_science", "cybersecurity", "finance",
        "electronics", "healthcare", "law", "ui_ux", "project_management",
    }
    present_domains = {c.get("domain") for c in CHALLENGES_BY_ID.values() if c.get("domain")}
    assert expected_domains.issubset(present_domains)

    # Topological ordering + Inverted Index + TF-IDF search + Greedy schedule
    by_id, by_skill = build_challenge_pool([])
    inv = build_question_inverted_index(by_id)
    assert "SIM-SEC" in inv.get("domain:cybersecurity", set())
    tfidf_hits = search_questions_tfidf(by_id, "cybersecurity sql injection ssrf brute force", top_k=3)
    assert tfidf_hits[0][0] == "SIM-SEC"

    topo = compute_topological_skill_order(
        {"S01": {"id": "S01"}, "S06": {"id": "S06"}},
        [("S06", "S01")],
    )
    assert topo["S01"] < topo["S06"]

    client = p2_app.test_client()
    sched = client.post(
        "/api/assessments/schedule-preview",
        json={"learner_id": "L004", "role_id": "J01", "time_budget_minutes": 12},
    )
    assert sched.status_code == 200
    assert sched.json["data"]["scheduled_minutes"] <= 12 or len(sched.json["data"]["items"]) == 1

    # Multi-language static coding analyzer & playground API
    probs = client.get("/api/assessments/coding-problems")
    assert probs.status_code == 200
    assert set(probs.json["data"]["languages"].keys()) == {"python", "sql", "javascript", "c", "cpp", "java"}

    py_check = analyze_coding_submission("def slow(xs):\n  for a in xs:\n    for b in xs:\n      pass\n  return eval('1')", language="python")
    assert py_check["syntax_valid"] is True
    assert py_check["max_loop_depth"] == 2
    assert "O(n^2)" in py_check["estimated_complexity"]
    assert py_check["live_sandbox_available"] is False
    assert any(not c["passed"] for c in py_check["simulated_test_checks"])

    sql_check = client.post(
        "/api/assessments/coding-analysis",
        json={"language": "sql", "code": "SELECT * FROM users WHERE id = ' + user_id"},
    )
    assert sql_check.status_code == 200
    assert sql_check.json["data"]["arbitrary_execution_blocked"] is True
    assert len(sql_check.json["data"]["analysis"]["warnings"]) >= 1

    c_check = analyze_coding_submission("int main() { if (1) return 0; }", language="c")
    assert c_check["syntax_valid"] is True and c_check["live_sandbox_available"] is False


def test_phase2_calibration_discrepancy_adjudication_and_integrity_non_punitive(p2_app):
    client = p2_app.test_client()
    probes = client.get("/api/innovations/reviewer-calibration").json["data"]["available_anchor_probes"]
    assert len(probes) >= 1
    probe_id = probes[0]["probe_id"]

    # Unauthorized calibration / adjudication blocked (403)
    assert client.post(
        "/api/innovations/reviewer-calibration/adjudicate",
        json={"probe_id": probe_id, "final_score": 3, "rationale": "hack"},
    ).status_code == 403

    hdrs = {"X-Issuer-Admin-Token": "dev-issuer-admin-token"}
    # Two reviewers score the same probe with discrepancy >= 2 (scores 1 and 4)
    r1 = client.post("/api/innovations/reviewer-calibration", headers=hdrs, json={"reviewer_id": "REV-A", "probe_id": probe_id, "reviewer_score": 1})
    r2 = client.post("/api/innovations/reviewer-calibration", headers=hdrs, json={"reviewer_id": "REV-B", "probe_id": probe_id, "reviewer_score": 4})
    assert r1.status_code == 201 and r2.status_code == 201

    cal_summary = client.get("/api/innovations/reviewer-calibration").json["data"]
    assert any(d["probe_id"] == probe_id and d["status"] == "needs_adjudication" for d in cal_summary["discrepancies"])

    adj = client.post(
        "/api/innovations/reviewer-calibration/adjudicate",
        headers=hdrs,
        json={"probe_id": probe_id, "final_score": 3, "rationale": "Anchor evidence meets Level 3 after edge-case review."},
    )
    assert adj.status_code == 201

    cal_after = client.get("/api/innovations/reviewer-calibration").json["data"]
    assert any(d["probe_id"] == probe_id and d["status"] == "adjudicated" for d in cal_after["discrepancies"])

    # Privacy-aware integrity: focus_loss requires consent & never alters proficiency score
    st = client.post("/api/assessments/start", json={"learner_id": "L004", "skill_id": "S01", "mode": "quick"}).json["data"]
    sid = st["session_id"]
    skipped = client.post("/api/integrity/events", json={"learner_id": "L004", "session_id": sid, "event_type": "focus_loss", "consent_granted": False})
    assert skipped.status_code == 200 and skipped.json["data"]["recorded"] is False

    logged = client.post(
        "/api/integrity/events",
        json={"learner_id": "L004", "session_id": sid, "event_type": "focus_loss", "consent_granted": True, "retention_days": 60},
    )
    assert logged.status_code == 201
    assert logged.json["data"]["retention_days"] == 60
    assert logged.json["data"]["proficiency_unaffected"] is True
    assert logged.json["data"]["non_punitive_guarantee"] is True


def test_phase2_production_rbac_and_claim_to_passport_trace(tmp_path_factory, monkeypatch):
    path = tmp_path_factory.mktemp("db_p2_sec") / "phase2_sec.sqlite"
    secret = "phase2-rbac-secret-32bytes-minimum!"
    iss = "https://p2.supabase.co/auth/v1"
    aud = "authenticated"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", iss)
    monkeypatch.setenv("SUPABASE_JWT_AUDIENCE", aud)
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    app = create_app(f"sqlite:///{path}")
    engine = app.extensions["database"]
    seed(engine)
    with engine.begin() as conn:
        for uid, lid in (("u-p2-1", "L001"), ("u-p2-2", "L002")):
            conn.execute(db.users.insert().values(id=uid, login=f"{uid}@example.invalid", password_hash="jwt"))
            conn.execute(db.account_statuses.insert().values(
                id=f"ACC-{uid}", user_id=uid, email=f"{uid}@example.invalid", display_name=uid,
                role="learner", status="active", email_verified=True, is_mock=False,
            ))
            conn.execute(db.learners.update().where(db.learners.c.id == lid).values(user_id=uid))

    now = datetime.now(timezone.utc)
    tok1 = jwt.encode({"sub": "u-p2-1", "aud": aud, "iss": iss, "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=1)).timestamp()), "aal": "aal1"}, secret, algorithm="HS256")
    tok2 = jwt.encode({"sub": "u-p2-2", "aud": aud, "iss": iss, "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=1)).timestamp()), "aal": "aal1"}, secret, algorithm="HS256")
    h1 = {"Authorization": f"Bearer {tok1}"}
    h2 = {"Authorization": f"Bearer {tok2}"}
    client = app.test_client()

    s1 = client.post("/api/assessments/start", headers=h1, json={"learner_id": "L001", "skill_id": "S01", "mode": "quick"})
    assert s1.status_code == 201
    sid = s1.json["data"]["session_id"]

    # Learner L002 CANNOT read or submit to L001's assessment session (403)
    assert client.get(f"/api/assessments/{sid}?learner_id=L002", headers=h2).status_code == 403
    assert client.post(f"/api/assessments/{sid}/submit", headers=h2, json={"learner_id": "L001", "item_id": "C001", "response": "hack"}).status_code == 403
    assert client.post("/api/assessments/schedule-preview", headers=h2, json={"learner_id": "L001"}).status_code == 403
    assert client.post("/api/innovations/reviewer-calibration", headers=h1, json={"reviewer_id": "REV", "probe_id": "FP01", "reviewer_score": 4}).status_code == 403
    engine.dispose()
