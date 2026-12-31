"""Advanced Recruitment: comparison, talent pools, saved searches, pipelines, scorecards, scheduling, messaging, offers, rejection feedback."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from flask import Blueprint, Response, current_app, request
from sqlalchemy import delete, select
from werkzeug.exceptions import BadRequest, Conflict, Forbidden, NotFound

from backend.algorithms.proof_graph import build_proof_graph
from backend.middleware.auth import (
    current_auth_user,
    enforce_learner_ownership,
    enforce_recruiter_ownership,
)
from backend.models import schema as db

recruitment_pro_api = Blueprint("recruitment_pro", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_REC_RE = re.compile(r"(?:REC[0-9]{2}|REC-[0-9a-f]{8})")
_PIPELINE_STAGES = {
    "applied",
    "screening",
    "shortlisted",
    "assessment",
    "technical_round",
    "interview",
    "final_review",
    "offer",
    "hired",
    "rejected",
    "withdrawn",
    "archived",
}


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any, *, check_owner: bool = True) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    if check_owner:
        enforce_learner_ownership(raw)
    return raw


def _validate_recruiter(raw: Any, *, check_owner: bool = True) -> str:
    if not isinstance(raw, str) or not _REC_RE.fullmatch(raw):
        raise BadRequest("Invalid recruiter_id.")
    if check_owner:
        enforce_recruiter_ownership(raw)
    return raw


def _notify(conn, *, recipient_id: str, recipient_role: str, kind: str, title: str, body: str, link_path: str) -> None:
    conn.execute(
        db.notifications.insert().values(
            id=f"NOTIF-{uuid.uuid4().hex[:12]}",
            recipient_id=recipient_id,
            recipient_role=recipient_role,
            kind=kind,
            title=title,
            body=body[:500],
            link_path=link_path,
            is_read=False,
        )
    )


# ── Candidate Comparison ───────────────────────────────────────────────────

@recruitment_pro_api.post("/recruiters/compare")
def compare_candidates():
    enforce_recruiter_ownership()
    payload = request.get_json(silent=True) or {}
    raw_ids = payload.get("learner_ids") or []
    blind_review = bool(payload.get("blind_review", True))
    if not isinstance(raw_ids, list) or not (2 <= len(raw_ids) <= 4):
        raise BadRequest("Provide 2 to 4 learner_ids (or blind IDs) to compare.")

    from backend.services.blind_alias import opaque_blind_id, resolve_candidate_identifier

    with _engine().connect() as conn:
        learner_ids: list[str] = []
        for item in raw_ids:
            clean = resolve_candidate_identifier(conn, str(item))
            learner_ids.append(_validate_learner(clean, check_owner=False))
        skills_map = {
            r["id"]: r["name"]
            for r in conn.execute(select(db.skills.c.id, db.skills.c.name)).mappings()
        }
        rows: list[dict[str, Any]] = []
        union_skills: set[str] = set()
        for lid in learner_ids:
            pref = conn.execute(select(db.learner_preferences).where(db.learner_preferences.c.learner_id == lid)).mappings().one_or_none()
            effective_blind = blind_review or (bool(pref["blind_review"]) if pref else False)
            pg = build_proof_graph(conn, learner_id=lid)
            confirmed = {
                r["skill_id"]: {
                    "level": int(r["estimated_level"]),
                    "confidence": float(r["confidence"]),
                    "evidence_count": int(r["evidence_count"]),
                }
                for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == lid)).mappings()
            }
            union_skills |= set(confirmed.keys())
            rows.append({
                "candidate_id": opaque_blind_id(lid) if effective_blind else lid,
                "blind_review": effective_blind,
                "confirmed_skills": confirmed,
                "proof_summary": pg["summary"],
            })
        return {
            "data": {
                "candidates": rows,
                "compared_skills": [{"skill_id": sid, "name": skills_map.get(sid, sid)} for sid in sorted(union_skills)],
                "fairness_note": "Comparison ranks purely on confirmed skill evidence, receipts, and freshness — never demographic or college fields.",
            }
        }


# ── Talent Pools & Saved Searches ──────────────────────────────────────────

@recruitment_pro_api.get("/recruiters/<recruiter_id>/pools")
def list_talent_pools(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    with _engine().connect() as conn:
        pools = [dict(r) for r in conn.execute(select(db.talent_pools).where(db.talent_pools.c.recruiter_id == recruiter_id).order_by(db.talent_pools.c.created_at.desc())).mappings()]
        members_by_pool: dict[str, list[dict[str, Any]]] = {}
        for m in conn.execute(select(db.talent_pool_members)).mappings():
            members_by_pool.setdefault(m["pool_id"], []).append({
                "learner_id": m["learner_id"],
                "notes": m["notes"],
            })
        return {
            "data": [
                {
                    "pool_id": p["id"],
                    "name": p["name"],
                    "description": p["description"],
                    "criteria": p["criteria_json"],
                    "members": members_by_pool.get(p["id"], []),
                }
                for p in pools
            ]
        }


@recruitment_pro_api.post("/recruiters/<recruiter_id>/pools")
def create_talent_pool(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    if not name:
        raise BadRequest("Pool name is required.")
    with _engine().begin() as conn:
        rec = conn.execute(select(db.recruiters.c.id).where(db.recruiters.c.id == recruiter_id)).scalar_one_or_none()
        if not rec:
            raise NotFound("Recruiter not found.")
        pool_id = f"POOL-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.talent_pools.insert().values(
                id=pool_id,
                recruiter_id=recruiter_id,
                name=name[:100],
                description=str(payload.get("description", ""))[:500],
                criteria_json=payload.get("criteria") or {},
            )
        )
        return {"data": {"pool_id": pool_id, "name": name[:100], "members": []}}, 201


@recruitment_pro_api.post("/recruiters/pools/<pool_id>/members")
def add_pool_member(pool_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(str(payload.get("learner_id", "")).replace("CAND-", ""), check_owner=False)
    added_by = _validate_recruiter(payload.get("recruiter_id", "REC01"))
    with _engine().begin() as conn:
        pool = conn.execute(select(db.talent_pools).where(db.talent_pools.c.id == pool_id)).mappings().one_or_none()
        if pool is None:
            raise NotFound("Talent pool not found.")
        enforce_recruiter_ownership(pool["recruiter_id"])
        existing = conn.execute(
            select(db.talent_pool_members.c.id).where(
                db.talent_pool_members.c.pool_id == pool_id,
                db.talent_pool_members.c.learner_id == learner_id,
            )
        ).scalar_one_or_none()
        if existing:
            return {"data": {"pool_id": pool_id, "learner_id": learner_id, "duplicate": True}}
        conn.execute(
            db.talent_pool_members.insert().values(
                id=f"TPM-{uuid.uuid4().hex[:10]}",
                pool_id=pool_id,
                learner_id=learner_id,
                added_by=added_by,
                notes=str(payload.get("notes", ""))[:300] or None,
            )
        )
        return {"data": {"pool_id": pool_id, "learner_id": learner_id}}, 201


@recruitment_pro_api.delete("/recruiters/pools/<pool_id>/members/<learner_id>")
def remove_pool_member(pool_id: str, learner_id: str):
    _validate_learner(learner_id, check_owner=False)
    with _engine().begin() as conn:
        pool = conn.execute(select(db.talent_pools).where(db.talent_pools.c.id == pool_id)).mappings().one_or_none()
        if pool is None:
            raise NotFound("Talent pool not found.")
        enforce_recruiter_ownership(pool["recruiter_id"])
        conn.execute(
            delete(db.talent_pool_members).where(
                db.talent_pool_members.c.pool_id == pool_id,
                db.talent_pool_members.c.learner_id == learner_id,
            )
        )
        return {"data": {"pool_id": pool_id, "removed_learner_id": learner_id}}


@recruitment_pro_api.get("/recruiters/<recruiter_id>/saved-searches")
def list_saved_searches(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    with _engine().connect() as conn:
        rows = [
            {
                "search_id": r["id"],
                "name": r["name"],
                "raw_query": r["raw_query"],
                "filters": r["filters_json"],
            }
            for r in conn.execute(
                select(db.saved_searches).where(db.saved_searches.c.recruiter_id == recruiter_id).order_by(db.saved_searches.c.created_at.desc())
            ).mappings()
        ]
        return {"data": rows}


@recruitment_pro_api.post("/recruiters/<recruiter_id>/saved-searches")
def create_saved_search(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    raw_query = str(payload.get("raw_query", "")).strip()
    if not name or not raw_query:
        raise BadRequest("name and raw_query are required.")
    with _engine().begin() as conn:
        sid = f"SS-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.saved_searches.insert().values(
                id=sid,
                recruiter_id=recruiter_id,
                name=name[:80],
                raw_query=raw_query[:300],
                filters_json=payload.get("filters") or {},
            )
        )
        return {"data": {"search_id": sid, "name": name[:80], "raw_query": raw_query[:300]}}, 201


@recruitment_pro_api.delete("/recruiters/saved-searches/<search_id>")
def delete_saved_search(search_id: str):
    with _engine().begin() as conn:
        row = conn.execute(select(db.saved_searches).where(db.saved_searches.c.id == search_id)).mappings().one_or_none()
        if row is not None:
            enforce_recruiter_ownership(row["recruiter_id"])
        conn.execute(delete(db.saved_searches).where(db.saved_searches.c.id == search_id))
        return {"data": {"deleted": search_id}}


# ── Hiring Pipeline, Scorecards, Scheduling, Messaging, Offers, Rejection ──

def _get_application_or_404(conn, application_id: str, *, access_mode: str = "recruiter") -> dict[str, Any]:
    row = conn.execute(
        select(db.job_applications, db.postings.c.recruiter_id, db.postings.c.org_id, db.postings.c.title)
        .select_from(db.job_applications.join(db.postings, db.job_applications.c.posting_id == db.postings.c.id))
        .where(db.job_applications.c.id == application_id)
    ).mappings().one_or_none()
    if row is None:
        raise NotFound("Application not found.")
    user = current_auth_user()
    if user is not None and user["role"] != "admin":
        if access_mode == "recruiter":
            enforce_recruiter_ownership(row["recruiter_id"], org_id=row["org_id"])
        elif access_mode == "participant":
            if user["role"] == "learner":
                enforce_learner_ownership(row["learner_id"])
            else:
                enforce_recruiter_ownership(row["recruiter_id"], org_id=row["org_id"])
    return dict(row)


@recruitment_pro_api.get("/applications/<application_id>/pipeline")
def get_application_pipeline(application_id: str):
    with _engine().connect() as conn:
        app_row = _get_application_or_404(conn, application_id, access_mode="participant")
        pipe = conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id == application_id)).mappings().one_or_none()
        return {
            "data": {
                "application_id": application_id,
                "posting_id": app_row["posting_id"],
                "learner_id": app_row["learner_id"],
                "stage": pipe["stage"] if pipe else "applied",
                "collaboration_notes": pipe["collaboration_notes"] if pipe else [],
                "updated_by": pipe["updated_by"] if pipe else None,
            }
        }


@recruitment_pro_api.patch("/applications/<application_id>/pipeline")
def update_application_pipeline(application_id: str):
    payload = request.get_json(silent=True) or {}
    stage = str(payload.get("stage", "")).strip()
    if stage not in _PIPELINE_STAGES:
        raise BadRequest(f"Invalid pipeline stage; allowed: {sorted(_PIPELINE_STAGES)}")
    actor = str(payload.get("updated_by", "REC01")).strip()
    note_text = str(payload.get("note", "")).strip()

    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id)
        now = datetime.now(timezone.utc)
        existing = conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id == application_id)).mappings().one_or_none()
        notes = list(existing["collaboration_notes"] or []) if existing else []
        if note_text:
            notes.append({"author": actor, "note": note_text[:500], "timestamp": now.isoformat()})
        if existing:
            conn.execute(
                db.pipeline_stages.update()
                .where(db.pipeline_stages.c.id == existing["id"])
                .values(stage=stage, updated_by=actor, collaboration_notes=notes, updated_at=now)
            )
        else:
            conn.execute(
                db.pipeline_stages.insert().values(
                    id=f"PIPE-{uuid.uuid4().hex[:10]}",
                    application_id=application_id,
                    stage=stage,
                    updated_by=actor,
                    collaboration_notes=notes,
                    updated_at=now,
                )
            )
        _notify(
            conn,
            recipient_id=app_row["learner_id"],
            recipient_role="learner",
            kind="pipeline_update",
            title=f"Application Moved to {stage.replace('_', ' ').title()}",
            body=f"Your application for {app_row['title']} is now at stage '{stage}'.",
            link_path="/learner",
        )
        return {"data": {"application_id": application_id, "stage": stage, "collaboration_notes": notes}}


@recruitment_pro_api.post("/recruiters/<recruiter_id>/pipeline/bulk")
def bulk_update_pipeline(recruiter_id: str):
    """Bulk-transition authorized applications within the recruiter's organization."""
    _validate_recruiter(recruiter_id)
    payload = request.get_json(silent=True) or {}
    app_ids = payload.get("application_ids") or []
    stage = str(payload.get("stage", "")).strip()
    if stage not in _PIPELINE_STAGES:
        raise BadRequest(f"Invalid pipeline stage; allowed: {sorted(_PIPELINE_STAGES)}")
    if not isinstance(app_ids, list) or not app_ids:
        raise BadRequest("application_ids list is required.")

    updated: list[str] = []
    now = datetime.now(timezone.utc)
    with _engine().begin() as conn:
        for aid in app_ids[:25]:
            app_row = _get_application_or_404(conn, str(aid))
            existing = conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id == app_row["id"])).mappings().one_or_none()
            if existing:
                conn.execute(
                    db.pipeline_stages.update()
                    .where(db.pipeline_stages.c.id == existing["id"])
                    .values(stage=stage, updated_by=recruiter_id, updated_at=now)
                )
            else:
                conn.execute(
                    db.pipeline_stages.insert().values(
                        id=f"PIPE-{uuid.uuid4().hex[:10]}",
                        application_id=app_row["id"],
                        stage=stage,
                        updated_by=recruiter_id,
                        collaboration_notes=[],
                        updated_at=now,
                    )
                )
            updated.append(app_row["id"])
    return {"data": {"updated_count": len(updated), "application_ids": updated, "stage": stage}}


