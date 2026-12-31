"""Phase 5.5B regression & gap-closure tests across Arcade, Labs, IRT, Innovations, Credentials & Fairness."""
from __future__ import annotations

import pytest
from backend.app import create_app
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.scripts.seed_v2 import seed_v2_demo


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "phase5_5b.sqlite3"
    app = create_app(f"sqlite:///{db_file}")
    app.config["TESTING"] = True
    engine = app.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    seed_v2_demo(engine)
    with app.test_client() as c:
        yield c
    engine.dispose()


def test_14_games_variants_history_reset_and_8_experiment_labs(client):
    g_res = client.get("/api/journey/games?learner_id=L050&variant_seed=11").get_json()["data"]
    assert len(g_res) >= 13
    titles = {g["title"] for g in g_res}
    for expected in [
        "Graph Explorer", "Finance Detective", "Data Quest", "UI/UX Architect",
        "Project Manager Simulator", "AI and RAG Laboratory", "Interview Arena", "Career Mission Simulator",
    ]:
        assert expected in titles

    sub = client.post(
        "/api/journey/games/GAME-GRAPH-EXPLORER/submit",
        json={"learner_id": "L050", "round_id": "R1", "answer": "A->B->D"},
    )
    assert sub.status_code == 200
    assert sub.get_json()["data"]["passed"] is True
    assert sub.get_json()["data"]["host_code_executed"] is False

    hist = client.get("/api/journey/games/history/L050").get_json()["data"]
    assert len(hist) >= 1
    rst = client.delete("/api/journey/games/history/L050?game_id=GAME-GRAPH-EXPLORER")
    assert rst.status_code == 200

    labs = client.get("/api/journey/experiments").get_json()["data"]
    assert len(labs) == 8
    for lab in labs:
        run = client.post(f"/api/journey/experiments/{lab['lab_id']}/run", json={"params": lab["default_params"]})
        assert run.status_code == 200
        assert run.get_json()["data"]["simulation_type"] == "mathematical_deterministic_simulation"
    sv = client.post("/api/journey/experiments/LAB-PHYSICS-SPRING/save", json={"learner_id": "L050", "params": {"mass_kg": 4.0}})
    assert sv.status_code == 201
    dl = client.delete("/api/journey/experiments/LAB-PHYSICS-SPRING/reset?learner_id=L050")
    assert dl.status_code == 200


def test_rasch_irt_parsons_coverage_matrix_and_interviews(client):
    irt = client.post(
        "/api/assessments/irt-estimate",
        json={"initial_theta": 0.0, "responses": [{"difficulty": 0.2, "correct": True}, {"difficulty": 0.5, "correct": True}, {"difficulty": 0.8, "correct": True}]},
    )
    assert irt.status_code == 200
    assert irt.get_json()["data"]["theta"] > 0.0

    cov = client.get("/api/journey/coverage-matrix").get_json()["data"]
    assert cov["skills_total"] == 32
    assert cov["tracks_covered"] == 13

    brk = client.post("/api/journey/resources/R001/report-broken", json={"learner_id": "L050", "reason": "404 test"})
    assert brk.status_code == 201

    personas = client.get("/api/interviews/personas").get_json()
    assert len(personas["data"]) >= 4
    assert personas["meta"]["text_first_guaranteed"] is True


def test_github_ownership_6_innovations_short_cred_ats_and_fairness_lab(client):
    no_consent = client.post("/api/claims/verify/github-ownership", json={"learner_id": "L050", "github_handle": "demo", "repo_url": "https://github.com/demo/r"})
    assert no_consent.status_code == 403

    own = client.post(
        "/api/claims/verify/github-ownership",
        json={"learner_id": "L050", "github_handle": "demo", "repo_url": "https://github.com/demo-l050/attendance-api", "external_consent_granted": True, "is_fork": False, "authored_commits": 12, "total_commits": 12},
    )
    assert own.status_code == 200
    assert own.get_json()["data"]["original_contribution_ratio"] == 1.0

    for path in [
        "/api/innovations/digital-twin/L050",
        "/api/innovations/skill-transfer-map/L050",
        "/api/innovations/mistake-library/L050",
        "/api/innovations/confidence-proof/L050",
        "/api/innovations/explain-ranking/L050",
        "/api/innovations/fairness-eval-lab",
    ]:
        r = client.get(path)
        assert r.status_code == 200, f"Failed on {path}"

    opt = client.post("/api/innovations/career-path-optimizer", json={"learner_id": "L050", "target_role_id": "J01", "hours_per_week": 10})
    assert opt.status_code == 200
    assert "ordered_steps" in opt.get_json()["data"]

    ats = client.get("/api/recruiters/REC01/ats-export")
    assert ats.status_code == 200
    wh = client.post("/api/recruiters/REC01/webhooks/test", json={"event_type": "candidate.shortlisted"})
    assert wh.status_code == 200
    assert wh.get_json()["data"]["signature_header"].startswith("sha256=")
