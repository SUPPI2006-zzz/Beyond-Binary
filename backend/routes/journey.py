"""Unified Learner Journey (next-action, tracks, labs, playgrounds, checkpoints) & Strictly Isolated Engagement."""
from __future__ import annotations

import heapq
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import func, select
from werkzeug.exceptions import BadRequest, NotFound

from backend.algorithms.proof_graph import build_proof_graph
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db

journey_api = Blueprint("journey", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")

_DEFAULT_MODULES: tuple[dict[str, Any], ...] = (
    {
        "id": "MOD-PY-LESSON-01",
        "track_id": "PATH-03",
        "skill_id": "S01",
        "title": "Python Control Flow & Mutable Defaults",
        "module_type": "lesson",
        "language": "en",
        "estimated_minutes": 15,
        "content_json": {
            "summary": "Learn why mutable default arguments persist state across calls and how None sentinels prevent subtle bugs.",
            "key_points": ["Use cache=None inside function signatures", "Trace list/dict aliasing before mutating"],
            "micro_check": "What should replace `def add(x, items=[]):`?",
            "expected_keywords": ["none", "if items is none"],
        },
    },
    {
        "id": "MOD-PY-PLAY-01",
        "track_id": "PATH-03",
        "skill_id": "S01",
        "title": "Coding Playground: Deduplicate Preserving Order",
        "module_type": "coding_playground",
        "language": "en",
        "estimated_minutes": 20,
        "content_json": {
            "starter_code": "def dedup_preserve(items):\n    seen = set()\n    out = []\n    # TODO: append unseen items\n    return out",
            "task": "Complete `dedup_preserve(items)` in O(n) average time using a hash set.",
            "expected_keywords": ["seen", "add", "append", "for"],
        },
    },
    {
        "id": "MOD-SQL-LAB-01",
        "track_id": "PATH-07",
        "skill_id": "S05",
        "title": "Virtual Lab: Aggregating Verified Skills by Role",
        "module_type": "virtual_lab",
        "language": "en",
        "estimated_minutes": 25,
        "content_json": {
            "schema_hint": "Table: learner_skill_profiles(learner_id, skill_id, estimated_level)",
            "lab_task": "Write a SQL query counting learners with estimated_level >= 2 per skill_id.",
            "expected_keywords": ["select", "group by", "count", "where"],
        },
    },
    {
        "id": "MOD-DSA-LAB-01",
        "track_id": "PATH-05",
        "skill_id": "S06",
        "title": "Virtual Lab: Cycle Detection in Prerequisite DAGs",
        "module_type": "virtual_lab",
        "language": "en",
        "estimated_minutes": 25,
        "content_json": {
            "lab_task": "Explain 3-color DFS (unvisited, visiting, visited) for detecting cycles in a directed graph.",
            "expected_keywords": ["visiting", "cycle", "dfs", "back edge"],
        },
    },
    {
        "id": "MOD-WEB-CHK-01",
        "track_id": "PATH-04",
        "skill_id": "S03",
        "title": "Weekly Checkpoint: Accessible Semantic HTML & Contrast",
        "module_type": "weekly_checkpoint",
        "language": "en",
        "estimated_minutes": 15,
        "content_json": {
            "checkpoint_prompt": "List 3 WCAG practices for interactive forms and keyboard navigation.",
            "expected_keywords": ["label", "aria", "focus", "contrast", "keyboard"],
        },
    },
    {
        "id": "MOD-GIT-CHK-01",
        "track_id": "PATH-12",
        "skill_id": "S04",
        "title": "Weekly Checkpoint: Clean Git Rebase & PR Verification",
        "module_type": "weekly_checkpoint",
        "language": "en",
        "estimated_minutes": 15,
        "content_json": {
            "checkpoint_prompt": "Explain when to use `git rebase` vs `git merge` and why force-pushing shared main is unsafe.",
            "expected_keywords": ["history", "branch", "conflict", "main"],
        },
    },
)


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    enforce_learner_ownership(raw)
    return raw


def _ensure_default_modules(conn) -> None:
    count = conn.scalar(select(func.count()).select_from(db.learning_modules)) or 0
    if count > 0:
        return
    for mod in _DEFAULT_MODULES:
        conn.execute(db.learning_modules.insert().values(**mod))


def _league_for_xp(xp: int) -> str:
    if xp >= 1000:
        return "platinum"
    if xp >= 500:
        return "gold"
    if xp >= 200:
        return "silver"
    return "bronze"


@journey_api.get("/journey/modules")
def list_learning_modules():
    track_id = request.args.get("track_id")
    skill_id = request.args.get("skill_id")
    module_type = request.args.get("module_type")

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
            {**dict(r), "module_id": r["id"]}
            for r in conn.execute(stmt.order_by(db.learning_modules.c.track_id, db.learning_modules.c.id)).mappings()
        ]
        return {"data": rows}