@recruitment_pro_api.get("/applications/<application_id>/scorecards")
def list_scorecards(application_id: str):
    with _engine().connect() as conn:
        _get_application_or_404(conn, application_id)
        rows = [
            {
                "scorecard_id": r["id"],
                "reviewer_id": r["reviewer_id"],
                "rubric_scores": r["rubric_scores"],
                "overall_recommendation": r["overall_recommendation"],
                "evidence_reasons": r["evidence_reasons"],
                "human_override_note": r["human_override_note"],
            }
            for r in conn.execute(select(db.interview_scorecards).where(db.interview_scorecards.c.application_id == application_id)).mappings()
        ]
        return {"data": rows}


@recruitment_pro_api.post("/applications/<application_id>/scorecards")
def create_scorecard(application_id: str):
    payload = request.get_json(silent=True) or {}
    rec = str(payload.get("overall_recommendation", "")).strip()
    if rec not in {"strong_hire", "hire", "hold", "no_hire"}:
        raise BadRequest("Invalid overall_recommendation.")
    reasons = payload.get("evidence_reasons") or []
    if not isinstance(reasons, list) or not reasons:
        raise BadRequest("evidence_reasons list is required for every recruitment recommendation.")

    with _engine().begin() as conn:
        _get_application_or_404(conn, application_id)
        sc_id = f"SC-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.interview_scorecards.insert().values(
                id=sc_id,
                application_id=application_id,
                reviewer_id=str(payload.get("reviewer_id", "REC01")),
                rubric_scores=payload.get("rubric_scores") or {},
                overall_recommendation=rec,
                evidence_reasons=reasons,
                human_override_note=payload.get("human_override_note"),
            )
        )
        return {"data": {"scorecard_id": sc_id, "application_id": application_id, "overall_recommendation": rec, "evidence_reasons": reasons}}, 201


