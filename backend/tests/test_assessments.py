"""Phase 3 tests: Adaptive Multilingual AI Skill Assessments, Integrity, and Fairness."""
from __future__ import annotations

import json
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import func, select

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.services.ai_evaluator import (
    DeterministicEvaluationProvider,
    LLMEvaluationProvider,
    evaluate_sample_answers_agreement,
)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p3") / "test_p3.sqlite"
    application = create_app(f"sqlite:///{path}")
    seed(application.extensions["database"])
    yield application
    application.extensions["database"].dispose()


def test_assessment_creation_resume_prioritization_and_hidden_keys(app):
    client = app.test_client()

    # Upload resume claim for L001 (claiming S01 Python, S05 SQL)
    r_res = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L001", "target_role_id": "J01", "text": "Skills\nPython, SQL\nProjects\n- Built Flask SQL app."},
    )
    assert r_res.status_code == 201

    # Start quick assessment (5 challenges) for J01
    start = client.post(
        "/api/assessments/start",
        json={"learner_id": "L001", "role_id": "J01", "mode": "quick", "language": "en"},
    )
    assert start.status_code == 201
    data = start.json["data"]
    assert data["max_challenges"] == 5
    ch = data["next_challenge"]
    assert ch["ordinal"] == 1
    assert "verify_resume_claim" in ch["selection_reason"] or "untested_required_skill" in ch["selection_reason"]
    # Hidden keys/rubrics must NEVER be exposed
    assert "answer_key" not in ch
    assert "expected_evidence" not in ch
    assert "rubric" not in ch

    # Cannot directly modify proficiency via start/submit
    assert client.post("/api/learners/L001/skills", json={"skill_id": "S01", "level": 4}).status_code == 405


def test_adaptive_difficulty_follow_up_no_repetition_and_completion(app):
    client = app.test_client()
    start = client.post(
        "/api/assessments/start",
        json={"learner_id": "L002", "skill_id": "S01", "mode": "quick", "language": "en"},
    )
    assert start.status_code == 201
    sid = start.json["data"]["session_id"]
    ch1 = start.json["data"]["next_challenge"]
    seen_ids = {ch1["item_id"]}

    # 1. Submit strong answer -> difficulty increases
    strong_answer = (
        "The loop iterates over `[1, 2, 3, 4, 6]`, checks `n % 2 == 0` using modulo, "
        "and adds even numbers 2 + 4 + 6 = 12. For an empty list `[]`, the loop does not run so it returns 0. "
        "Edge case: non-integer values would raise TypeError."
    )
    sub1 = client.post(
        f"/api/assessments/{sid}/submit",
        json={
            "learner_id": "L002",
            "item_id": ch1["item_id"],
            "client_attempt_id": "cli-1",
            "response": strong_answer,
        },
    )
    assert sub1.status_code == 200
    assert sub1.json["data"]["evaluation"]["score"] >= 3
    assert sub1.json["data"]["adaptation"]["reason"] == "difficulty_increased_after_strong_answer"
    # Guardrail: single beginner item must NOT grant Level 3 or 4
    assert sub1.json["data"]["skill_profile_update"]["estimated_level"] <= 2

    # Idempotent replay with same client_attempt_id returns 200
    replay = client.post(
        f"/api/assessments/{sid}/submit",
        json={
            "learner_id": "L002",
            "item_id": ch1["item_id"],
            "client_attempt_id": "cli-1",
            "response": strong_answer,
        },
    )
    assert replay.status_code == 200
    assert replay.json["data"]["idempotent_replay"] is True

    # Conflicting replay with same client_attempt_id -> 409
    conflict = client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L002", "item_id": ch1["item_id"], "client_attempt_id": "cli-1", "response": "Different answer"},
    )
    assert conflict.status_code == 409

    # Duplicate submission without client_attempt_id -> 409
    dup = client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L002", "item_id": ch1["item_id"], "response": "Another try"},
    )
    assert dup.status_code == 409

    ch2 = sub1.json["data"]["next_challenge"]
    assert ch2 is not None and ch2["item_id"] not in seen_ids
    seen_ids.add(ch2["item_id"])

    # 2. Save draft & submit weak answer -> difficulty decreases
    draft = client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L002", "item_id": ch2["item_id"], "response": "partial draft...", "save_draft": True},
    )
    assert draft.status_code == 200 and draft.json["data"]["draft_saved"] is True
    assert client.get(f"/api/assessments/{sid}?learner_id=L002").json["data"]["drafts"][ch2["item_id"]] == "partial draft..."

    sub2 = client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L002", "item_id": ch2["item_id"], "response": "I think there is a bug in the function."},
    )
    assert sub2.status_code == 200
    assert sub2.json["data"]["evaluation"]["score"] <= 2
    ch3 = sub2.json["data"]["next_challenge"]
    assert ch3 is not None and ch3["item_id"] not in seen_ids

    # Complete session and inspect results + progression + credentials untouched
    comp = client.post(f"/api/assessments/{sid}/complete", json={"learner_id": "L002"})
    assert comp.status_code == 200 and comp.json["data"]["status"] == "completed"

    results = client.get(f"/api/assessments/{sid}/results?learner_id=L002")
    assert results.status_code == 200 and len(results.json["data"]["attempts"]) == 2

    prog = client.get("/api/learners/L002/progress")
    assert prog.status_code == 200 and len(prog.json["data"]["events"]) >= 2

    skills_prof = client.get("/api/learners/L002/skills")
    assert skills_prof.status_code == 200 and len(skills_prof.json["data"]["demonstrated_skills"]) >= 1
    assert skills_prof.json["data"]["rag_context"]["privacy_scope"] == "private_learner_context_only"

    hist = client.get("/api/learners/L002/assessments")
    assert hist.status_code == 200 and any(a["session_id"] == sid for a in hist.json["data"])

    with app.extensions["database"].connect() as conn:
        assert conn.scalar(select(func.count()).select_from(db.credentials)) == 0