@journey_api.get("/journey/<learner_id>/progress")
def get_journey_progress(learner_id: str):
    _validate_learner(learner_id)
    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        modules = [dict(r) for r in conn.execute(select(db.learning_modules).order_by(db.learning_modules.c.id)).mappings()]
        prog_map = {
            r["module_id"]: dict(r)
            for r in conn.execute(
                select(db.learner_module_progress).where(db.learner_module_progress.c.learner_id == learner_id)
            ).mappings()
        }
        items = []
        for m in modules:
            p = prog_map.get(m["id"])
            items.append({
                "module_id": m["id"],
                "track_id": m["track_id"],
                "skill_id": m["skill_id"],
                "title": m["title"],
                "module_type": m["module_type"],
                "estimated_minutes": m["estimated_minutes"],
                "content": m["content_json"],
                "status": p["status"] if p else "not_started",
                "score": p["score"] if p else None,
            })
        completed = sum(1 for i in items if i["status"] == "completed")
        return {
            "data": {
                "learner_id": learner_id,
                "completed_count": completed,
                "total_modules": len(items),
                "modules": items,
                "skill_evidence_guardrail": "Completing lessons or playgrounds prepares you for practical assessment, but does NOT by itself issue verified skill credentials.",
            }
        }


@journey_api.post("/journey/modules/<module_id>/complete")
def complete_learning_module(module_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    submission = str(payload.get("submission_text", "")).strip()
    if not submission:
        raise BadRequest("submission_text is required.")

    with _engine().begin() as conn:
        _ensure_default_modules(conn)
        mod = conn.execute(select(db.learning_modules).where(db.learning_modules.c.id == module_id)).mappings().one_or_none()
        if mod is None:
            raise NotFound("Learning module not found.")

        expected = (mod["content_json"] or {}).get("expected_keywords") or []
        lowered = submission.lower()
        hits = sum(1 for kw in expected if kw.lower() in lowered)
        score = round(min(100.0, 40.0 + (60.0 * hits / max(1, len(expected)))), 1)
        now = datetime.now(timezone.utc)

        existing = conn.execute(
            select(db.learner_module_progress.c.id).where(
                db.learner_module_progress.c.learner_id == learner_id,
                db.learner_module_progress.c.module_id == module_id,
            )
        ).scalar_one_or_none()
        if existing:
            conn.execute(
                db.learner_module_progress.update()
                .where(db.learner_module_progress.c.id == existing)
                .values(status="completed", submission_json={"text": submission[:4000]}, score=score, completed_at=now)
            )
        else:
            conn.execute(
                db.learner_module_progress.insert().values(
                    id=f"LMP-{uuid.uuid4().hex[:12]}",
                    learner_id=learner_id,
                    module_id=module_id,
                    status="completed",
                    submission_json={"text": submission[:4000]},
                    score=score,
                    completed_at=now,
                )
            )

        return {
            "data": {
                "learner_id": learner_id,
                "module_id": module_id,
                "status": "completed",
                "score": score,
                "matched_concepts": hits,
                "next_step_note": "Module practice recorded. Take or re-run practical assessment to earn verified Proof Graph evidence.",
            }
        }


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

        # 4. Incomplete virtual labs / weekly checkpoints
        completed_mods = set(
            conn.scalars(
                select(db.learner_module_progress.c.module_id)
                .where(db.learner_module_progress.c.learner_id == learner_id, db.learner_module_progress.c.status == "completed")
            )
        )
        for mod in conn.execute(select(db.learning_modules).order_by(db.learning_modules.c.id)).mappings():
            if mod["id"] not in completed_mods:
                heapq.heappush(heap, (4, f"mod:{mod['id']}", {
                    "action_type": mod["module_type"],
                    "priority": "recommended",
                    "skill_id": mod["skill_id"],
                    "module_id": mod["id"],
                    "title": f"{mod['module_type'].replace('_', ' ').title()}: {mod['title']}",
                    "reason": f"Hands-on preparation ({mod['estimated_minutes']} mins).",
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
    with _engine().connect() as conn:
        row = conn.execute(
            select(db.learner_engagement).where(db.learner_engagement.c.learner_id == learner_id)
        ).mappings().one_or_none()
        data = dict(row) if row else {
            "learner_id": learner_id,
            "xp": 0,
            "current_streak_days": 0,
            "longest_streak_days": 0,
            "league": "bronze",
            "last_active_date": None,
            "opt_in_leaderboard": False,
        }
        return {
            "data": {
                **data,
                "evidence_isolation_notice": "XP, streaks, and leagues measure engagement consistency only and are NEVER used as verified skill evidence or credential eligibility.",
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