@recruitment_pro_api.get("/applications/<application_id>/schedules")
def list_schedules(application_id: str):
    with _engine().connect() as conn:
        _get_application_or_404(conn, application_id, access_mode="participant")
        rows = [
            {
                "schedule_id": r["id"],
                "scheduled_for": r["scheduled_for"],
                "duration_minutes": r["duration_minutes"],
                "format": r["format"],
                "status": r["status"],
                "meeting_note": r["meeting_note"],
            }
            for r in conn.execute(select(db.interview_schedules).where(db.interview_schedules.c.application_id == application_id)).mappings()
        ]
        return {"data": rows}


def _parse_iso_dt(raw: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


@recruitment_pro_api.post("/applications/<application_id>/schedules")
def create_schedule(application_id: str):
    payload = request.get_json(silent=True) or {}
    scheduled_for = str(payload.get("scheduled_for", "")).strip()
    if not scheduled_for:
        raise BadRequest("scheduled_for ISO timestamp is required.")
    fmt = str(payload.get("format", "text_multilingual")).strip()
    if fmt not in {"text_multilingual", "video_optional", "onsite"}:
        raise BadRequest("Invalid interview format.")
    duration_minutes = max(15, min(180, int(payload.get("duration_minutes", 30))))

    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id)
        req_dt = _parse_iso_dt(scheduled_for)
        if req_dt is not None:
            # Conflict check across active schedules for same recruiter or candidate
            existing_scheds = conn.execute(
                select(db.interview_schedules).where(
                    db.interview_schedules.c.status.in_(["proposed", "confirmed", "rescheduled"]),
                    (db.interview_schedules.c.recruiter_id == app_row["recruiter_id"])
                    | (db.interview_schedules.c.learner_id == app_row["learner_id"]),
                )
            ).mappings().all()
            req_end = req_dt + timedelta(minutes=duration_minutes)
            for ex in existing_scheds:
                ex_dt = _parse_iso_dt(ex["scheduled_for"])
                if ex_dt is None:
                    continue
                ex_end = ex_dt + timedelta(minutes=int(ex["duration_minutes"] or 30))
                if req_dt < ex_end and ex_dt < req_end:
                    raise Conflict(f"Scheduling conflict with existing interview {ex['id']} at {ex['scheduled_for']}.")

        sched_id = f"SCH-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.interview_schedules.insert().values(
                id=sched_id,
                application_id=application_id,
                recruiter_id=app_row["recruiter_id"],
                learner_id=app_row["learner_id"],
                scheduled_for=scheduled_for,
                duration_minutes=duration_minutes,
                format=fmt,
                status="proposed",
                meeting_note=payload.get("meeting_note"),
            )
        )
        _notify(
            conn,
            recipient_id=app_row["learner_id"],
            recipient_role="learner",
            kind="interview_scheduled",
            title="Interview Scheduled",
            body=f"Interview proposed for {app_row['title']} at {scheduled_for} ({fmt}).",
            link_path="/learner",
        )
        return {"data": {"schedule_id": sched_id, "status": "proposed", "scheduled_for": scheduled_for, "duration_minutes": duration_minutes, "format": fmt}}, 201


