"""REST API endpoints for skill gap analysis, career matching, and personalized learning roadmaps."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.algorithms.knowledge_graph import PrerequisiteCycleError, SkillKnowledgeGraph
from backend.algorithms.roadmap_optimizer import generate_personalized_roadmap
from backend.algorithms.skill_gap_engine import analyze_role_skill_gap, rank_roles_by_readiness
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.rag_context import build_roadmap_rag_context
from backend.services.resource_recommender import build_resource_index

roadmaps_api = Blueprint("roadmaps", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_ROADMAP_RE = re.compile(r"RMAP-[0-9a-f]{12}")
_ALLOWED_LANGUAGES = {"en", "kn"}
_SORT_OPTIONS = {"confirmed_readiness", "fewest_remaining", "lowest_effort", "interest_match"}


def _engine():
    return current_app.extensions["database"]


def _validate_learner_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _validate_role_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _ROLE_RE.fullmatch(raw):
        raise BadRequest("Invalid role_id format; expected J followed by 2 digits.")
    return raw


def _validate_skill_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _SKILL_RE.fullmatch(raw):
        raise BadRequest("Invalid skill_id format; expected S followed by 2 digits.")
    return raw


def _validate_roadmap_id(raw: str) -> str:
    if not _ROADMAP_RE.fullmatch(raw):
        raise BadRequest("Invalid roadmap ID.")
    return raw


def _validate_language(raw: Any) -> str:
    if raw is None or raw == "":
        return "en"
    if not isinstance(raw, str) or raw not in _ALLOWED_LANGUAGES:
        raise BadRequest("Unsupported language; allowed values are 'en' or 'kn'.")
    return raw


def _get_mock_learner(conn, learner_id: str) -> dict[str, Any]:
    row = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock, db.learners.c.profile)
        .where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Learner not found.")
    return dict(row)


def _authorize_roadmap(conn, roadmap_id: str, learner_id: str | None) -> dict[str, Any]:
    row = conn.execute(
        select(db.roadmaps, db.learners.c.is_mock, db.learners.c.profile)
        .select_from(db.roadmaps.join(db.learners, db.roadmaps.c.learner_id == db.learners.c.id))
        .where(db.roadmaps.c.id == roadmap_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Roadmap not found.")
    if not learner_id or not _LEARNER_RE.fullmatch(learner_id) or row["learner_id"] != learner_id:
        raise Forbidden("Access restricted to the owning synthetic demo learner.")
    enforce_learner_ownership(row["learner_id"])
    return dict(row)


def _load_graph_and_catalog(conn):
    skills = [dict(r) for r in conn.execute(
        select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases).order_by(db.skills.c.id)
    ).mappings()]
    skills_by_id = {s["id"]: s for s in skills}
    edges = [
        (r["skill_id"], r["requires"])
        for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()
    ]
    graph = SkillKnowledgeGraph(skills_by_id, edges)

    roles = [dict(r) for r in conn.execute(
        select(db.roles.c.id, db.roles.c.title, db.roles.c.description).order_by(db.roles.c.id)
    ).mappings()]
    reqs_by_role: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(
        select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level, db.skills.c.name)
        .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
        .order_by(db.requirements.c.role_id, db.requirements.c.skill_id)
    ).mappings():
        reqs_by_role.setdefault(r["role_id"], []).append(dict(r))

    org_resources = [dict(r) for r in conn.execute(select(db.resources).order_by(db.resources.c.id)).mappings()]
    resource_index = build_resource_index(org_resources)
    return skills_by_id, graph, roles, reqs_by_role, resource_index


def _load_learner_evidence_state(conn, learner_id: str):
    demonstrated = {
        r["skill_id"]: dict(r)
        for r in conn.execute(
            select(
                db.learner_skills.c.skill_id,
                db.learner_skills.c.estimated_level,
                db.learner_skills.c.confidence,
                db.learner_skills.c.evidence_count,
                db.learner_skills.c.explanation,
            ).where(db.learner_skills.c.learner_id == learner_id)
        ).mappings()
    }

    # Check if a skill only has limited-confidence fallback evaluations (provisional)
    provisional_only: set[str] = set()
    eval_statuses_by_skill: dict[str, set[str]] = {}
    for r in conn.execute(
        select(db.assignments.c.skill_id, db.feedback.c.rubric)
        .select_from(
            db.attempts.join(db.sessions, db.attempts.c.session_id == db.sessions.c.id)
            .join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id)
            .join(db.feedback, db.feedback.c.attempt_id == db.attempts.c.id)
        )
        .where(db.sessions.c.learner_id == learner_id)
    ).mappings():
        status = (r["rubric"] or {}).get("review_status", "evaluated")
        eval_statuses_by_skill.setdefault(r["skill_id"], set()).add(status)

    for sid, statuses in eval_statuses_by_skill.items():
        if statuses and statuses.issubset({"limited_confidence_fallback", "pending_ai_review_fallback"}):
            provisional_only.add(sid)

    latest_resume_id = conn.execute(
        select(db.resumes.c.id)
        .where(db.resumes.c.learner_id == learner_id)
        .order_by(db.resumes.c.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    resume_claimed: set[str] = set()
    if latest_resume_id:
        resume_claimed = set(
            conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == latest_resume_id))
        )

    return demonstrated, provisional_only, resume_claimed


def _parse_skill_weights(raw: Any) -> dict[str, float] | None:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise BadRequest("skill_weights must be a JSON object.")
    out: dict[str, float] = {}
    for k, v in raw.items():
        if not isinstance(k, str) or not _SKILL_RE.fullmatch(k):
            raise BadRequest(f"Invalid skill ID '{k}' in skill_weights.")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0 or v > 100:
            raise BadRequest(f"Weight for '{k}' must be a positive number <= 100.")
        out[k] = float(v)
    return out


def _record_readiness_history(conn, *, learner_id: str, role_id: str, gap_report: dict[str, Any], trigger_event: str):
    conn.execute(
        db.readiness_history.insert().values(
            id=f"RH-{uuid.uuid4().hex[:12]}",
            learner_id=learner_id,
            role_id=role_id,
            confirmed_readiness=gap_report["confirmed_readiness"],
            provisional_readiness=gap_report["provisional_readiness"],
            evidence_completeness=gap_report["evidence_completeness_pct"],
            requirements_satisfied=gap_report["requirements_satisfied"],
            total_requirements=gap_report["total_requirements"],
            trigger_event=trigger_event,
            details={"provisional_skills": gap_report["provisional_skills"]},
        )
    )


@roadmaps_api.post("/skill-gap/analyze")
def analyze_skill_gap():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = _validate_learner_id(payload.get("learner_id"))
    raw_role = payload.get("role_id")
    language = _validate_language(payload.get("language"))
    skill_weights = _parse_skill_weights(payload.get("skill_weights"))

    with _engine().begin() as conn:
        learner = _get_mock_learner(conn, learner_id)
        role_id = _validate_role_id(raw_role) if raw_role else learner.get("target_role")
        if not role_id:
            raise BadRequest("role_id is required when learner has no default target_role.")

        try:
            _, graph, roles, reqs_by_role, _ = _load_graph_and_catalog(conn)
        except PrerequisiteCycleError as exc:
            return {"error": {"code": 422, "message": exc.message}}, 422

        roles_by_id = {r["id"]: r for r in roles}
        if role_id not in roles_by_id:
            raise NotFound("Job role not found.")

        demonstrated, provisional_only, resume_claimed = _load_learner_evidence_state(conn, learner_id)
        gap_report = analyze_role_skill_gap(
            role=roles_by_id[role_id],
            required_skills=reqs_by_role.get(role_id, []),
            demonstrated_profiles=demonstrated,
            provisional_only_skills=provisional_only,
            resume_claimed_skills=resume_claimed,
            graph=graph,
            skill_weights=skill_weights,
            language=language,
        )
        _record_readiness_history(conn, learner_id=learner_id, role_id=role_id, gap_report=gap_report, trigger_event="gap_analysis")

        return {
            "data": {
                "learner_id": learner_id,
                **gap_report,
                "dashboard": {
                    "radar_series": [
                        {"skill_id": s["skill_id"], "name": s["name"], "current": s["demonstrated_level"], "required": s["required_level"]}
                        for s in gap_report["skills"]
                    ],
                    "gap_bars": [
                        {"skill_id": s["skill_id"], "name": s["name"], "gap": s["skill_gap"], "status": s["status"]}
                        for s in gap_report["skills"]
                    ],
                },
            }
        }


@roadmaps_api.get("/learners/<learner_id>/role-matches")
def get_learner_role_matches(learner_id: str):
    _validate_learner_id(learner_id)
    sort_by = request.args.get("sort_by", "confirmed_readiness")
    if sort_by not in _SORT_OPTIONS:
        raise BadRequest(f"Invalid sort_by; allowed: {sorted(_SORT_OPTIONS)}.")
    language = _validate_language(request.args.get("language"))

    with _engine().connect() as conn:
        learner = _get_mock_learner(conn, learner_id)
        _, graph, roles, reqs_by_role, _ = _load_graph_and_catalog(conn)
        demonstrated, provisional_only, resume_claimed = _load_learner_evidence_state(conn, learner_id)
        ranked = rank_roles_by_readiness(
            roles=roles,
            requirements_by_role=reqs_by_role,
            demonstrated_profiles=demonstrated,
            provisional_only_skills=provisional_only,
            resume_claimed_skills=resume_claimed,
            graph=graph,
            learner_target_role=learner.get("target_role"),
            sort_by=sort_by,
            language=language,
        )
        return {"data": {"learner_id": learner_id, "sort_by": sort_by, "role_matches": ranked}}


@roadmaps_api.get("/skills/<skill_id>/prerequisites")
def get_skill_prerequisites_graph(skill_id: str):
    _validate_skill_id(skill_id)
    with _engine().connect() as conn:
        skills_by_id, graph, _, _, _ = _load_graph_and_catalog(conn)
        if skill_id not in skills_by_id:
            raise NotFound("Skill not found.")
        return {"data": graph.export_skill_subgraph(skill_id)}


@roadmaps_api.post("/roadmaps/generate")
def generate_roadmap():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = _validate_learner_id(payload.get("learner_id"))
    raw_role = payload.get("role_id")
    language = _validate_language(payload.get("language"))
    skill_weights = _parse_skill_weights(payload.get("skill_weights"))

    with _engine().begin() as conn:
        learner = _get_mock_learner(conn, learner_id)
        profile = learner.get("profile") or {}
        role_id = _validate_role_id(raw_role) if raw_role else learner.get("target_role")
        if not role_id:
            raise BadRequest("role_id is required.")

        raw_hours = payload.get("weekly_hours", profile.get("weekly_hours_available", 6))
        if isinstance(raw_hours, bool) or not isinstance(raw_hours, int) or not (1 <= raw_hours <= 60):
            raise BadRequest("weekly_hours must be an integer between 1 and 60.")

        skills_by_id, graph, roles, reqs_by_role, resource_index = _load_graph_and_catalog(conn)
        roles_by_id = {r["id"]: r for r in roles}
        if role_id not in roles_by_id:
            raise NotFound("Job role not found.")

        demonstrated, provisional_only, resume_claimed = _load_learner_evidence_state(conn, learner_id)
        gap_report = analyze_role_skill_gap(
            role=roles_by_id[role_id],
            required_skills=reqs_by_role.get(role_id, []),
            demonstrated_profiles=demonstrated,
            provisional_only_skills=provisional_only,
            resume_claimed_skills=resume_claimed,
            graph=graph,
            skill_weights=skill_weights,
            language=language,
        )

        plan = generate_personalized_roadmap(
            gap_report=gap_report,
            graph=graph,
            skills_by_id=skills_by_id,
            resource_index=resource_index,
            weekly_hours=raw_hours,
            preferred_language=language,
            connectivity=str(profile.get("connectivity", "stable")),
            device=str(profile.get("device", "laptop")),
        )

        prev_count = conn.execute(
            select(db.roadmaps.c.version).where(db.roadmaps.c.learner_id == learner_id).order_by(db.roadmaps.c.version.desc()).limit(1)
        ).scalar_one_or_none() or 0

        roadmap_id = f"RMAP-{uuid.uuid4().hex[:12]}"
        readiness_snapshot = {
            "confirmed_readiness": gap_report["confirmed_readiness"],
            "provisional_readiness": gap_report["provisional_readiness"],
            "evidence_completeness_pct": gap_report["evidence_completeness_pct"],
            "requirements_satisfied": gap_report["requirements_satisfied"],
            "total_requirements": gap_report["total_requirements"],
        }
        conn.execute(
            db.roadmaps.insert().values(
                id=roadmap_id,
                learner_id=learner_id,
                role_id=role_id,
                version=prev_count + 1,
                weekly_hours=raw_hours,
                language=language,
                status="active",
                parent_roadmap_id=None,
                readiness_snapshot=readiness_snapshot,
                skill_dependencies=plan["ordered_skills"],
                weeks=plan["weeks"],
            )
        )
        _record_readiness_history(conn, learner_id=learner_id, role_id=role_id, gap_report=gap_report, trigger_event="roadmap_generated")

        return {
            "data": {
                "roadmap_id": roadmap_id,
                "learner_id": learner_id,
                "role_id": role_id,
                "version": prev_count + 1,
                "weekly_hours": raw_hours,
                "language": language,
                "readiness_snapshot": readiness_snapshot,
                "gap_summary": gap_report,
                **plan,
                "rag_context": build_roadmap_rag_context(conn, learner_id=learner_id, roadmap_id=roadmap_id, gap_report=gap_report),
            }
        }, 201


@roadmaps_api.get("/roadmaps/<roadmap_id>")
def get_roadmap(roadmap_id: str):
    _validate_roadmap_id(roadmap_id)
    learner_id = request.args.get("learner_id")
    with _engine().connect() as conn:
        row = _authorize_roadmap(conn, roadmap_id, learner_id)
        progress_rows = [
            dict(r)
            for r in conn.execute(
                select(db.roadmap_progress.c.activity_id, db.roadmap_progress.c.skill_id, db.roadmap_progress.c.status, db.roadmap_progress.c.completed_at)
                .where(db.roadmap_progress.c.roadmap_id == roadmap_id)
            ).mappings()
        ]
        created_at = row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"])
        return {
            "data": {
                "roadmap_id": row["id"],
                "learner_id": row["learner_id"],
                "role_id": row["role_id"],
                "version": row["version"],
                "weekly_hours": row["weekly_hours"],
                "language": row["language"],
                "status": row["status"],
                "parent_roadmap_id": row["parent_roadmap_id"],
                "readiness_snapshot": row["readiness_snapshot"],
                "ordered_skills": row["skill_dependencies"],
                "weeks": row["weeks"],
                "progress": [
                    {**p, "completed_at": p["completed_at"].isoformat() if p["completed_at"] else None}
                    for p in progress_rows
                ],
                "created_at": created_at,
            }
        }


@roadmaps_api.get("/learners/<learner_id>/roadmaps")
def list_learner_roadmaps(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        rows = [
            {
                **dict(r),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(
                    db.roadmaps.c.id.label("roadmap_id"),
                    db.roadmaps.c.role_id,
                    db.roadmaps.c.version,
                    db.roadmaps.c.weekly_hours,
                    db.roadmaps.c.language,
                    db.roadmaps.c.status,
                    db.roadmaps.c.readiness_snapshot,
                    db.roadmaps.c.created_at,
                )
                .where(db.roadmaps.c.learner_id == learner_id)
                .order_by(db.roadmaps.c.version.desc(), db.roadmaps.c.created_at.desc())
                .limit(50)
            ).mappings()
        ]
        return {"data": rows}


@roadmaps_api.patch("/roadmaps/<roadmap_id>/progress")
def update_roadmap_progress(roadmap_id: str):
    _validate_roadmap_id(roadmap_id)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = payload.get("learner_id")
    activity_id = payload.get("activity_id")
    status = payload.get("status")
    resource_id = payload.get("resource_id")

    if not isinstance(activity_id, str) or not activity_id.strip():
        raise BadRequest("activity_id is required.")
    if status not in {"started", "completed"}:
        raise BadRequest("status must be 'started' or 'completed'.")

    with _engine().begin() as conn:
        row = _authorize_roadmap(conn, roadmap_id, learner_id)

        # Locate activity inside roadmap weeks to validate it exists and get skill_id
        found_skill_id = None
        weeks = list(row["weeks"] or [])
        for w in weeks:
            for act in w.get("activities", []):
                if act.get("activity_id") == activity_id:
                    found_skill_id = act.get("skill_id")
                    act["status"] = status
                    break
            if found_skill_id:
                break

        if not found_skill_id:
            raise NotFound("Activity ID not found in this roadmap.")

        existing = conn.execute(
            select(db.roadmap_progress).where(
                db.roadmap_progress.c.roadmap_id == roadmap_id,
                db.roadmap_progress.c.activity_id == activity_id,
            )
        ).mappings().first()

        now = datetime.now(timezone.utc)
        if existing:
            conn.execute(
                db.roadmap_progress.update()
                .where(db.roadmap_progress.c.id == existing["id"])
                .values(status=status, completed_at=now if status == "completed" else None)
            )
        else:
            conn.execute(
                db.roadmap_progress.insert().values(
                    id=f"RP-{uuid.uuid4().hex[:12]}",
                    roadmap_id=roadmap_id,
                    learner_id=row["learner_id"],
                    activity_id=activity_id,
                    skill_id=found_skill_id,
                    resource_id=str(resource_id) if resource_id else None,
                    status=status,
                    completed_at=now if status == "completed" else None,
                )
            )

        conn.execute(db.roadmaps.update().where(db.roadmaps.c.id == roadmap_id).values(weeks=weeks))
        return {
            "data": {
                "roadmap_id": roadmap_id,
                "activity_id": activity_id,
                "skill_id": found_skill_id,
                "status": status,
                "note": "Activity progress recorded. Completing a learning activity does not alter demonstrated skill proficiency without assessment.",
            }
        }


@roadmaps_api.post("/roadmaps/<roadmap_id>/recalculate")
def recalculate_roadmap(roadmap_id: str):
    _validate_roadmap_id(roadmap_id)
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = payload.get("learner_id") or request.args.get("learner_id")

    with _engine().begin() as conn:
        old = _authorize_roadmap(conn, roadmap_id, learner_id)
        profile = old.get("profile") or {}
        role_id = _validate_role_id(payload["role_id"]) if payload.get("role_id") else old["role_id"]
        language = _validate_language(payload["language"]) if payload.get("language") else old["language"]
        weekly_hours = payload.get("weekly_hours", old["weekly_hours"])
        if isinstance(weekly_hours, bool) or not isinstance(weekly_hours, int) or not (1 <= weekly_hours <= 60):
            raise BadRequest("weekly_hours must be an integer between 1 and 60.")

        skills_by_id, graph, roles, reqs_by_role, resource_index = _load_graph_and_catalog(conn)
        roles_by_id = {r["id"]: r for r in roles}
        if role_id not in roles_by_id:
            raise NotFound("Job role not found.")

        demonstrated, provisional_only, resume_claimed = _load_learner_evidence_state(conn, old["learner_id"])
        gap_report = analyze_role_skill_gap(
            role=roles_by_id[role_id],
            required_skills=reqs_by_role.get(role_id, []),
            demonstrated_profiles=demonstrated,
            provisional_only_skills=provisional_only,
            resume_claimed_skills=resume_claimed,
            graph=graph,
            language=language,
        )

        completed_ids = set(
            conn.scalars(
                select(db.roadmap_progress.c.activity_id)
                .where(db.roadmap_progress.c.roadmap_id == roadmap_id, db.roadmap_progress.c.status == "completed")
            )
        )

        plan = generate_personalized_roadmap(
            gap_report=gap_report,
            graph=graph,
            skills_by_id=skills_by_id,
            resource_index=resource_index,
            weekly_hours=weekly_hours,
            preferred_language=language,
            connectivity=str(profile.get("connectivity", "stable")),
            device=str(profile.get("device", "laptop")),
            completed_activity_ids=completed_ids,
        )

        conn.execute(db.roadmaps.update().where(db.roadmaps.c.id == roadmap_id).values(status="superseded"))
        new_id = f"RMAP-{uuid.uuid4().hex[:12]}"
        new_version = int(old["version"]) + 1
        readiness_snapshot = {
            "confirmed_readiness": gap_report["confirmed_readiness"],
            "provisional_readiness": gap_report["provisional_readiness"],
            "evidence_completeness_pct": gap_report["evidence_completeness_pct"],
            "requirements_satisfied": gap_report["requirements_satisfied"],
            "total_requirements": gap_report["total_requirements"],
        }
        conn.execute(
            db.roadmaps.insert().values(
                id=new_id,
                learner_id=old["learner_id"],
                role_id=role_id,
                version=new_version,
                weekly_hours=weekly_hours,
                language=language,
                status="active",
                parent_roadmap_id=roadmap_id,
                readiness_snapshot=readiness_snapshot,
                skill_dependencies=plan["ordered_skills"],
                weeks=plan["weeks"],
            )
        )
        _record_readiness_history(conn, learner_id=old["learner_id"], role_id=role_id, gap_report=gap_report, trigger_event="roadmap_recalculated")

        return {
            "data": {
                "roadmap_id": new_id,
                "parent_roadmap_id": roadmap_id,
                "learner_id": old["learner_id"],
                "role_id": role_id,
                "version": new_version,
                "weekly_hours": weekly_hours,
                "language": language,
                "readiness_snapshot": readiness_snapshot,
                "gap_summary": gap_report,
                **plan,
            }
        }


@roadmaps_api.get("/learners/<learner_id>/readiness-history")
def get_readiness_history(learner_id: str):
    _validate_learner_id(learner_id)
    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        rows = [
            {
                **dict(r),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(
                    db.readiness_history.c.id,
                    db.readiness_history.c.role_id,
                    db.readiness_history.c.confirmed_readiness,
                    db.readiness_history.c.provisional_readiness,
                    db.readiness_history.c.evidence_completeness,
                    db.readiness_history.c.requirements_satisfied,
                    db.readiness_history.c.total_requirements,
                    db.readiness_history.c.trigger_event,
                    db.readiness_history.c.details,
                    db.readiness_history.c.created_at,
                )
                .where(db.readiness_history.c.learner_id == learner_id)
                .order_by(db.readiness_history.c.created_at.desc(), db.readiness_history.c.id)
                .limit(50)
            ).mappings()
        ]
        return {"data": {"learner_id": learner_id, "history": rows}}
