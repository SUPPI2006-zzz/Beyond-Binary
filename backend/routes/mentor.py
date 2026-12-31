"""REST API endpoints for Phase 6.5B Personalized AI Mentor & Placement Preparation Ecosystem."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, NotFound

from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.mentor_planner import (
    DSA_PROBLEM_BANK,
    PLACEMENT_CURRICULUM_CATALOG,
    SPECIALIST_MODES,
    build_spaced_revision_queue,
    generate_exam_aware_plan,
    generate_mentor_reply,
    generate_progress_reviews,
    optimize_course_priorities,
    parse_lectures_csv,
    reschedule_missed_tasks,
)

mentor_api = Blueprint("mentor", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _require_learner(conn, learner_id: str) -> None:
    is_mock = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
    if not is_mock:
        raise NotFound("Learner not found.")


@mentor_api.get("/mentor/modes")
def get_mentor_modes():
    return {"data": list(SPECIALIST_MODES)}


@mentor_api.get("/mentor/curriculum-matrix")
def get_curriculum_matrix():
    return {
        "data": {
            "domains_count": len(PLACEMENT_CURRICULUM_CATALOG),
            "topics_count": sum(len(d["topics"]) for d in PLACEMENT_CURRICULUM_CATALOG),
            "domains": list(PLACEMENT_CURRICULUM_CATALOG),
        }
    }


@mentor_api.get("/mentor/dsa-bank")
def get_dsa_bank():
    topic = request.args.get("topic")
    difficulty = request.args.get("difficulty")
    language = request.args.get("language")
    items = list(DSA_PROBLEM_BANK)
    if topic:
        items = [x for x in items if topic.lower() in x["topic"].lower()]
    if difficulty and difficulty != "all":
        items = [x for x in items if x["difficulty"] == difficulty]
    if language and language != "all":
        items = [x for x in items if language in x["languages"]]
    return {"data": items}


@mentor_api.get("/mentor/profile/<learner_id>")
def get_mentor_profile(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        row = conn.execute(select(db.mentor_profiles).where(db.mentor_profiles.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            return {
                "data": {
                    "learner_id": learner_id,
                    "institution": "",
                    "branch": "",
                    "semester": "",
                    "target_roles": [],
                    "prep_start_date": "",
                    "prep_deadline": "",
                    "daily_study_hours": 2.5,
                    "timetable": {},
                    "preferred_languages": ["python", "cpp"],
                    "learning_goals": "",
                    "prep_level": "intermediate",
                    "unavailable_days": [],
                }
            }
        return {
            "data": {
                "learner_id": learner_id,
                "institution": row["institution"],
                "branch": row["branch"],
                "semester": row["semester"],
                "target_roles": row["target_roles_json"] or [],
                "prep_start_date": row["prep_start_date"],
                "prep_deadline": row["prep_deadline"],
                "daily_study_hours": row["daily_study_hours"],
                "timetable": row["timetable_json"] or {},
                "preferred_languages": row["preferred_languages_json"] or ["python"],
                "learning_goals": row["learning_goals"] or "",
                "prep_level": row["prep_level"],
                "unavailable_days": row["unavailable_days_json"] or [],
            }
        }


@mentor_api.put("/mentor/profile/<learner_id>")
def put_mentor_profile(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    daily_hours = max(0.5, min(14.0, float(payload.get("daily_study_hours", 2.5))))
    values = {
        "institution": str(payload.get("institution", ""))[:140],
        "branch": str(payload.get("branch", ""))[:100],
        "semester": str(payload.get("semester", ""))[:40],
        "target_roles_json": list(payload.get("target_roles") or []),
        "prep_start_date": str(payload.get("prep_start_date", ""))[:20],
        "prep_deadline": str(payload.get("prep_deadline", ""))[:20],
        "daily_study_hours": daily_hours,
        "timetable_json": dict(payload.get("timetable") or {}),
        "preferred_languages_json": list(payload.get("preferred_languages") or ["python"]),
        "learning_goals": str(payload.get("learning_goals", ""))[:1000],
        "prep_level": str(payload.get("prep_level", "intermediate"))[:30],
        "unavailable_days_json": list(payload.get("unavailable_days") or []),
        "updated_at": datetime.now(timezone.utc),
    }
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        existing = conn.execute(select(db.mentor_profiles.c.id).where(db.mentor_profiles.c.learner_id == learner_id)).scalar_one_or_none()
        if existing:
            conn.execute(db.mentor_profiles.update().where(db.mentor_profiles.c.id == existing).values(**values))
        else:
            conn.execute(db.mentor_profiles.insert().values(id=f"MP-{uuid.uuid4().hex[:10]}", learner_id=learner_id, **values))
    return get_mentor_profile(learner_id)


@mentor_api.get("/mentor/events/<learner_id>")
def list_academic_events(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        rows = [dict(r) for r in conn.execute(select(db.academic_events).where(db.academic_events.c.learner_id == learner_id).order_by(db.academic_events.c.event_date)).mappings()]
        return {"data": rows}


@mentor_api.post("/mentor/events/<learner_id>")
def add_academic_event(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    event_type = str(payload.get("event_type", "exam")).strip()
    event_date = str(payload.get("event_date", "")).strip()
    if not title or not event_date or event_type not in {"exam", "internal_assessment", "assignment", "holiday"}:
        raise BadRequest("title, event_date, and valid event_type are required.")
    eid = f"EVT-{uuid.uuid4().hex[:10]}"
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        conn.execute(
            db.academic_events.insert().values(
                id=eid,
                learner_id=learner_id,
                title=title[:140],
                event_type=event_type,
                event_date=event_date[:20],
                end_date=(str(payload.get("end_date") or event_date))[:20],
                priority=str(payload.get("priority", "high"))[:20],
                estimated_hours=max(0.5, float(payload.get("estimated_hours", 2.0))),
                completed=bool(payload.get("completed", False)),
            )
        )
    return {"data": {"id": eid, "title": title, "event_type": event_type, "event_date": event_date}}, 201


@mentor_api.delete("/mentor/events/<learner_id>/<event_id>")
def delete_academic_event(learner_id: str, event_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        conn.execute(db.academic_events.delete().where(db.academic_events.c.id == event_id, db.academic_events.c.learner_id == learner_id))
    return {"data": {"deleted": True, "event_id": event_id}}


@mentor_api.get("/mentor/courses/<learner_id>")
def list_external_courses(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        prof = conn.execute(select(db.mentor_profiles.c.daily_study_hours).where(db.mentor_profiles.c.learner_id == learner_id)).scalar_one_or_none()
        daily_h = float(prof or 2.5)
        rows = [dict(r) for r in conn.execute(select(db.external_courses).where(db.external_courses.c.learner_id == learner_id)).mappings()]
        return {"data": optimize_course_priorities(rows, daily_study_hours=daily_h)}


@mentor_api.post("/mentor/courses/<learner_id>")
def add_external_course(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("course_name", "")).strip()
    if not name:
        raise BadRequest("course_name is required.")
    lectures = list(payload.get("lectures") or [])
    if payload.get("lectures_csv"):
        lectures = parse_lectures_csv(str(payload["lectures_csv"]))
    cid = f"CRS-{uuid.uuid4().hex[:10]}"
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        conn.execute(
            db.external_courses.insert().values(
                id=cid,
                learner_id=learner_id,
                course_name=name[:160],
                provider=str(payload.get("provider", "Custom"))[:80],
                subject=str(payload.get("subject", "Computer Science"))[:80],
                course_url=str(payload.get("course_url", ""))[:300] or None,
                access_expiry_date=str(payload.get("access_expiry_date", ""))[:20] or None,
                lectures_json=lectures,
                assignments_total=max(0, int(payload.get("assignments_total", 0))),
                assignments_completed=max(0, int(payload.get("assignments_completed", 0))),
                revision_required=bool(payload.get("revision_required", False)),
            )
        )
    return list_external_courses(learner_id), 201


@mentor_api.patch("/mentor/courses/<learner_id>/<course_id>")
def update_external_course(learner_id: str, course_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    with _engine().begin() as conn:
        row = conn.execute(select(db.external_courses).where(db.external_courses.c.id == course_id, db.external_courses.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Course not found.")
        updates: dict[str, Any] = {}
        if "lectures" in payload:
            updates["lectures_json"] = list(payload["lectures"])
        if "assignments_completed" in payload:
            updates["assignments_completed"] = max(0, int(payload["assignments_completed"]))
        if "revision_required" in payload:
            updates["revision_required"] = bool(payload["revision_required"])
        if updates:
            conn.execute(db.external_courses.update().where(db.external_courses.c.id == course_id).values(**updates))
    return list_external_courses(learner_id)


@mentor_api.get("/mentor/planner/<learner_id>")
def get_latest_study_plan(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        row = conn.execute(select(db.study_plans).where(db.study_plans.c.learner_id == learner_id).order_by(db.study_plans.c.created_at.desc()).limit(1)).mappings().one_or_none()
        if row is None:
            return {"data": None}
        return {
            "data": {
                "plan_id": row["id"],
                "learner_id": learner_id,
                "start_date": row["start_date"],
                "deadline_date": row["deadline_date"],
                "feasibility_status": row["feasibility_status"],
                "total_available_hours": row["total_available_hours"],
                "total_required_hours": row["total_required_hours"],
                "tradeoff_notes": row["tradeoff_notes"],
                "roadmap": row["roadmap_json"],
                "daily_tasks": row["daily_tasks_json"],
            }
        }


@mentor_api.post("/mentor/planner/generate")
def post_generate_study_plan():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        plan = generate_exam_aware_plan(
            conn,
            learner_id=learner_id,
            start_date_str=payload.get("start_date"),
            deadline_str=payload.get("deadline_date"),
        )
        return {"data": plan}, 201


@mentor_api.patch("/mentor/planner/<plan_id>/task")
def patch_daily_task_status(plan_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    block_id = str(payload.get("block_id", "")).strip()
    status = str(payload.get("status", "")).strip()
    if status not in {"completed", "partially_completed", "postponed", "skipped", "pending"}:
        raise BadRequest("Invalid task status.")
    with _engine().begin() as conn:
        row = conn.execute(select(db.study_plans).where(db.study_plans.c.id == plan_id, db.study_plans.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Study plan not found.")
        days = [dict(d) for d in (row["daily_tasks_json"] or [])]
        for d in days:
            for t in d.get("tasks", []):
                if t.get("block_id") == block_id:
                    t["status"] = status
        conn.execute(db.study_plans.update().where(db.study_plans.c.id == plan_id).values(daily_tasks_json=days))
        return {"data": {"plan_id": plan_id, "block_id": block_id, "status": status, "daily_tasks": days}}


@mentor_api.post("/mentor/planner/<plan_id>/reschedule")
def post_reschedule_plan(plan_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    missed_dates = [str(d) for d in (payload.get("missed_dates") or [])]
    with _engine().begin() as conn:
        row = conn.execute(select(db.study_plans).where(db.study_plans.c.id == plan_id, db.study_plans.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Study plan not found.")
        res = reschedule_missed_tasks(dict(row), missed_dates=missed_dates)
        conn.execute(db.study_plans.update().where(db.study_plans.c.id == plan_id).values(daily_tasks_json=res["daily_tasks"]))
        return {"data": res}


@mentor_api.get("/mentor/coding/<learner_id>")
def list_coding_logs(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        rows = [dict(r) for r in conn.execute(select(db.coding_practice_logs).where(db.coding_practice_logs.c.learner_id == learner_id).order_by(db.coding_practice_logs.c.created_at.desc())).mappings()]
        return {
            "data": {
                "logs": rows,
                "independent_count": sum(1 for r in rows if r["solve_mode"] == "independent"),
                "assisted_count": sum(1 for r in rows if r["solve_mode"] in {"with_hints", "ai_assisted", "viewed_solution", "tutorial"}),
                "isolation_notice": "AI-assisted and tutorial completions never count as independently verified coding proficiency.",
            }
        }


@mentor_api.post("/mentor/coding/<learner_id>")
def log_coding_practice(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    solve_mode = str(payload.get("solve_mode", "independent")).strip()
    if solve_mode not in {"independent", "with_hints", "ai_assisted", "viewed_solution", "tutorial"}:
        raise BadRequest("Invalid solve_mode.")
    title = str(payload.get("title", "")).strip()
    if not title:
        raise BadRequest("title is required.")
    lid = f"COD-{uuid.uuid4().hex[:10]}"
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        conn.execute(
            db.coding_practice_logs.insert().values(
                id=lid,
                learner_id=learner_id,
                problem_id=str(payload.get("problem_id", "CUSTOM"))[:40],
                title=title[:140],
                topic=str(payload.get("topic", "DSA"))[:80],
                difficulty=str(payload.get("difficulty", "intermediate"))[:30],
                language=str(payload.get("language", "cpp"))[:30],
                solve_mode=solve_mode,
                pattern=str(payload.get("pattern", "general"))[:60],
                time_minutes=max(1, int(payload.get("time_minutes", 20))),
                mistakes_note=str(payload.get("mistakes_note", ""))[:500] or None,
                saved_for_revision=bool(payload.get("saved_for_revision", False)),
            )
        )
    return list_coding_logs(learner_id), 201


@mentor_api.get("/mentor/revision-queue/<learner_id>")
def get_revision_queue(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        return {"data": build_spaced_revision_queue(conn, learner_id=learner_id)}


@mentor_api.get("/mentor/projects/<learner_id>")
def list_studio_projects(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        rows = [dict(r) for r in conn.execute(select(db.project_studio_items).where(db.project_studio_items.c.learner_id == learner_id).order_by(db.project_studio_items.c.created_at.desc())).mappings()]
        return {"data": rows}


@mentor_api.post("/mentor/projects/<learner_id>")
def create_studio_project(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    if not title:
        raise BadRequest("title is required.")
    pid = f"PRJ-{uuid.uuid4().hex[:10]}"
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        conn.execute(
            db.project_studio_items.insert().values(
                id=pid,
                learner_id=learner_id,
                title=title[:140],
                domain=str(payload.get("domain", "Full-Stack"))[:60],
                problem_statement=str(payload.get("problem_statement", ""))[:1000] or None,
                tech_stack_json=list(payload.get("tech_stack") or []),
                architecture_notes=str(payload.get("architecture_notes", ""))[:1500] or None,
                milestones_json=list(payload.get("milestones") or [{"title": "MVP & Tests", "done": False}]),
                github_url=str(payload.get("github_url", ""))[:300] or None,
                testing_checklist_done=bool(payload.get("testing_checklist_done", False)),
                security_checklist_done=bool(payload.get("security_checklist_done", False)),
                readme_checklist_done=bool(payload.get("readme_checklist_done", False)),
                deployment_status=str(payload.get("deployment_status", "planning"))[:40],
            )
        )
    return list_studio_projects(learner_id), 201


@mentor_api.patch("/mentor/projects/<learner_id>/<project_id>")
def update_studio_project(learner_id: str, project_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    with _engine().begin() as conn:
        row = conn.execute(select(db.project_studio_items).where(db.project_studio_items.c.id == project_id, db.project_studio_items.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            raise NotFound("Project not found.")
        updates = {}
        for k in ("milestones_json", "testing_checklist_done", "security_checklist_done", "readme_checklist_done", "deployment_status", "github_url"):
            if k in payload:
                updates[k] = payload[k]
        if updates:
            conn.execute(db.project_studio_items.update().where(db.project_studio_items.c.id == project_id).values(**updates))
    return list_studio_projects(learner_id)


@mentor_api.get("/mentor/reviews/<learner_id>")
def get_progress_reviews(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        return {"data": generate_progress_reviews(conn, learner_id=learner_id)}


@mentor_api.post("/mentor/chat")
def post_mentor_chat():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    specialist_mode = str(payload.get("specialist_mode", "placement_prep")).strip()
    message = str(payload.get("message", "")).strip()
    if not message:
        raise BadRequest("message is required.")
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        return {"data": generate_mentor_reply(conn, learner_id=learner_id, specialist_mode=specialist_mode, message=message)}


@mentor_api.get("/mentor/memory/<learner_id>")
def list_mentor_memory(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        rows = [dict(r) for r in conn.execute(select(db.mentor_memory_notes).where(db.mentor_memory_notes.c.learner_id == learner_id).order_by(db.mentor_memory_notes.c.created_at.desc())).mappings()]
        return {"data": rows}


@mentor_api.post("/mentor/memory/<learner_id>")
def add_mentor_memory(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    note_text = str(payload.get("note_text", "")).strip()
    if not note_text:
        raise BadRequest("note_text is required.")
    nid = f"MEM-{uuid.uuid4().hex[:10]}"
    with _engine().begin() as conn:
        _require_learner(conn, learner_id)
        conn.execute(
            db.mentor_memory_notes.insert().values(
                id=nid,
                learner_id=learner_id,
                specialist_mode=str(payload.get("specialist_mode", "placement_prep"))[:40],
                note_text=note_text[:500],
                pinned=bool(payload.get("pinned", True)),
            )
        )
    return list_mentor_memory(learner_id), 201


@mentor_api.delete("/mentor/memory/<learner_id>/<note_id>")
def delete_mentor_memory(learner_id: str, note_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        conn.execute(db.mentor_memory_notes.delete().where(db.mentor_memory_notes.c.id == note_id, db.mentor_memory_notes.c.learner_id == learner_id))
    return {"data": {"deleted": True, "note_id": note_id}}


@mentor_api.get("/mentor/export/<learner_id>")
def export_mentor_summary(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_learner(conn, learner_id)
        reviews = generate_progress_reviews(conn, learner_id=learner_id)
        courses = [dict(r) for r in conn.execute(select(db.external_courses).where(db.external_courses.c.learner_id == learner_id)).mappings()]
        projects = [dict(r) for r in conn.execute(select(db.project_studio_items).where(db.project_studio_items.c.learner_id == learner_id)).mappings()]
        return {"data": {"learner_id": learner_id, "reviews": reviews, "courses_count": len(courses), "projects_count": len(projects)}}