@recruitment_pro_api.patch("/schedules/<schedule_id>")
def update_schedule(schedule_id: str):
    payload = request.get_json(silent=True) or {}
    next_status = str(payload.get("status", "")).strip()
    if next_status not in {"confirmed", "rescheduled", "cancelled"}:
        raise BadRequest("status must be confirmed, rescheduled, or cancelled.")
    with _engine().begin() as conn:
        sched = conn.execute(select(db.interview_schedules).where(db.interview_schedules.c.id == schedule_id)).mappings().one_or_none()
        if sched is None:
            raise NotFound("Schedule not found.")
        _get_application_or_404(conn, sched["application_id"], access_mode="participant")
        new_time = str(payload.get("scheduled_for") or sched["scheduled_for"]).strip()
        conn.execute(
            db.interview_schedules.update()
            .where(db.interview_schedules.c.id == schedule_id)
            .values(status=next_status, scheduled_for=new_time, meeting_note=payload.get("meeting_note", sched["meeting_note"]))
        )
        return {"data": {"schedule_id": schedule_id, "status": next_status, "scheduled_for": new_time}}


@recruitment_pro_api.get("/schedules/<schedule_id>/ics")
def download_schedule_ics(schedule_id: str):
    with _engine().connect() as conn:
        sched = conn.execute(select(db.interview_schedules).where(db.interview_schedules.c.id == schedule_id)).mappings().one_or_none()
        if sched is None:
            raise NotFound("Schedule not found.")
        _get_application_or_404(conn, sched["application_id"], access_mode="participant")
        dt = _parse_iso_dt(sched["scheduled_for"]) or datetime.now(timezone.utc)
        dt_end = dt + timedelta(minutes=int(sched["duration_minutes"] or 30))
        fmt_dt = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ics = "\r\n".join([
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Beyond Binary 2.0//Interview Scheduler//EN",
            "BEGIN:VEVENT",
            f"UID:{schedule_id}@beyondbinary.local",
            f"DTSTART:{fmt_dt(dt)}",
            f"DTEND:{fmt_dt(dt_end)}",
            f"SUMMARY:Beyond Binary Interview ({sched['format']})",
            f"DESCRIPTION:Local schedule {schedule_id} (status: {sched['status']})",
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ])
        return Response(ics, mimetype="text/calendar", headers={"Content-Disposition": f"attachment; filename={schedule_id}.ics"})


