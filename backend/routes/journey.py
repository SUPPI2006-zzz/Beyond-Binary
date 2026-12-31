"""Unified Learner Journey (13 tracks, Virtual Labs, Adaptive Weekly Planner, Checkpoints) & Strictly Isolated Engagement."""
from __future__ import annotations

import heapq
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.algorithms.proof_graph import build_proof_graph
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.routes.onboarding import LEARNING_PATHS
from backend.services.games_engine import evaluate_game_submission, list_games_for_learner
from backend.services.learning_catalog import (
    LearningResourceIndex,
    PATH_TITLE_BY_ID,
    PHASE3_CURRICULUM_MODULES,
    build_adaptive_weekly_planner,
    evaluate_virtual_lab_submission,
)

journey_api = Blueprint("journey", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_DEFAULT_MODULES = PHASE3_CURRICULUM_MODULES
_CATALOG_BY_ID: dict[str, dict[str, Any]] = {m["id"]: m for m in PHASE3_CURRICULUM_MODULES}
_RESOURCE_INDEX = LearningResourceIndex(PHASE3_CURRICULUM_MODULES)


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _ensure_default_modules(conn) -> None:
    """Idempotently seed all 13 learning-path curriculum modules & virtual labs without clobbering existing rows."""
    existing_ids = set(conn.scalars(select(db.learning_modules.c.id)))
    for mod in PHASE3_CURRICULUM_MODULES:
        if mod["id"] not in existing_ids:
            conn.execute(
                db.learning_modules.insert().values(
                    id=mod["id"],
                    track_id=mod["track_id"],
                    skill_id=mod["skill_id"],
                    title=mod["title"],
                    module_type=mod["module_type"],
                    language=mod.get("language", "en"),
                    content_json=mod["content_json"],
                    estimated_minutes=mod["estimated_minutes"],
                )
            )


def _enrich_module_row(row: dict[str, Any]) -> dict[str, Any]:
    cat = _CATALOG_BY_ID.get(row["id"])
    merged_content = dict(row.get("content_json") or {})
    if cat:
        cat_content = cat.get("content_json") or {}
        for k, v in cat_content.items():
            if k not in merged_content or merged_content[k] is None:
                merged_content[k] = v
        # Ensure virtual lab specs and rich objectives from catalog are always available
        for key in ("objectives", "real_world_example", "practice_question", "mini_project", "lab_spec", "level"):
            if key in cat_content and cat_content[key] is not None:
                merged_content[key] = cat_content[key]
    level = merged_content.get("level") or (cat.get("level") if cat else "beginner")
    return {
        **row,
        "module_id": row["id"],
        "track_name": PATH_TITLE_BY_ID.get(row["track_id"], row["track_id"]),
        "level": level,
        "content_json": merged_content,
        "content": merged_content,
    }


def _league_for_xp(xp: int) -> str:
    if xp >= 1000:
        return "platinum"
    if xp >= 500:
        return "gold"
    if xp >= 200:
        return "silver"
    return "bronze"


def _social_preference_for_learner(conn, learner_id: str) -> dict[str, bool]:
    pref_row = conn.execute(
        select(db.admin_audit_logs.c.context_json)
        .where(
            db.admin_audit_logs.c.actor_id == learner_id,
            db.admin_audit_logs.c.action == "engagement_preferences",
        )
        .order_by(db.admin_audit_logs.c.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if isinstance(pref_row, dict):
        return {
            "social_features_enabled": bool(pref_row.get("social_features_enabled", True)),
            "opt_in_leaderboard": bool(pref_row.get("opt_in_leaderboard", False)),
        }
    eng = conn.execute(
        select(db.learner_engagement.c.opt_in_leaderboard).where(db.learner_engagement.c.learner_id == learner_id)
    ).scalar_one_or_none()
    return {
        "social_features_enabled": True,
        "opt_in_leaderboard": bool(eng) if eng is not None else False,
    }


def _compute_badges(
    *,
    xp: int,
    streak: int,
    completed_modules: int,
    labs_completed: int,
    community_posts_count: int,
) -> list[dict[str, Any]]:
    return [
        {
            "id": "first_spark",
            "title": "First Spark",
            "description": "Started consistent learning check-ins.",
            "earned": xp >= 15 or completed_modules >= 1,
        },
        {
            "id": "lab_explorer",
            "title": "Virtual Lab Explorer",
            "description": "Completed at least 1 domain virtual laboratory.",
            "earned": labs_completed >= 1,
        },
        {
            "id": "week_warrior",
            "title": "3-Day Focus Streak",
            "description": "Maintained 3 consecutive days of active study.",
            "earned": streak >= 3,
        },
        {
            "id": "verified_contributor",
            "title": "Community Mentor",
            "description": "Shared an opt-in proof or study reflection.",
            "earned": community_posts_count >= 1,
        },
    ]


@journey_api.get("/journey/games")
def get_educational_games():
    """Return all 14 educational games prioritized against learner skill gaps."""
    learner_id = request.args.get("learner_id")
    difficulty = str(request.args.get("difficulty", "all")).strip().lower()
    raw_seed = request.args.get("variant_seed")
    variant_seed = int(raw_seed) if raw_seed is not None and str(raw_seed).strip().lstrip("-").isdigit() else None
    gaps: set[str] = set()
    if learner_id:
        _validate_learner(learner_id)
        with _engine().connect() as conn:
            learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
            if learner:
                pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=learner["target_role"])
                gaps = {b["skill_id"] for b in pg["blockers"]} | set(pg["summary"].get("unverified_claim_ids") or [])
    return {
        "data": list_games_for_learner(gaps, difficulty=difficulty, variant_seed=variant_seed),
        "meta": {"evidence_isolation_notice": "Educational games build practice fluency & XP only — never verified credentials."},
    }


@journey_api.get("/journey/games/history/<learner_id>")
def get_game_history(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        rows = [
            {
                "id": r["id"],
                "game_id": r["target_id"],
                "details": r["context_json"] or {},
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.admin_audit_logs)
                .where(
                    db.admin_audit_logs.c.actor_id == learner_id,
                    db.admin_audit_logs.c.action == "GAME_ROUND_SUBMITTED",
                )
                .order_by(db.admin_audit_logs.c.created_at.desc())
                .limit(50)
            ).mappings()
        ]
        return {"data": rows}


@journey_api.delete("/journey/games/history/<learner_id>")
def reset_game_history(learner_id: str):
    _validate_learner(learner_id)
    game_id = request.args.get("game_id")
    with _engine().begin() as conn:
        q = db.admin_audit_logs.delete().where(
            db.admin_audit_logs.c.actor_id == learner_id,
            db.admin_audit_logs.c.action == "GAME_ROUND_SUBMITTED",
        )
        if game_id:
            q = q.where(db.admin_audit_logs.c.target_id == game_id)
        conn.execute(q)
        return {"data": {"learner_id": learner_id, "game_id": game_id, "reset": True}}


@journey_api.post("/journey/games/<game_id>/submit")
def submit_educational_game(game_id: str):
    """Score a game round deterministically and award isolated practice XP without altering skills."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    round_id = str(payload.get("round_id", "R1")).strip()
    answer = str(payload.get("answer", "")).strip()
    idemp_key = (request.headers.get("X-Idempotency-Key") or "").strip()[:100]

    if idemp_key:
        with _engine().connect() as conn:
            prev = conn.execute(
                select(db.admin_audit_logs)
                .where(
                    db.admin_audit_logs.c.actor_id == learner_id,
                    db.admin_audit_logs.c.action == "IDEMPOTENCY_GAME",
                    db.admin_audit_logs.c.target_id == idemp_key,
                )
            ).mappings().one_or_none()
            if prev is not None:
                return {"data": {**(prev["context_json"] or {}), "idempotent_replay": True}}

    try:
        result = evaluate_game_submission(game_id, round_id=round_id, answer=answer)
    except KeyError as exc:
        raise NotFound(str(exc)) from exc

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        if idemp_key:
            conn.execute(
                db.admin_audit_logs.insert().values(
                    id=f"IDM-{uuid.uuid4().hex[:10]}",
                    actor_id=learner_id,
                    action="IDEMPOTENCY_GAME",
                    target_id=idemp_key,
                    outcome="recorded",
                    correlation_id=uuid.uuid4().hex[:12],
                    context_json=result,
                )
            )
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=f"AUD-{uuid.uuid4().hex[:12]}",
                actor_id=learner_id,
                action="GAME_ROUND_SUBMITTED",
                target_id=game_id,
                outcome="passed" if result["passed"] else "retry",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"round_id": round_id, "passed": result["passed"], "score": result["score"], "xp_awarded": result["xp_awarded"]},
            )
        )
        xp_gain = int(result["xp_awarded"])
        if xp_gain > 0:
            row = conn.execute(select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)).mappings().one_or_none()
            today = datetime.now(timezone.utc).date().isoformat()
            if row is None:
                conn.execute(
                    db.learner_engagement.insert().values(
                        id=f"ENG-{uuid.uuid4().hex[:12]}",
                        learner_id=learner_id,
                        xp=xp_gain,
                        current_streak_days=1,
                        longest_streak_days=1,
                        league=_league_for_xp(xp_gain),
                        last_active_date=today,
                        opt_in_leaderboard=False,
                    )
                )
            else:
                new_xp = int(row["xp"]) + xp_gain
                conn.execute(
                    db.learner_engagement.update()
                    .where(db.learner_engagement.c.id == row["id"])
                    .values(xp=new_xp, league=_league_for_xp(new_xp), last_active_date=today)
                )
        return {"data": result}


@journey_api.get("/journey/experiments")
def get_experiment_labs():
    from backend.services.experiment_labs import list_experiment_labs
    return {"data": list_experiment_labs()}


@journey_api.post("/journey/experiments/<lab_id>/run")
def run_experiment_lab_route(lab_id: str):
    from backend.services.experiment_labs import run_experiment_lab
    payload = request.get_json(silent=True) or {}
    params = payload.get("params") if isinstance(payload.get("params"), dict) else {}
    try:
        res = run_experiment_lab(lab_id, params)
    except KeyError as exc:
        raise NotFound(str(exc)) from exc
    return {"data": res}


@journey_api.post("/journey/experiments/<lab_id>/save")
def save_experiment_lab_route(lab_id: str):
    from backend.services.experiment_labs import run_experiment_lab
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    params = payload.get("params") if isinstance(payload.get("params"), dict) else {}
    try:
        res = run_experiment_lab(lab_id, params)
    except KeyError as exc:
        raise NotFound(str(exc)) from exc
    with _engine().begin() as conn:
        log_id = f"EXP-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=log_id,
                actor_id=learner_id,
                action="EXPERIMENT_SAVED",
                target_id=lab_id,
                outcome="saved",
                correlation_id=uuid.uuid4().hex[:12],
                context_json=res,
            )
        )
        return {"data": {"saved_id": log_id, **res}}, 201


@journey_api.delete("/journey/experiments/<lab_id>/reset")
def reset_experiment_lab_route(lab_id: str):
    from backend.services.experiment_labs import LABS_BY_ID
    if lab_id not in LABS_BY_ID:
        raise NotFound("Experiment lab not found.")
    learner_id = request.args.get("learner_id")
    if learner_id:
        _validate_learner(learner_id)
        with _engine().begin() as conn:
            conn.execute(
                db.admin_audit_logs.delete().where(
                    db.admin_audit_logs.c.actor_id == learner_id,
                    db.admin_audit_logs.c.action == "EXPERIMENT_SAVED",
                    db.admin_audit_logs.c.target_id == lab_id,
                )
            )
    return {"data": {"lab_id": lab_id, "default_params": LABS_BY_ID[lab_id]["default_params"], "reset": True}}


@journey_api.get("/journey/coverage-matrix")
def get_learning_coverage_matrix():
    """Audit all 32 skills & 13 tracks for learning notes, worked examples, labs, resources & checkpoints."""
    with _engine().connect() as conn:
        _ensure_default_modules(conn)
        skills = list(conn.execute(select(db.skills).order_by(db.skills.c.id)).mappings())
        resources = list(conn.execute(select(db.resources)).mappings())
        modules = [_enrich_module_row(dict(r)) for r in conn.execute(select(db.learning_modules)).mappings()]
        res_by_skill: dict[str, int] = {}
        for r in resources:
            res_by_skill[r["skill_id"]] = res_by_skill.get(r["skill_id"], 0) + 1
        mods_by_skill: dict[str, list[dict[str, Any]]] = {}
        for m in modules:
            mods_by_skill.setdefault(m["skill_id"], []).append(m)

        matrix = []
        for s in skills:
            sid = s["id"]
            s_mods = mods_by_skill.get(sid, [])
            has_notes = any(bool(m.get("concept_notes") or m.get("description")) for m in s_mods)
            has_examples = any(bool(m.get("worked_example")) for m in s_mods)
            has_labs = any(bool(m.get("virtual_lab")) for m in s_mods)
            has_checkpoints = any(bool(m.get("checkpoint")) for m in s_mods)
            res_cnt = res_by_skill.get(sid, 0)
            matrix.append({
                "skill_id": sid,
                "skill_name": s["name"],
                "category": s["category"],
                "modules_count": len(s_mods),
                "resources_count": res_cnt,
                "has_learning_notes": has_notes or res_cnt > 0,
                "has_worked_examples": has_examples,
                "has_interactive_labs": has_labs,
                "has_checkpoints": has_checkpoints,
                "coverage_status": "full" if (s_mods and res_cnt > 0) else ("resource_backed" if res_cnt > 0 else "gap"),
            })
        return {
            "data": {
                "skills_total": len(matrix),
                "skills_with_resources": sum(1 for x in matrix if x["resources_count"] > 0),
                "skills_with_interactive_modules": sum(1 for x in matrix if x["modules_count"] > 0),
                "tracks_covered": len({m.get("track_id") or m.get("path_id") or m.get("track_name") for m in PHASE3_CURRICULUM_MODULES}),
                "matrix": matrix,
            }
        }


@journey_api.post("/journey/resources/<resource_id>/report-broken")
def report_broken_resource(resource_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    reason = str(payload.get("reason", "Broken or inaccessible link")).strip()[:500]
    with _engine().begin() as conn:
        res = conn.execute(select(db.resources).where(db.resources.c.id == resource_id)).mappings().one_or_none()
        if res is None:
            raise NotFound("Learning resource not found.")
        rep_id = f"BRK-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=rep_id,
                actor_id=learner_id,
                action="RESOURCE_BROKEN_REPORTED",
                target_id=resource_id,
                outcome="reported",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"reason": reason, "url": res.get("url")},
            )
        )
        return {"data": {"report_id": rep_id, "resource_id": resource_id, "status": "reported", "reason": reason}}, 201


@journey_api.get("/journey/modules")
def list_learning_modules():
    track_id = request.args.get("track_id")
    skill_id = request.args.get("skill_id")
    module_type = request.args.get("module_type")
    level = request.args.get("level")
    query = (request.args.get("q") or "").strip()

    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        stmt = select(db.learning_modules)
        if track_id:
            stmt = stmt.where(db.learning_modules.c.track_id == track_id)
        if skill_id:
            stmt = stmt.where(db.learning_modules.c.skill_id == skill_id)
        if module_type:
            stmt = stmt.where(db.learning_modules.c.module_type == module_type)

        rows = [
            _enrich_module_row(dict(r))
            for r in conn.execute(stmt.order_by(db.learning_modules.c.track_id, db.learning_modules.c.id)).mappings()
        ]

    if level in {"beginner", "intermediate", "advanced"}:
        rows = [r for r in rows if r["level"] == level]

    if query:
        hits = _RESOURCE_INDEX.search(query, limit=30)
        score_by_id = {h["id"]: h.get("relevance_score", 0.0) for h in hits}
        rows = [
            {**r, "relevance_score": score_by_id[r["id"]]}
            for r in rows
            if r["id"] in score_by_id
        ]
        rows.sort(key=lambda r: -float(r.get("relevance_score", 0.0)))

    # Build summary metadata across all 13 official LEARNING_PATHS
    track_meta = []
    for lp in LEARNING_PATHS:
        mods_in_track = [m for m in PHASE3_CURRICULUM_MODULES if m["track_id"] == lp["id"]]
        track_meta.append({
            "track_id": lp["id"],
            "name": lp.get("title") or lp.get("name", lp["id"]),
            "description": lp.get("category", ""),
            "skills": lp["skills"],
            "module_count": len(mods_in_track),
            "lab_count": sum(1 for m in mods_in_track if m["module_type"] == "virtual_lab"),
            "levels": sorted({m["level"] for m in mods_in_track}),
        })

    return {"data": rows, "meta": {"tracks": track_meta, "total_tracks": len(track_meta)}}


@journey_api.get("/journey/<learner_id>/progress")
def get_journey_progress(learner_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        modules = [
            _enrich_module_row(dict(r))
            for r in conn.execute(select(db.learning_modules).order_by(db.learning_modules.c.track_id, db.learning_modules.c.id)).mappings()
        ]
        prog_map = {
            r["module_id"]: dict(r)
            for r in conn.execute(
                select(db.learner_module_progress).where(db.learner_module_progress.c.learner_id == learner_id)
            ).mappings()
        }
        items = []
        last_activity = None
        for m in modules:
            p = prog_map.get(m["id"])
            sub = (p["submission_json"] if p else {}) or {}
            attempts = sub.get("attempts") if isinstance(sub, dict) else []
            item = {
                "module_id": m["id"],
                "track_id": m["track_id"],
                "track_name": m["track_name"],
                "skill_id": m["skill_id"],
                "title": m["title"],
                "module_type": m["module_type"],
                "level": m["level"],
                "estimated_minutes": m["estimated_minutes"],
                "content": m["content_json"],
                "status": p["status"] if p else "not_started",
                "score": p["score"] if p else None,
                "attempts_count": len(attempts) if isinstance(attempts, list) else (1 if p else 0),
                "attempt_history": attempts if isinstance(attempts, list) else [],
                "last_evaluation": sub.get("last_evaluation") if isinstance(sub, dict) else None,
                "completed_at": p["completed_at"].isoformat() if (p and hasattr(p["completed_at"], "isoformat")) else (str(p["completed_at"]) if p and p["completed_at"] else None),
            }
            items.append(item)
            if p and p["completed_at"]:
                if last_activity is None or str(p["completed_at"]) > str(last_activity["timestamp"]):
                    last_activity = {
                        "module_id": m["id"],
                        "title": m["title"],
                        "track_id": m["track_id"],
                        "status": p["status"],
                        "timestamp": item["completed_at"],
                    }

        track_summary = []
        for lp in LEARNING_PATHS:
            t_items = [i for i in items if i["track_id"] == lp["id"]]
            done = sum(1 for i in t_items if i["status"] == "completed")
            track_summary.append({
                "track_id": lp["id"],
                "name": lp.get("title") or lp.get("name", lp["id"]),
                "completed": done,
                "total": len(t_items),
                "pct": round((done / max(1, len(t_items))) * 100.0, 1),
            })

        completed = sum(1 for i in items if i["status"] == "completed")
        return {
            "data": {
                "learner_id": learner_id,
                "completed_count": completed,
                "total_modules": len(items),
                "resume_activity": last_activity,
                "track_summary": track_summary,
                "modules": items,
                "skill_evidence_guardrail": "Completing lessons or virtual labs builds readiness and XP only; verified skill levels require Practical Assessments or adjudicated Project Defence.",
            }
        }


@journey_api.post("/journey/modules/<module_id>/complete")
def complete_learning_module(module_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    action = str(payload.get("action", "complete")).strip().lower()
    if action not in {"complete", "save_draft", "reset"}:
        raise BadRequest("Invalid action; allowed: complete, save_draft, reset.")

    submission = str(payload.get("submission_text", "")).strip()
    code = str(payload.get("code", "")).strip()
    lab_inputs = payload.get("lab_inputs") if isinstance(payload.get("lab_inputs"), dict) else {}

    if action == "complete" and not (submission or code or lab_inputs):
        raise BadRequest("submission_text is required.")

    idemp_key = (request.headers.get("X-Idempotency-Key") or "").strip()[:100]
    if idemp_key:
        with _engine().connect() as conn:
            prev = conn.execute(
                select(db.admin_audit_logs).where(
                    db.admin_audit_logs.c.actor_id == learner_id,
                    db.admin_audit_logs.c.action == "IDEMPOTENCY_MODULE",
                    db.admin_audit_logs.c.target_id == idemp_key,
                )
            ).mappings().one_or_none()
            if prev is not None:
                return {"data": {**(prev["context_json"] or {}), "idempotent_replay": True}}

    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        raw_mod = conn.execute(select(db.learning_modules).where(db.learning_modules.c.id == module_id)).mappings().one_or_none()
        if raw_mod is None:
            raise NotFound("Learning module not found.")
        enriched_mod = _enrich_module_row(dict(raw_mod))

        existing_row = conn.execute(
            select(db.learner_module_progress).where(
                db.learner_module_progress.c.learner_id == learner_id,
                db.learner_module_progress.c.module_id == module_id,
            )
        ).mappings().one_or_none()
        prev_sub = dict(existing_row["submission_json"] or {}) if existing_row else {}
        attempts: list[dict[str, Any]] = list(prev_sub.get("attempts") or [])
        now = datetime.now(timezone.utc)

        if action == "reset":
            attempts.append({"action": "reset", "timestamp": now.isoformat()})
            sub_payload = {"attempts": attempts[-10:], "last_evaluation": None}
            if existing_row:
                conn.execute(
                    db.learner_module_progress.update()
                    .where(db.learner_module_progress.c.id == existing_row["id"])
                    .values(status="not_started", submission_json=sub_payload, score=None, completed_at=now)
                )
            return {
                "data": {
                    "learner_id": learner_id,
                    "module_id": module_id,
                    "status": "not_started",
                    "score": None,
                    "attempts_count": len(attempts),
                    "next_step_note": "Module reset cleanly. You can retry the exercise anytime.",
                }
            }

        if action == "save_draft":
            sub_payload = {
                "text": (submission or code)[:4000],
                "lab_inputs": lab_inputs,
                "attempts": attempts[-10:],
            }
            if existing_row:
                conn.execute(
                    db.learner_module_progress.update()
                    .where(db.learner_module_progress.c.id == existing_row["id"])
                    .values(status="in_progress", submission_json=sub_payload, completed_at=now)
                )
            else:
                conn.execute(
                    db.learner_module_progress.insert().values(
                        id=f"LMP-{uuid.uuid4().hex[:12]}",
                        learner_id=learner_id,
                        module_id=module_id,
                        status="in_progress",
                        submission_json=sub_payload,
                        score=None,
                        completed_at=now,
                    )
                )
            return {
                "data": {
                    "learner_id": learner_id,
                    "module_id": module_id,
                    "status": "in_progress",
                    "next_step_note": "Draft saved and scheduled in your adaptive planner so you can resume anytime.",
                }
            }

        # Evaluate submission via Virtual Lab / Static Code / Deterministic Rubric engine
        eval_res = evaluate_virtual_lab_submission(enriched_mod, payload)
        score = float(eval_res["score"])
        attempts.append({
            "action": "complete",
            "score": score,
            "passed": eval_res.get("passed"),
            "execution_mode": eval_res.get("execution_mode"),
            "timestamp": now.isoformat(),
        })
        sub_payload = {
            "text": (submission or code)[:4000],
            "lab_inputs": lab_inputs,
            "last_evaluation": eval_res,
            "attempts": attempts[-10:],
        }

        if existing_row:
            conn.execute(
                db.learner_module_progress.update()
                .where(db.learner_module_progress.c.id == existing_row["id"])
                .values(status="completed", submission_json=sub_payload, score=score, completed_at=now)
            )
        else:
            conn.execute(
                db.learner_module_progress.insert().values(
                    id=f"LMP-{uuid.uuid4().hex[:12]}",
                    learner_id=learner_id,
                    module_id=module_id,
                    status="completed",
                    submission_json=sub_payload,
                    score=score,
                    completed_at=now,
                )
            )

        resp_data = {
            "learner_id": learner_id,
            "module_id": module_id,
            "status": "completed",
            "score": score,
            "passed": eval_res.get("passed"),
            "execution_mode": eval_res.get("execution_mode"),
            "host_code_executed": False,
            "checks": eval_res.get("checks", []),
            "feedback": eval_res.get("feedback", []),
            "matched_concepts": len(eval_res.get("matched_concepts", [])) or len(eval_res.get("checks", [])),
            "attempts_count": len(attempts),
            "next_step_note": "Module practice recorded. Take or re-run practical assessment to earn verified Proof Graph evidence.",
        }
        if idemp_key:
            conn.execute(
                db.admin_audit_logs.insert().values(
                    id=f"IDM-{uuid.uuid4().hex[:10]}",
                    actor_id=learner_id,
                    action="IDEMPOTENCY_MODULE",
                    target_id=idemp_key,
                    outcome="recorded",
                    correlation_id=uuid.uuid4().hex[:12],
                    context_json=resp_data,
                )
            )
        return {"data": resp_data}


@journey_api.get("/journey/<learner_id>/planner")
def get_adaptive_planner(learner_id: str):
    """Adaptive daily/weekly study planner with overdue auto-reschedule, binary-search level selection & spaced revision."""
    _validate_learner(learner_id)
    try:
        weekly_hours = int(request.args.get("weekly_hours", "6"))
    except ValueError:
        weekly_hours = 6
    weekly_hours = max(1, min(40, weekly_hours))

    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
        if learner is None or not learner["is_mock"]:
            raise NotFound("Learner not found.")

        modules = [
            _enrich_module_row(dict(r))
            for r in conn.execute(select(db.learning_modules).order_by(db.learning_modules.c.track_id, db.learning_modules.c.id)).mappings()
        ]
        progress_rows = [
            dict(r)
            for r in conn.execute(
                select(db.learner_module_progress).where(db.learner_module_progress.c.learner_id == learner_id)
            ).mappings()
        ]
        skill_profiles = {
            r["skill_id"]: dict(r)
            for r in conn.execute(
                select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)
            ).mappings()
        }
        skills_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.skills)).mappings()}
        edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs)).mappings()]
        graph = SkillKnowledgeGraph(skills_by_id, edges)

        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=learner["target_role"])
        stale_ids = {fq["skill_id"] for fq in pg["freshness_queue"] if fq["needs_reassessment"]}

        completed_interviews = list(
            conn.execute(
                select(db.interview_sessions.c.report_json)
                .where(db.interview_sessions.c.learner_id == learner_id, db.interview_sessions.c.status == "completed")
                .order_by(db.interview_sessions.c.created_at.desc())
                .limit(5)
            ).scalars()
        )
        i_scores = [float(r["average_rubric_score"]) for r in completed_interviews if isinstance(r, dict) and r.get("average_rubric_score") is not None]
        interview_avg = sum(i_scores) / len(i_scores) if i_scores else None

        planner = build_adaptive_weekly_planner(
            learner_id=learner_id,
            modules=modules,
            progress_rows=progress_rows,
            skill_profiles=skill_profiles,
            interview_avg=interview_avg,
            stale_skill_ids=stale_ids,
            graph=graph,
            skills_by_id=skills_by_id,
            weekly_hours=weekly_hours,
        )
        return {"data": planner}


@journey_api.get("/journey/<learner_id>/next-action")
def get_next_best_actions(learner_id: str):
    """Priority-Queue Next-Action Recommendation Engine combining Proof Graph, Freshness, Claims, and Checkpoints."""
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        learner = conn.execute(select(db.learners).where(db.learners.c.id == learner_id)).mappings().one_or_none()
        if learner is None or not learner["is_mock"]:
            raise NotFound("Learner not found.")

        pg = build_proof_graph(conn, learner_id=learner_id, target_role_id=learner["target_role"])
        heap: list[tuple[int, str, dict[str, Any]]] = []

        # 1. Stale or expired evidence -> targeted re-assessment
        for fq in pg["freshness_queue"]:
            if fq["needs_reassessment"]:
                heapq.heappush(heap, (1, f"fresh:{fq['skill_id']}", {
                    "action_type": "targeted_reassessment",
                    "priority": "high",
                    "skill_id": fq["skill_id"],
                    "title": f"Refresh {fq['skill_name']} Evidence ({fq['status']})",
                    "reason": f"Freshness decayed to {fq['freshness_score']} ({fq['days_since_verified']}d old).",
                    "route": "/assessment",
                }))

        # 2. Unverified resume claims -> verify via assessment or Project Defence
        for sid in pg["summary"]["unverified_claim_ids"][:3]:
            heapq.heappush(heap, (2, f"claim:{sid}", {
                "action_type": "verify_claim",
                "priority": "high",
                "skill_id": sid,
                "title": f"Verify Resume Claim ({sid})",
                "reason": "Claimed on resume/profile with no practical assessment evidence yet.",
                "route": "/assessment",
            }))

        # 3. Topological prerequisite blockers
        for blk in pg["blockers"][:3]:
            heapq.heappush(heap, (3, f"blocker:{blk['skill_id']}", {
                "action_type": "close_role_gap",
                "priority": "medium",
                "skill_id": blk["skill_id"],
                "title": f"Advance {blk['skill_name']} to Level {blk['required_level']}",
                "reason": blk["reasons"][0] if blk["reasons"] else "Required for target role.",
                "route": "/roadmap",
            }))

        # 4. In-progress / retry modules first, then incomplete virtual labs / lessons
        prog_rows = {
            r["module_id"]: r["status"]
            for r in conn.execute(
                select(db.learner_module_progress.c.module_id, db.learner_module_progress.c.status)
                .where(db.learner_module_progress.c.learner_id == learner_id)
            ).mappings()
        }
        for mod in conn.execute(select(db.learning_modules).order_by(db.learning_modules.c.id)).mappings():
            st = prog_rows.get(mod["id"], "not_started")
            if st == "in_progress":
                heapq.heappush(heap, (2, f"resume:{mod['id']}", {
                    "action_type": "resume_activity",
                    "priority": "high",
                    "skill_id": mod["skill_id"],
                    "module_id": mod["id"],
                    "title": f"Resume {mod['title']}",
                    "reason": "Saved draft waiting in your adaptive learning queue.",
                    "route": "/journey",
                }))
            elif st != "completed":
                heapq.heappush(heap, (4, f"mod:{mod['id']}", {
                    "action_type": mod["module_type"],
                    "priority": "recommended",
                    "skill_id": mod["skill_id"],
                    "module_id": mod["id"],
                    "title": f"{mod['module_type'].replace('_', ' ').title()}: {mod['title']}",
                    "reason": f"Hands-on preparation in {PATH_TITLE_BY_ID.get(mod['track_id'], mod['track_id'])} ({mod['estimated_minutes']} mins).",
                    "route": "/journey",
                }))

        actions: list[dict[str, Any]] = []
        while heap and len(actions) < 6:
            _, _, act = heapq.heappop(heap)
            actions.append(act)

        return {
            "data": {
                "learner_id": learner_id,
                "target_role_id": learner["target_role"],
                "recommended_actions": actions,
                "proof_summary": pg["summary"],
            }
        }


# ── Engagement (Strictly Isolated from Verified Skill Evidence) ──────────────

@journey_api.get("/engagement/<learner_id>")
def get_engagement_profile(learner_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        row = conn.execute(
            select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)
        ).mappings().one_or_none()
        prefs = _social_preference_for_learner(conn, learner_id)
        completed_rows = list(
            conn.execute(
                select(db.learner_module_progress.c.module_id)
                .where(db.learner_module_progress.c.learner_id == learner_id, db.learner_module_progress.c.status == "completed")
            ).scalars()
        )
        labs_completed = sum(
            1 for mid in completed_rows
            if _CATALOG_BY_ID.get(mid, {}).get("module_type") == "virtual_lab"
        )
        posts_cnt = len(
            list(conn.execute(select(db.community_posts.c.id).where(db.community_posts.c.learner_id == learner_id)).scalars())
        )

        data = dict(row) if row else {
            "learner_id": learner_id,
            "xp": 0,
            "current_streak_days": 0,
            "longest_streak_days": 0,
            "league": "bronze",
            "last_active_date": None,
            "opt_in_leaderboard": False,
        }
        badges = _compute_badges(
            xp=int(data["xp"]),
            streak=int(data["current_streak_days"]),
            completed_modules=len(completed_rows),
            labs_completed=labs_completed,
            community_posts_count=posts_cnt,
        )
        weekly_challenge = {
            "title": "Complete 3 learning activities or labs this week",
            "completed": min(3, len(completed_rows)),
            "target": 3,
            "pct": round(min(100.0, (len(completed_rows) / 3.0) * 100.0), 1),
        }
        return {
            "data": {
                **data,
                "social_features_enabled": prefs["social_features_enabled"],
                "badges": badges,
                "weekly_challenge": weekly_challenge,
                "evidence_isolation_notice": "XP, streaks, badges, and leagues measure engagement consistency only and are NEVER used as verified skill evidence or credential eligibility.",
            }
        }


@journey_api.put("/engagement/<learner_id>/preferences")
def update_engagement_preferences(learner_id: str):
    """Allow learners to explicitly opt in or completely disable social & competitive features."""
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    social_enabled = bool(payload.get("social_features_enabled", True))
    opt_in_lb = bool(payload.get("opt_in_leaderboard", False)) if social_enabled else False

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        eng = conn.execute(select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)).mappings().one_or_none()
        if eng is not None:
            conn.execute(
                db.learner_engagement.update()
                .where(db.learner_engagement.c.id == eng["id"])
                .values(opt_in_leaderboard=opt_in_lb)
            )
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=f"AUD-{uuid.uuid4().hex[:12]}",
                actor_id=learner_id,
                action="engagement_preferences",
                target_id=learner_id,
                outcome="updated",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"social_features_enabled": social_enabled, "opt_in_leaderboard": opt_in_lb},
            )
        )
        return {
            "data": {
                "learner_id": learner_id,
                "social_features_enabled": social_enabled,
                "opt_in_leaderboard": opt_in_lb,
                "evidence_isolation_notice": "Competitive & social toggles affect community visibility only — never assessments or verified skills.",
            }
        }


@journey_api.post("/engagement/checkin")
def engagement_checkin():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    opt_in = payload.get("opt_in_leaderboard")
    xp_gain = max(5, min(50, int(payload.get("xp_gain", 15))))
    today = datetime.now(timezone.utc).date().isoformat()
    yesterday = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        row = conn.execute(
            select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)
        ).mappings().one_or_none()

        if row is None:
            new_xp = xp_gain
            streak = 1
            longest = 1
            league = _league_for_xp(new_xp)
            conn.execute(
                db.learner_engagement.insert().values(
                    id=f"ENG-{uuid.uuid4().hex[:12]}",
                    learner_id=learner_id,
                    xp=new_xp,
                    current_streak_days=streak,
                    longest_streak_days=longest,
                    league=league,
                    last_active_date=today,
                    opt_in_leaderboard=bool(opt_in) if opt_in is not None else False,
                )
            )
        else:
            new_xp = int(row["xp"]) + xp_gain
            if row["last_active_date"] == today:
                streak = int(row["current_streak_days"])
            elif row["last_active_date"] == yesterday:
                streak = int(row["current_streak_days"]) + 1
            else:
                streak = 1
            longest = max(int(row["longest_streak_days"]), streak)
            league = _league_for_xp(new_xp)
            conn.execute(
                db.learner_engagement.update()
                .where(db.learner_engagement.c.id == row["id"])
                .values(
                    xp=new_xp,
                    current_streak_days=streak,
                    longest_streak_days=longest,
                    league=league,
                    last_active_date=today,
                    opt_in_leaderboard=bool(opt_in) if opt_in is not None else bool(row["opt_in_leaderboard"]),
                )
            )

        return {
            "data": {
                "learner_id": learner_id,
                "xp": new_xp,
                "current_streak_days": streak,
                "longest_streak_days": longest,
                "league": league,
                "evidence_isolation_notice": "XP & streaks do NOT grant skill levels, credentials, or higher recruiter ranking.",
            }
        }


@journey_api.get("/engagement/leaderboard")
def engagement_leaderboard():
    with _engine().connect() as conn:
        rows = [
            {
                "rank": idx,
                "learner_id": r["learner_id"],
                "xp": r["xp"],
                "current_streak_days": r["current_streak_days"],
                "league": r["league"],
            }
            for idx, r in enumerate(
                conn.execute(
                    select(db.learner_engagement)
                    .where(db.learner_engagement.c.opt_in_leaderboard.is_(True))
                    .order_by(db.learner_engagement.c.xp.desc(), db.learner_engagement.c.current_streak_days.desc())
                    .limit(25)
                ).mappings(),
                1,
            )
        ]
        return {
            "data": rows,
            "meta": {
                "opt_in_only": True,
                "evidence_isolation_notice": "Leaderboard reflects opt-in learning streaks & XP only — never verified skill competence.",
            },
        }


@journey_api.get("/engagement/community")
def list_community_posts():
    with _engine().connect() as conn:
        rows = [
            {
                "post_id": r["id"],
                "learner_id": r["learner_id"],
                "post_type": r["post_type"],
                "title": r["title"],
                "body": r["body"],
                "linked_credential_id": r["linked_credential_id"],
                "linked_receipt_id": r["linked_receipt_id"],
                "cheers_count": r["cheers_count"],
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.community_posts)
                .where(db.community_posts.c.opt_in_public.is_(True))
                .order_by(db.community_posts.c.created_at.desc())
                .limit(50)
            ).mappings()
        ]
        return {"data": rows}


@journey_api.post("/engagement/community")
def create_community_post():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    post_type = str(payload.get("post_type", "proof_share")).strip()
    if post_type not in {"proof_share", "project_showcase", "study_note"}:
        raise BadRequest("Invalid post_type.")
    title = str(payload.get("title", "")).strip()
    body = str(payload.get("body", "")).strip()
    if not title or not body:
        raise BadRequest("title and body are required.")
    opt_in_public = bool(payload.get("opt_in_public", True))

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        prefs = _social_preference_for_learner(conn, learner_id)
        if not prefs["social_features_enabled"] and opt_in_public:
            raise Forbidden("Public community sharing is disabled while social features are turned off.")
        post_id = f"POST-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.community_posts.insert().values(
                id=post_id,
                learner_id=learner_id,
                post_type=post_type,
                title=title[:120],
                body=body[:2000],
                linked_credential_id=payload.get("linked_credential_id"),
                linked_receipt_id=payload.get("linked_receipt_id"),
                opt_in_public=opt_in_public,
                cheers_count=0,
            )
        )
        return {"data": {"post_id": post_id, "learner_id": learner_id, "post_type": post_type, "title": title[:120]}}, 201


@journey_api.post("/engagement/community/<post_id>/cheer")
def cheer_community_post(post_id: str):
    with _engine().begin() as conn:
        post = conn.execute(select(db.community_posts).where(db.community_posts.c.id == post_id)).mappings().one_or_none()
        if post is None:
            raise NotFound("Community post not found.")
        next_count = int(post["cheers_count"]) + 1
        conn.execute(db.community_posts.update().where(db.community_posts.c.id == post_id).values(cheers_count=next_count))
        return {"data": {"post_id": post_id, "cheers_count": next_count}}
