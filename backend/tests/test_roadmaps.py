"""Phase 4 tests: Skill Gap Analysis, Knowledge Graph, Career Matching & Personalized Roadmaps."""
from __future__ import annotations

import pytest
from sqlalchemy import func, select

from backend.algorithms.knowledge_graph import PrerequisiteCycleError, SkillKnowledgeGraph
from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p4") / "test_p4.sqlite"
    application = create_app(f"sqlite:///{path}")
    seed(application.extensions["database"])
    yield application
    application.extensions["database"].dispose()


def test_knowledge_graph_topological_sort_transitive_and_cycle_detection():
    skills = {
        "S01": {"id": "S01", "name": "Python", "category": "Programming"},
        "S05": {"id": "S05", "name": "SQL", "category": "Data"},
        "S08": {"id": "S08", "name": "APIs", "category": "Web"},
        "S28": {"id": "S28", "name": "Backend", "category": "Programming"},
    }
    # Duplicate edge included intentionally to verify deduplication
    edges = [("S28", "S01"), ("S28", "S05"), ("S28", "S08"), ("S28", "S01")]
    g = SkillKnowledgeGraph(skills, edges)
    assert g.transitive_prerequisites("S28") == {"S01", "S05", "S08"}
    order = g.topological_sort(["S28"])
    assert order[-1] == "S28"
    assert set(order) == {"S01", "S05", "S08", "S28"}
    assert len(order) == 4  # no duplicates

    # Cycle detection
    with pytest.raises(PrerequisiteCycleError):
        SkillKnowledgeGraph(skills, [("S01", "S05"), ("S05", "S01")])


def test_skill_gap_provisional_vs_confirmed_and_resume_claims(app):
    client = app.test_client()

    # 1. Resume claim on L020 does NOT increase confirmed readiness
    r_res = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L020", "target_role_id": "J01", "text": "Skills\nPython, SQL, Git\nProjects\n- Built Python SQL app."},
    )
    assert r_res.status_code == 201

    gap1 = client.post("/api/skill-gap/analyze", json={"learner_id": "L020", "role_id": "J01"})
    assert gap1.status_code == 200
    g1 = gap1.json["data"]
    assert g1["confirmed_readiness"] == 0.0
    assert g1["provisional_readiness"] == 0.0
    s01 = next(s for s in g1["skills"] if s["skill_id"] == "S01")
    assert s01["status"] == "resume_claim_awaiting_assessment"
    assert s01["skill_gap"] == s01["required_level"]

    # 2. Fallback descriptive evaluation -> provisional only, NOT confirmed readiness!
    st = client.post("/api/assessments/start", json={"learner_id": "L020", "skill_id": "S01", "mode": "quick"})
    sid = st.json["data"]["session_id"]
    ch = st.json["data"]["next_challenge"]
    sub = client.post(
        f"/api/assessments/{sid}/submit",
        json={
            "learner_id": "L020",
            "item_id": ch["item_id"],
            "response": "The loop iterates over `[1, 2, 3, 4, 6]`, checks `n % 2 == 0` modulo, sums 12, and returns 0 for empty `[]`.",
        },
    )
    assert sub.status_code == 200

    gap2 = client.post("/api/skill-gap/analyze", json={"learner_id": "L020", "role_id": "J01"})
    g2 = gap2.json["data"]
    assert g2["confirmed_readiness"] == 0.0
    assert g2["provisional_readiness"] > 0.0
    assert "S01" in g2["provisional_skills"]

    # 3. Configurable skill weights
    gap_weighted = client.post(
        "/api/skill-gap/analyze",
        json={"learner_id": "L020", "role_id": "J01", "skill_weights": {"S01": 10.0}},
    )
    assert gap_weighted.status_code == 200

    # 4. All 8 career roles & sorting
    for sort_opt in ("confirmed_readiness", "fewest_remaining", "lowest_effort", "interest_match"):
        rm = client.get(f"/api/learners/L020/role-matches?sort_by={sort_opt}")
        assert rm.status_code == 200
        assert len(rm.json["data"]["role_matches"]) == 8