@recruitment_pro_api.get("/applications/<application_id>/messages")
def list_messages(application_id: str):
    with _engine().connect() as conn:
        _get_application_or_404(conn, application_id, access_mode="participant")
        rows = [
            {
                "message_id": r["id"],
                "sender_role": r["sender_role"],
                "sender_id": r["sender_id"],
                "body": r["body"],
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.recruitment_messages).where(db.recruitment_messages.c.application_id == application_id).order_by(db.recruitment_messages.c.created_at)
            ).mappings()
        ]
        return {"data": rows}


@recruitment_pro_api.post("/applications/<application_id>/messages")
def send_message(application_id: str):
    payload = request.get_json(silent=True) or {}
    sender_role = str(payload.get("sender_role", "")).strip()
    if sender_role not in {"recruiter", "learner"}:
        raise BadRequest("sender_role must be 'recruiter' or 'learner'.")
    user = current_auth_user()
    if user is not None and user["role"] != "admin" and user["role"] != sender_role:
        raise Forbidden("sender_role must match authenticated user role.")
    sender_id = str(payload.get("sender_id", "")).strip()
    body = str(payload.get("body", "")).strip()
    if not sender_id or not body:
        raise BadRequest("sender_id and body are required.")

    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id, access_mode="participant")
        msg_id = f"MSG-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.recruitment_messages.insert().values(
                id=msg_id,
                application_id=application_id,
                sender_role=sender_role,
                sender_id=sender_id,
                body=body[:2000],
            )
        )
        recipient = app_row["learner_id"] if sender_role == "recruiter" else app_row["recruiter_id"]
        recipient_role = "learner" if sender_role == "recruiter" else "recruiter"
        _notify(
            conn,
            recipient_id=recipient,
            recipient_role=recipient_role,
            kind="recruitment_message",
            title=f"New message on {app_row['title']}",
            body=body[:140],
            link_path="/learner" if recipient_role == "learner" else "/recruiter",
        )
        return {"data": {"message_id": msg_id, "sender_role": sender_role, "sender_id": sender_id, "body": body[:2000]}}, 201


@recruitment_pro_api.post("/messages/<message_id>/report")
def report_message_abuse(message_id: str):
    payload = request.get_json(silent=True) or {}
    reason = str(payload.get("reason", "")).strip() or "inappropriate_content"
    with _engine().begin() as conn:
        msg = conn.execute(select(db.recruitment_messages).where(db.recruitment_messages.c.id == message_id)).mappings().one_or_none()
        if msg is None:
            raise NotFound("Message not found.")
        _get_application_or_404(conn, msg["application_id"], access_mode="participant")
        aud_id = f"AUD-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=aud_id,
                actor_id=str(payload.get("reporter_id", "participant")),
                action="recruitment_message_reported",
                target_id=message_id,
                outcome="flagged",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"application_id": msg["application_id"], "reason": reason[:300]},
            )
        )
        return {"data": {"report_id": aud_id, "message_id": message_id, "status": "flagged"}}, 201


@recruitment_pro_api.post("/applications/<application_id>/offer")
def extend_offer(application_id: str):
    payload = request.get_json(silent=True) or {}
    salary = int(payload.get("salary_offered", 0))
    start_date = str(payload.get("start_date", "")).strip()
    if salary <= 0 or not start_date:
        raise BadRequest("Valid salary_offered and start_date are required.")
    init_status = str(payload.get("status", "extended")).strip()
    if init_status not in {"draft", "extended"}:
        raise BadRequest("status must be 'draft' or 'extended'.")

    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id)
        existing = conn.execute(select(db.job_offers.c.id).where(db.job_offers.c.application_id == application_id)).scalar_one_or_none()
        if existing:
            raise BadRequest("Offer already exists for this application.")
        offer_id = f"OFR-{uuid.uuid4().hex[:10]}"
        terms = dict(payload.get("terms") or {})
        terms["is_demo_offer"] = True
        if payload.get("expires_at"):
            terms["expires_at"] = str(payload["expires_at"])
        conn.execute(
            db.job_offers.insert().values(
                id=offer_id,
                application_id=application_id,
                recruiter_id=app_row["recruiter_id"],
                learner_id=app_row["learner_id"],
                salary_offered=salary,
                currency=str(payload.get("currency", "INR")),
                start_date=start_date,
                terms_json=terms,
                status=init_status,
            )
        )
        if init_status == "extended":
            _notify(
                conn,
                recipient_id=app_row["learner_id"],
                recipient_role="learner",
                kind="job_offer",
                title=f"Offer Received: {app_row['title']}",
                body=f"Offer extended ({salary} {payload.get('currency', 'INR')}) starting {start_date}.",
                link_path="/learner",
            )
        return {"data": {"offer_id": offer_id, "application_id": application_id, "status": init_status, "salary_offered": salary, "is_demo_offer": True}}, 201


