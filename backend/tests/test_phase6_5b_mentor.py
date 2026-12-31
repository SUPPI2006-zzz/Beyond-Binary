"""Phase 6.5B tests for Personalized AI Mentor, Exam-Aware Planner, Course Expiry, Independent DSA & Project Studio."""
from __future__ import annotations

from datetime import date, timedelta
import pytest

from backend.app import create_app
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.scripts.seed_v2 import seed_v2_demo


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "phase6_5b.sqlite3"
    app = create_app(f"sqlite:///{db_file}")
    app.config["TESTING"] = True
    engine = app.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    seed_v2_demo(engine)
    with app.test_client() as c:
        yield c
    engine.dispose()


def test_profile_courses_expiry_exam_planner_and_reschedule(client):
    today = date.today()
    deadline = (today + timedelta(days=14)).isoformat()
    exp_soon = (today + timedelta(days=3)).isoformat()

    prof = client.put(
        "/api/mentor/profile/L050",
        json={
            "institution": "Demo Institute of Technology",
            "branch": "CSE",
            "semester": "6",
            "daily_study_hours": 2.0,
            "prep_start_date": today.isoformat(),
            "prep_deadline": deadline,
            "preferred_languages": ["cpp", "python"],
            "learning_goals": "Full-stack & DSA placement readiness",
        },
    )
    assert prof.status_code == 200
    assert prof.get_json()["data"]["branch"] == "CSE"

    # Add course expiring in 3 days with 12h of lectures -> infeasible_overload at 2h/day
    csv_lec = "title,duration_mins,completed\n" + "\n".join(f"L{i},120,false" for i in range(1, 7))
    crs = client.post(
        "/api/mentor/courses/L050",
        json={"course_name": "DSA Bootcamp", "provider": "Custom", "access_expiry_date": exp_soon, "lectures_csv": csv_lec},
    )
    assert crs.status_code == 201
    c_item = crs.get_json()["data"][0]
    assert c_item["feasibility"] == "infeasible_overload"
    assert c_item["deadline_warning"] is not None

    # Add exam event -> exam-aware reduced capacity
    exam_day = (today + timedelta(days=1)).isoformat()
    ev = client.post("/api/mentor/events/L050", json={"title": "OS Midsem", "event_type": "exam", "event_date": exam_day})
    assert ev.status_code == 201

    plan = client.post("/api/mentor/planner/generate", json={"learner_id": "L050", "start_date": today.isoformat(), "deadline_date": deadline}).get_json()["data"]
    assert plan["feasibility_status"] == "overloaded"
    exam_block = next(d for d in plan["daily_tasks"] if d["date"] == exam_day)
    assert exam_block["mode"] == "examination_priority_light_revision"
    assert exam_block["available_hours"] <= 1.0

    # Mark task completed, then reschedule missed day without doubling daily hours
    first_task = plan["daily_tasks"][0]["tasks"][0]["block_id"]
    upd = client.patch(f"/api/mentor/planner/{plan['plan_id']}/task", json={"learner_id": "L050", "block_id": first_task, "status": "completed"})
    assert upd.status_code == 200

    resch = client.post(f"/api/mentor/planner/{plan['plan_id']}/reschedule", json={"learner_id": "L050", "missed_dates": [today.isoformat()]})
    assert resch.status_code == 200
    assert "without doubling daily hours" in resch.get_json()["data"]["explanation"]


def test_curriculum_coding_isolation_projects_reviews_and_10_mentor_modes(client):
    modes = client.get("/api/mentor/modes").get_json()["data"]
    assert len(modes) == 10

    cur = client.get("/api/mentor/curriculum-matrix").get_json()["data"]
    assert cur["domains_count"] == 9
    assert cur["topics_count"] >= 70

    dsa = client.get("/api/mentor/dsa-bank?language=cpp").get_json()["data"]
    assert len(dsa) >= 6

    c1 = client.post("/api/mentor/coding/L050", json={"title": "Two Sum", "language": "cpp", "solve_mode": "independent"})
    c2 = client.post("/api/mentor/coding/L050", json={"title": "Knapsack", "language": "cpp", "solve_mode": "ai_assisted", "saved_for_revision": True})
    assert c1.status_code == 201 and c2.status_code == 201
    c_data = c2.get_json()["data"]
    assert c_data["independent_count"] == 1
    assert c_data["assisted_count"] == 1

    rev_q = client.get("/api/mentor/revision-queue/L050").get_json()["data"]
    assert any(r["kind"] == "coding_revision" for r in rev_q)

    prj = client.post("/api/mentor/projects/L050", json={"title": "Proof Ledger API", "testing_checklist_done": True, "readme_checklist_done": True})
    assert prj.status_code == 201
    assert len(prj.get_json()["data"]) == 1

    reviews = client.get("/api/mentor/reviews/L050").get_json()["data"]
    assert reviews["weekly_review"]["independent_problems_solved"] == 1
    assert reviews["monthly_placement_review"]["projects_with_checklists_ready"] == 1

    mem = client.post("/api/mentor/memory/L050", json={"note_text": "Prefer C++ STL for timed DSA", "specialist_mode": "dsa"})
    assert mem.status_code == 201
    mem_id = mem.get_json()["data"][0]["id"]

    chat = client.post("/api/mentor/chat", json={"learner_id": "L050", "specialist_mode": "dsa", "message": "How should I revise graphs?"})
    assert chat.status_code == 200
    assert "DSA Mentor" in chat.get_json()["data"]["reply"]

    del_mem = client.delete(f"/api/mentor/memory/L050/{mem_id}")
    assert del_mem.status_code == 200