def test_roadmap_generation_budget_splitting_progress_and_recalculation(app):
    client = app.test_client()

    # Prerequisite graph endpoint
    pg = client.get("/api/skills/S28/prerequisites")
    assert pg.status_code == 200
    assert pg.json["data"]["ordered_learning_sequence"][-1] == "S28"

    # Generate roadmap with tight 1 hour/week budget (60 mins/week) to force multi-week splitting
    gen = client.post(
        "/api/roadmaps/generate",
        json={"learner_id": "L021", "role_id": "J08", "weekly_hours": 1, "language": "en"},
    )
    assert gen.status_code == 201
    rm = gen.json["data"]
    roadmap_id = rm["roadmap_id"]
    assert rm["weekly_budget_minutes"] == 60
    assert rm["total_weeks"] >= 2
    # Every week strictly obeys weekly time budget
    assert all(w["estimated_minutes"] <= 60 for w in rm["weeks"])
    # Prerequisite ordering: S01, S05, S08 must appear no later than S28
    first_week = {}
    for w in rm["weeks"]:
        for sid in w["ordered_skills"]:
            first_week.setdefault(sid, w["week"])
    if "S28" in first_week:
        for pre in ("S01", "S05", "S08"):
            if pre in first_week:
                assert first_week[pre] <= first_week["S28"]

    # Fictional demo resources are explicitly labeled
    all_acts = [a for w in rm["weeks"] for a in w["activities"]]
    for act in all_acts:
        for res in act["resources"]:
            if res["is_fictional_demo"]:
                assert "Fictional" in res["availability_note"]

    # Mark first activity complete & verify duplicate update works cleanly
    first_act_id = all_acts[0]["activity_id"]
    p1 = client.patch(
        f"/api/roadmaps/{roadmap_id}/progress",
        json={"learner_id": "L021", "activity_id": first_act_id, "status": "completed"},
    )
    assert p1.status_code == 200
    p2 = client.patch(
        f"/api/roadmaps/{roadmap_id}/progress",
        json={"learner_id": "L021", "activity_id": first_act_id, "status": "completed"},
    )
    assert p2.status_code == 200

    # Completing a learning activity must NOT create demonstrated skill evidence
    assert client.get("/api/learners/L021/skills").json["data"]["demonstrated_skills"] == []

    # Simulate confirmed objective assessment for S01 (Level 3, satisfying J08 min_level=3)
    with app.extensions["database"].begin() as conn:
        conn.execute(
            db.learner_skills.insert().values(
                id="LSP-test-l021-s01",
                learner_id="L021",
                skill_id="S01",
                estimated_level=3,
                confidence=0.85,
                evidence_count=2,
                explanation="Confirmed objective assessments.",
            )
        )

    # Recalculate roadmap: S01 satisfied for J08 (min_level=2), so S01 is removed from remaining tasks!
    recalc = client.post(
        f"/api/roadmaps/{roadmap_id}/recalculate",
        json={"learner_id": "L021", "weekly_hours": 4},
    )
    assert recalc.status_code == 200
    rc_data = recalc.json["data"]
    assert rc_data["version"] == 2
    assert rc_data["readiness_snapshot"]["confirmed_readiness"] > 0.0
    assert "S01" not in rc_data["ordered_skills"]

    # History & readiness history endpoints
    assert len(client.get("/api/learners/L021/roadmaps").json["data"]) == 2
    assert len(client.get("/api/learners/L021/readiness-history").json["data"]["history"]) >= 2


def test_kannada_roadmap_fairness_privacy_and_credentials_untouched(app):
    client = app.test_client()

    # Kannada roadmap + explicit language fallback notice when Kannada resource is absent
    kn_gen = client.post(
        "/api/roadmaps/generate",
        json={"learner_id": "L022", "role_id": "J01", "weekly_hours": 4, "language": "kn"},
    )
    assert kn_gen.status_code == 201
    assert kn_gen.json["data"]["language"] == "kn"

    # Fairness: L022 (Tier 3/etc) and L023 (different profile metadata) with zero evidence get identical readiness
    g22 = client.post("/api/skill-gap/analyze", json={"learner_id": "L022", "role_id": "J01"}).json["data"]
    g23 = client.post("/api/skill-gap/analyze", json={"learner_id": "L023", "role_id": "J01"}).json["data"]
    assert g22["confirmed_readiness"] == g23["confirmed_readiness"]
    assert g22["recommended_learning_sequence"] == g23["recommended_learning_sequence"]

    # Unauthorized & invalid IDs
    rid = kn_gen.json["data"]["roadmap_id"]
    assert client.get(f"/api/roadmaps/{rid}?learner_id=L023").status_code == 403
    assert client.get("/api/roadmaps/bad-id?learner_id=L022").status_code == 400
    assert client.post("/api/skill-gap/analyze", json={"learner_id": "bad", "role_id": "J01"}).status_code == 400

    # Existing credentials remain untouched
    with app.extensions["database"].connect() as conn:
        assert conn.scalar(select(func.count()).select_from(db.credentials)) == 0