@recruitment_pro_api.patch("/offers/<offer_id>")
def respond_offer(offer_id: str):
    payload = request.get_json(silent=True) or {}
    status = str(payload.get("status", "")).strip()
    if status not in {"extended", "accepted", "declined", "withdrawn"}:
        raise BadRequest("status must be 'extended', 'accepted', 'declined', or 'withdrawn'.")
    with _engine().begin() as conn:
        offer = conn.execute(select(db.job_offers).where(db.job_offers.c.id == offer_id)).mappings().one_or_none()
        if offer is None:
            raise NotFound("Offer not found.")
        if status in {"accepted", "declined"}:
            learner_id = _validate_learner(payload.get("learner_id"))
            if offer["learner_id"] != learner_id:
                raise Forbidden("Only the candidate can accept or decline this offer.")
        else:
            # Recruiter / admin issuing draft or withdrawing offer
            _get_application_or_404(conn, offer["application_id"], access_mode="recruiter")
        conn.execute(db.job_offers.update().where(db.job_offers.c.id == offer_id).values(status=status))
        return {"data": {"offer_id": offer_id, "status": status}}


@recruitment_pro_api.post("/applications/<application_id>/rejection-feedback")
def issue_rejection_feedback(application_id: str):
    payload = request.get_json(silent=True) or {}
    summary = str(payload.get("summary", "")).strip()
    if not summary:
        raise BadRequest("Constructive summary is required.")

    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id)
        pg = build_proof_graph(conn, learner_id=app_row["learner_id"])
        missing_skills = payload.get("missing_skills") or [b["skill_id"] for b in pg["blockers"][:3]]
        recommended = payload.get("recommended_actions") or [
            f"Close gap on {b['skill_name']} via /roadmap and re-assess at /assessment."
            for b in pg["blockers"][:3]
        ]
        fb_id = f"REJ-{uuid.uuid4().hex[:10]}"
        existing = conn.execute(select(db.rejection_feedback.c.id).where(db.rejection_feedback.c.application_id == application_id)).scalar_one_or_none()
        if existing:
            conn.execute(
                db.rejection_feedback.update()
                .where(db.rejection_feedback.c.id == existing)
                .values(summary=summary[:1000], missing_skills=missing_skills, recommended_actions=recommended)
            )
            fb_id = existing
        else:
            conn.execute(
                db.rejection_feedback.insert().values(
                    id=fb_id,
                    application_id=application_id,
                    recruiter_id=app_row["recruiter_id"],
                    learner_id=app_row["learner_id"],
                    summary=summary[:1000],
                    missing_skills=missing_skills,
                    recommended_actions=recommended,
                )
            )
        _notify(
            conn,
            recipient_id=app_row["learner_id"],
            recipient_role="learner",
            kind="rejection_feedback",
            title=f"Actionable Feedback: {app_row['title']}",
            body=summary[:180],
            link_path="/roadmap",
        )
        return {
            "data": {
                "feedback_id": fb_id,
                "application_id": application_id,
                "summary": summary[:1000],
                "missing_skills": missing_skills,
                "recommended_actions": recommended,
            }
        }, 201


@recruitment_pro_api.get("/applications/<application_id>/dossier")
def get_application_dossier(application_id: str):
    """Unified Applicant Dossier combining pipeline, scorecards, schedules, messages, offer, and rejection feedback."""
    with _engine().connect() as conn:
        app_row = _get_application_or_404(conn, application_id, access_mode="participant")
        user = current_auth_user()
        hide_private_notes = bool(user and user["role"] == "learner")
        pipe = conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id == application_id)).mappings().one_or_none()
        scorecards = [dict(r) for r in conn.execute(select(db.interview_scorecards).where(db.interview_scorecards.c.application_id == application_id)).mappings()]
        schedules = [dict(r) for r in conn.execute(select(db.interview_schedules).where(db.interview_schedules.c.application_id == application_id)).mappings()]
        messages = [dict(r) for r in conn.execute(select(db.recruitment_messages).where(db.recruitment_messages.c.application_id == application_id).order_by(db.recruitment_messages.c.created_at)).mappings()]
        offer = conn.execute(select(db.job_offers).where(db.job_offers.c.application_id == application_id)).mappings().one_or_none()
        rej = conn.execute(select(db.rejection_feedback).where(db.rejection_feedback.c.application_id == application_id)).mappings().one_or_none()
        return {
            "data": {
                "application_id": application_id,
                "posting_id": app_row["posting_id"],
                "posting_title": app_row["title"],
                "learner_id": app_row["learner_id"],
                "pipeline_stage": pipe["stage"] if pipe else "applied",
                "collaboration_notes": [] if hide_private_notes else (pipe["collaboration_notes"] if pipe else []),
                "scorecards": [] if hide_private_notes else [{"scorecard_id": s["id"], "overall_recommendation": s["overall_recommendation"], "evidence_reasons": s["evidence_reasons"], "rubric_scores": s["rubric_scores"]} for s in scorecards],
                "schedules": [{"schedule_id": s["id"], "scheduled_for": s["scheduled_for"], "duration_minutes": s["duration_minutes"], "format": s["format"], "status": s["status"]} for s in schedules],
                "messages": [{"message_id": m["id"], "sender_role": m["sender_role"], "body": m["body"]} for m in messages],
                "offer": {"offer_id": offer["id"], "salary_offered": offer["salary_offered"], "currency": offer["currency"], "start_date": offer["start_date"], "status": offer["status"]} if offer and (not hide_private_notes or offer["status"] != "draft") else None,
                "rejection_feedback": {"summary": rej["summary"], "missing_skills": rej["missing_skills"], "recommended_actions": rej["recommended_actions"]} if rej else None,
            }
        }


