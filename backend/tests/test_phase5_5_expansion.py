"""Phase 5.5 tests: 6 Educational Games + Evidence Isolation, Freshness Forecast, Proof Conflict Resolver, Integrity Audit & Privacy Audit."""
from __future__ import annotations

import pytest

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p55") / "test_phase55.sqlite"
    application = create_app(f"sqlite:///{path}")
    engine = application.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    yield application
    engine.dispose()


def test_educational_games_scoring_and_strict_evidence_isolation(app):
    client = app.test_client()
    engine = app.extensions["database"]
    with engine.connect() as conn:
        skills_before = [dict(r) for r in conn.execute(db.learner_skills.select().where(db.learner_skills.c.learner_id == "L002")).mappings()]

    games_res = client.get("/api/journey/games?learner_id=L002")
    assert games_res.status_code == 200
    games = games_res.json["data"]
    assert len(games) >= 13

    # Submit MCQ logic game + static Python bug-hunt game
    logic = client.post("/api/journey/games/GAME-LOGIC-CIRCUIT/submit", json={"learner_id": "L002", "round_id": "R1", "answer": "1"})
    assert logic.status_code == 200
    assert logic.json["data"]["passed"] is True
    assert logic.json["data"]["host_code_executed"] is False
    assert logic.json["data"]["xp_awarded"] == 25

    bug_ok = client.post(
        "/api/journey/games/GAME-BUG-HUNTER/submit",
        json={"learner_id": "L002", "round_id": "R1", "answer": "def append_item(val, items=None):\n    if items is None:\n        items = []\n    items.append(val)\n    return items\n"},
    )
    assert bug_ok.status_code == 200 and bug_ok.json["data"]["passed"] is True

    with engine.connect() as conn:
        skills_after = [dict(r) for r in conn.execute(db.learner_skills.select().where(db.learner_skills.c.learner_id == "L002")).mappings()]
    assert [(s["skill_id"], s["estimated_level"]) for s in skills_before] == [(s["skill_id"], s["estimated_level"]) for s in skills_after]


def test_freshness_forecast_conflict_resolver_integrity_and_privacy_audits(app):
    client = app.test_client()

    fc = client.get("/api/innovations/freshness-forecast/L050")
    assert fc.status_code == 200
    assert "forecasts" in fc.json["data"]
    if fc.json["data"]["forecasts"]:
        f0 = fc.json["data"]["forecasts"][0]
        assert f0["historical_score_preserved"] is True
        assert f0["day_90_score"] <= f0["now_score"]

    res = client.post("/api/innovations/proof-graph/L050/resolve-conflict")
    assert res.status_code == 200
    assert "resolution_plan" in res.json["data"]

    ia = client.get("/api/claims/integrity-audit/L050")
    assert ia.status_code == 200
    assert ia.json["data"]["all_receipts_sha256_valid"] is True

    pa = client.get("/api/privacy/audit/L050")
    assert pa.status_code == 200
    assert "data_retention_policy" in pa.json["data"]