def test_session_expiration_unassigned_item_and_invalid_ids(app):
    client = app.test_client()
    start = client.post("/api/assessments/start", json={"learner_id": "L003", "skill_id": "S05", "mode": "quick"})
    sid = start.json["data"]["session_id"]

    # Unassigned item -> 403
    unassigned = client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L003", "item_id": "C999", "response": "test"},
    )
    assert unassigned.status_code == 403

    # Wrong learner -> 403
    assert client.get(f"/api/assessments/{sid}?learner_id=L004").status_code == 403

    # Invalid session ID -> 400
    assert client.get("/api/assessments/bad-id?learner_id=L003").status_code == 400

    # Expire session in DB and verify 409 on next/submit
    with app.extensions["database"].begin() as conn:
        conn.execute(
            db.sessions.update()
            .where(db.sessions.c.id == sid)
            .values(expires_at=datetime.now(timezone.utc) - timedelta(minutes=5))
        )
    assert client.get(f"/api/assessments/{sid}/next?learner_id=L003").status_code == 409


def test_objective_item_llm_validation_timeout_and_malformed_json(app):
    # 1. Objective item evaluation
    det = DeterministicEvaluationProvider()
    obj_ok = det.evaluate(
        prompt="print(2+2)", answer="4", expected_evidence=[], difficulty=-1.0,
        rubric={}, language="en", challenge_type="predict_output", answer_key="4",
    )
    assert obj_ok["score"] == 4 and obj_ok["evaluation_method"] == "deterministic_objective"

    # 2. Mocked valid LLM structured JSON
    llm = LLMEvaluationProvider(timeout_seconds=1.0, max_retries=0)
    valid_json = json.dumps({
        "score": 3, "correctness": "correct", "reasoning_quality": "clear",
        "practical_understanding": "solid", "strengths": ["Clear explanation"],
        "missing_understanding": ["Edge case"], "evidence_excerpts": ["primary key"],
        "explanation": "Good explanation.", "suggested_follow_up": "advance_difficulty",
        "feedback_language": "en", "confidence": 0.88,
    })
    with patch.dict("os.environ", {"GEMINI_API_KEY": "fake-key"}), \
         patch.object(LLMEvaluationProvider, "_call_provider", return_value=valid_json):
        res = llm.evaluate(
            prompt="Explain PK", answer="Primary key uniquely identifies rows.",
            expected_evidence=["unique"], difficulty=-1.0, rubric={}, language="en",
            challenge_type="concept_explanation",
        )
        assert res["score"] == 3 and res["evaluation_method"] == "llm_gemini"

    # 3. Mocked LLM timeout -> clean fallback
    with patch.dict("os.environ", {"GEMINI_API_KEY": "fake-key"}), \
         patch.object(LLMEvaluationProvider, "_call_provider", side_effect=urllib.error.URLError("timeout")):
        res_to = llm.evaluate(
            prompt="Explain PK", answer="Primary key uniquely identifies each row in a table because it is unique.",
            expected_evidence=["unique", "table"], difficulty=-1.0, rubric={}, language="en",
            challenge_type="concept_explanation",
        )
        assert res_to["evaluation_method"] == "deterministic_rubric_fallback"
        assert res_to["review_status"] == "pending_ai_review_fallback"

    # 4. Mocked malformed JSON / out-of-range score -> clean fallback
    with patch.dict("os.environ", {"GEMINI_API_KEY": "fake-key"}), \
         patch.object(LLMEvaluationProvider, "_call_provider", return_value='{"score": 99}'):
        res_bad = llm.evaluate(
            prompt="Explain PK", answer="Primary key is unique.",
            expected_evidence=["unique"], difficulty=-1.0, rubric={}, language="en",
            challenge_type="concept_explanation",
        )
        assert 0 <= res_bad["score"] <= 4
        assert res_bad["evaluation_method"] == "deterministic_rubric_fallback"