@recruitment_pro_api.get("/applications/<application_id>/dossier/export")
def export_application_dossier(application_id: str):
    """Authorized Recruiter-only export combining Proof Graph, Receipts, Freshness & Scorecards."""
    with _engine().connect() as conn:
        app_row = _get_application_or_404(conn, application_id, access_mode="recruiter")
        pg = build_proof_graph(conn, learner_id=app_row["learner_id"])
        pipe = conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id == application_id)).mappings().one_or_none()
        scorecards = [dict(r) for r in conn.execute(select(db.interview_scorecards).where(db.interview_scorecards.c.application_id == application_id)).mappings()]
        return {
            "data": {
                "application_id": application_id,
                "posting_title": app_row["title"],
                "candidate_id": app_row["learner_id"],
                "pipeline_stage": pipe["stage"] if pipe else "applied",
                "proof_summary": pg["summary"],
                "freshness_queue": pg["freshness_queue"][:5],
                "blockers": pg["blockers"],
                "scorecards": [{"scorecard_id": s["id"], "overall_recommendation": s["overall_recommendation"], "evidence_reasons": s["evidence_reasons"]} for s in scorecards],
                "privacy_notice": "Authorized recruiter dossier export; contains confirmed evidence summaries without raw personal documents.",
            }
        }


@recruitment_pro_api.get("/learners/<learner_id>/recruitment-inbox")
def get_learner_recruitment_inbox(learner_id: str):
    """Centralized Learner Recruitment Inbox: applications, stages, schedules, messages, offers & rejection feedback."""
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        apps = [
            dict(r)
            for r in conn.execute(
                select(db.job_applications, db.postings.c.title, db.postings.c.location, db.postings.c.work_mode)
                .select_from(db.job_applications.join(db.postings, db.job_applications.c.posting_id == db.postings.c.id))
                .where(db.job_applications.c.learner_id == learner_id)
                .order_by(db.job_applications.c.created_at.desc())
            ).mappings()
        ]
        app_ids = [a["id"] for a in apps]
        pipes = {r["application_id"]: r["stage"] for r in conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id.in_(app_ids))).mappings()} if app_ids else {}
        scheds_by_app: dict[str, list[dict[str, Any]]] = {}
        if app_ids:
            for s in conn.execute(select(db.interview_schedules).where(db.interview_schedules.c.application_id.in_(app_ids))).mappings():
                scheds_by_app.setdefault(s["application_id"], []).append({
                    "schedule_id": s["id"],
                    "scheduled_for": s["scheduled_for"],
                    "duration_minutes": s["duration_minutes"],
                    "format": s["format"],
                    "status": s["status"],
                })
        msgs_by_app: dict[str, list[dict[str, Any]]] = {}
        if app_ids:
            for m in conn.execute(select(db.recruitment_messages).where(db.recruitment_messages.c.application_id.in_(app_ids)).order_by(db.recruitment_messages.c.created_at)).mappings():
                msgs_by_app.setdefault(m["application_id"], []).append({
                    "message_id": m["id"],
                    "sender_role": m["sender_role"],
                    "body": m["body"],
                    "created_at": m["created_at"].isoformat() if hasattr(m["created_at"], "isoformat") else str(m["created_at"]),
                })
        offers_by_app = {
            r["application_id"]: {
                "offer_id": r["id"],
                "salary_offered": r["salary_offered"],
                "currency": r["currency"],
                "start_date": r["start_date"],
                "status": r["status"],
                "is_demo_offer": bool((r.get("terms_json") or {}).get("is_demo_offer", True)),
            }
            for r in conn.execute(select(db.job_offers).where(db.job_offers.c.learner_id == learner_id, db.job_offers.c.status != "draft")).mappings()
        }
        rej_by_app = {
            r["application_id"]: {
                "summary": r["summary"],
                "missing_skills": r["missing_skills"],
                "recommended_actions": r["recommended_actions"],
            }
            for r in conn.execute(select(db.rejection_feedback).where(db.rejection_feedback.c.learner_id == learner_id)).mappings()
        }

        items = [
            {
                "application_id": a["id"],
                "posting_id": a["posting_id"],
                "title": a["title"],
                "location": a["location"],
                "work_mode": a["work_mode"],
                "status": a["status"],
                "pipeline_stage": pipes.get(a["id"], "applied"),
                "schedules": scheds_by_app.get(a["id"], []),
                "messages": msgs_by_app.get(a["id"], []),
                "offer": offers_by_app.get(a["id"]),
                "rejection_feedback": rej_by_app.get(a["id"]),
                "created_at": a["created_at"].isoformat() if hasattr(a["created_at"], "isoformat") else str(a["created_at"]),
            }
            for a in apps
        ]
        return {
            "data": {
                "learner_id": learner_id,
                "applications_count": len(items),
                "pending_offers_count": sum(1 for i in items if i["offer"] and i["offer"]["status"] == "extended"),
                "upcoming_interviews_count": sum(len([s for s in i["schedules"] if s["status"] in {"proposed", "confirmed"}]) for i in items),
                "applications": items,
            }
        }