def test_kannada_assessment_and_fairness_probes_and_sample_agreement(app):
    client = app.test_client()

    # Kannada assessment + mixed Kannada-English answer
    start = client.post("/api/assessments/start", json={"learner_id": "L005", "skill_id": "S05", "mode": "quick", "language": "kn"})
    assert start.status_code == 201
    sid = start.json["data"]["session_id"]
    ch = start.json["data"]["next_challenge"]
    sub = client.post(
        f"/api/assessments/{sid}/submit",
        json={
            "learner_id": "L005",
            "item_id": ch["item_id"],
            "language": "kn",
            "response": (
                "Students table ನಲ್ಲಿ student_id primary key ಆಗಿರುತ್ತದೆ ಏಕೆಂದರೆ ಅದು unique ಆಗಿರುತ್ತದೆ. "
                "Courses table ನಲ್ಲಿ student_id foreign key ಆಗಿ reference ನೀಡುತ್ತದೆ. ಉದಾಹರಣೆಗೆ `student_id = 101`."
            ),
        },
    )
    assert sub.status_code == 200
    assert sub.json["data"]["evaluation"]["feedback_language"] == "kn"
    assert sub.json["data"]["evaluation"]["score"] >= 3

    # Evaluate all 20 organizer fairness probes across 5 groups
    det = DeterministicEvaluationProvider()
    with app.extensions["database"].connect() as conn:
        probes = conn.execute(select(db.probes.c.probe_set, db.probes.c.profile, db.probes.c.answer_text)).mappings().all()
        assert len(probes) == 20
        scores_by_set: dict[str, set[int]] = {}
        for p in probes:
            ev = det.evaluate(
                prompt="Fairness probe", answer=p["answer_text"],
                expected_evidence=["index", "fast", "search", "data", "example"],
                difficulty=0.0, rubric={}, language="en", challenge_type="concept_explanation",
            )
            scores_by_set.setdefault(p["probe_set"], set()).add(ev["score"])
        assert len(scores_by_set) == 5
        assert all(len(s) == 1 for s in scores_by_set.values())

        # Measure agreement on 22 organizer sample descriptive answers
        sample_rows = [
            dict(r)
            for r in conn.execute(
                select(db.answers.c.id, db.answers.c.prompt_id, db.answers.c.language, db.answers.c.human_score, db.answers.c.answer_text)
            ).mappings()
        ]
        metrics = evaluate_sample_answers_agreement(sample_rows, det)
        assert metrics["count"] == 22
        assert metrics["within_one_pct"] >= 50.0