@recruitment_pro_api.get("/recruiters/<recruiter_id>/ats-export")
def export_ats_compatible(recruiter_id: str):
    """Export ATS-compatible candidate & pipeline summary for authorized recruiter."""
    _validate_recruiter(recruiter_id)
    with _engine().connect() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                select(
                    db.job_applications.c.id.label("application_id"),
                    db.job_applications.c.posting_id,
                    db.postings.c.title.label("job_title"),
                    db.job_applications.c.learner_id,
                    db.job_applications.c.status,
                )
                .select_from(db.job_applications.join(db.postings, db.job_applications.c.posting_id == db.postings.c.id))
                .where(db.postings.c.recruiter_id == recruiter_id)
            ).mappings()
        ]
        return {
            "data": {
                "schema_version": "beyond-binary-ats-v1",
                "recruiter_id": recruiter_id,
                "records_count": len(rows),
                "candidates": rows,
            }
        }


@recruitment_pro_api.post("/recruiters/<recruiter_id>/webhooks/test")
def test_signed_recruitment_webhook(recruiter_id: str):
    """Generate HMAC-SHA256 signed recruitment webhook payload, persist delivery log & return adapter status."""
    import hashlib
    import hmac
    import json

    _validate_recruiter(recruiter_id)
    payload = request.get_json(silent=True) or {}
    event_type = str(payload.get("event_type", "candidate.stage_changed")).strip()
    simulate_fail = bool(payload.get("simulate_failure", False))
    body_str = json.dumps({"event": event_type, "recruiter_id": recruiter_id, "sample": True}, sort_keys=True)
    sig = hmac.new(b"beyond-binary-webhook-demo-secret", body_str.encode("utf-8"), hashlib.sha256).hexdigest()
    log_id = f"WHK-{uuid.uuid4().hex[:10]}"
    outcome = "failed" if simulate_fail else "delivered"
    with _engine().begin() as conn:
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=log_id,
                actor_id=recruiter_id,
                action="WEBHOOK_DELIVERY",
                target_id=event_type,
                outcome=outcome,
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"signature_header": f"sha256={sig}", "payload": body_str, "attempts": 1},
            )
        )
    return {
        "data": {
            "delivery_id": log_id,
            "recruiter_id": recruiter_id,
            "event_type": event_type,
            "status": outcome,
            "signature_header": f"sha256={sig}",
            "signed_payload": body_str,
            "delivery_mode": "local_signed_preview",
            "external_adapters": {"email_smtp": "configured_externally", "slack_webhook": "configured_externally"},
        }
    }


@recruitment_pro_api.get("/recruiters/<recruiter_id>/webhooks/logs")
def list_webhook_logs(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    with _engine().connect() as conn:
        rows = [
            {
                "delivery_id": r["id"],
                "event_type": r["target_id"],
                "status": r["outcome"],
                "details": r["context_json"] or {},
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.admin_audit_logs)
                .where(db.admin_audit_logs.c.actor_id == recruiter_id, db.admin_audit_logs.c.action == "WEBHOOK_DELIVERY")
                .order_by(db.admin_audit_logs.c.created_at.desc())
                .limit(25)
            ).mappings()
        ]
        return {"data": rows}


@recruitment_pro_api.post("/recruiters/<recruiter_id>/webhooks/retry/<delivery_id>")
def retry_webhook_delivery(recruiter_id: str, delivery_id: str):
    _validate_recruiter(recruiter_id)
    with _engine().begin() as conn:
        row = conn.execute(
            select(db.admin_audit_logs).where(db.admin_audit_logs.c.id == delivery_id, db.admin_audit_logs.c.actor_id == recruiter_id)
        ).mappings().one_or_none()
        if row is None:
            raise NotFound("Webhook delivery log not found.")
        ctx = dict(row["context_json"] or {})
        ctx["attempts"] = int(ctx.get("attempts", 1)) + 1
        conn.execute(db.admin_audit_logs.update().where(db.admin_audit_logs.c.id == delivery_id).values(outcome="delivered", context_json=ctx))
        return {"data": {"delivery_id": delivery_id, "status": "delivered", "attempts": ctx["attempts"]}}


@recruitment_pro_api.post("/applications/<application_id>/disclose-identity")
def disclose_candidate_identity(application_id: str):
    """Audited authorized identity disclosure out of blind-review mode."""
    payload = request.get_json(silent=True) or {}
    rationale = str(payload.get("rationale", "")).strip()
    if not rationale:
        raise BadRequest("rationale is required for audited identity disclosure.")
    with _engine().begin() as conn:
        app_row = _get_application_or_404(conn, application_id, access_mode="recruiter")
        learner = conn.execute(
            select(db.learners.c.id, db.learners.c.name, db.learners.c.institution)
            .where(db.learners.c.id == app_row["learner_id"])
        ).mappings().one_or_none()
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=f"AUD-{uuid.uuid4().hex[:12]}",
                actor_id=app_row["recruiter_id"],
                action="disclose_candidate_identity",
                target_id=application_id,
                outcome="disclosed",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={"learner_id": app_row["learner_id"], "rationale": rationale[:300]},
            )
        )
        return {
            "data": {
                "application_id": application_id,
                "learner_id": app_row["learner_id"],
                "name": learner["name"] if learner else app_row["learner_id"],
                "institution": learner["institution"] if learner else None,
                "audit_logged": True,
            }
        }
