"""REST API endpoints for recruitment, job matching, applications, shortlisting, and skill demand analytics."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import delete, select
from werkzeug.exceptions import BadRequest, Conflict, Forbidden, NotFound

from backend.algorithms.candidate_search import (
    build_candidate_inverted_index,
    format_candidate_card,
    parse_recruiter_query,
)
from backend.algorithms.job_matching import compute_job_compatibility
from backend.middleware.auth import (
    current_auth_user,
    enforce_learner_ownership,
    enforce_recruiter_ownership,
)
from backend.models import schema as db
from backend.services.skill_demand import compute_skill_demand_analytics

recruitment_api = Blueprint("recruitment", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_SKILL_RE = re.compile(r"S[0-9]{2}")
_JOB_RE = re.compile(r"(?:JOB[0-9]{2}|JOB-[0-9a-f]{10})")
_REC_RE = re.compile(r"(?:REC[0-9]{2}|REC-[0-9a-f]{8})")
_APP_RE = re.compile(r"APP-[0-9a-f]{12}")
_SL_RE = re.compile(r"SL-[0-9a-f]{12}")
_WORK_MODES = {"remote", "hybrid", "onsite"}
_EMP_TYPES = {"full_time", "part_time", "internship", "contract"}
_APP_STATES = {"submitted", "under_review", "shortlisted", "interview_requested", "closed", "withdrawn"}


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any, *, check_owner: bool = True) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format.")
    if check_owner:
        enforce_learner_ownership(raw)
    return raw


def _validate_job(raw: str) -> str:
    if not _JOB_RE.fullmatch(raw):
        raise BadRequest("Invalid job ID format.")
    return raw


def _validate_recruiter(raw: Any, *, check_owner: bool = True) -> str:
    if not isinstance(raw, str) or not _REC_RE.fullmatch(raw):
        raise BadRequest("Invalid recruiter_id format.")
    if check_owner:
        enforce_recruiter_ownership(raw)
    return raw


def _validate_skill(raw: str) -> str:
    if not _SKILL_RE.fullmatch(raw):
        raise BadRequest("Invalid skill_id format.")
    return raw


def _load_recruitment_state(conn):
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()
    }
    postings = [dict(r) for r in conn.execute(select(db.postings).order_by(db.postings.c.id)).mappings()]
    reqs_by_posting: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(select(db.posting_skills)).mappings():
        reqs_by_posting.setdefault(r["posting_id"], []).append(dict(r))

    orgs_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.organizations)).mappings()}
    prefs_by_learner = {r["learner_id"]: dict(r) for r in conn.execute(select(db.learner_preferences)).mappings()}

    # Confirmed vs provisional skills per mock learner
    mock_learners = {
        r["id"]: dict(r)
        for r in conn.execute(
            select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
            .where(db.learners.c.is_mock.is_(True))
        ).mappings()
    }

    eval_statuses: dict[tuple[str, str], set[str]] = {}
    for r in conn.execute(
        select(db.sessions.c.learner_id, db.assignments.c.skill_id, db.feedback.c.rubric)
        .select_from(
            db.attempts.join(db.sessions, db.attempts.c.session_id == db.sessions.c.id)
            .join(db.assignments, db.attempts.c.assignment_id == db.assignments.c.id)
            .join(db.feedback, db.feedback.c.attempt_id == db.attempts.c.id)
        )
    ).mappings():
        st = (r["rubric"] or {}).get("review_status", "evaluated")
        eval_statuses.setdefault((r["learner_id"], r["skill_id"]), set()).add(st)

    provisional_by_learner: dict[str, set[str]] = {}
    for (lid, sid), statuses in eval_statuses.items():
        if statuses and statuses.issubset({"limited_confidence_fallback", "pending_ai_review_fallback"}):
            provisional_by_learner.setdefault(lid, set()).add(sid)

    confirmed_levels_by_learner: dict[str, dict[str, int]] = {}
    confirmed_counts_by_learner: dict[str, dict[str, int]] = {}
    for r in conn.execute(select(db.learner_skills)).mappings():
        lid, sid = r["learner_id"], r["skill_id"]
        if sid in provisional_by_learner.get(lid, set()):
            continue
        confirmed_levels_by_learner.setdefault(lid, {})[sid] = int(r["estimated_level"])
        confirmed_counts_by_learner.setdefault(lid, {})[sid] = int(r["evidence_count"])

    # Latest resume claims per learner
    resume_claims_by_learner: dict[str, set[str]] = {}
    latest_resume_by_learner: dict[str, str] = {}
    for r in conn.execute(select(db.resumes.c.id, db.resumes.c.learner_id).order_by(db.resumes.c.created_at.desc())).mappings():
        latest_resume_by_learner.setdefault(r["learner_id"], r["id"])
    for lid, rid in latest_resume_by_learner.items():
        resume_claims_by_learner[lid] = set(
            conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == rid))
        )

    # Active (non-revoked, non-expired) credentials only
    now = datetime.now(timezone.utc)
    active_creds_by_learner: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for r in conn.execute(
        select(db.credentials, db.verification.c.revoked)
        .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
        .where(db.verification.c.revoked.is_(False))
    ).mappings():
        exp = r["expires_at"]
        if exp is not None:
            exp_dt = exp if hasattr(exp, "tzinfo") and exp.tzinfo else (
                datetime.fromisoformat(str(exp).replace("Z", "+00:00")) if isinstance(exp, str) else exp.replace(tzinfo=timezone.utc)
            )
            if now > exp_dt:
                continue
        entry = {
            "credential_id": r["id"],
            "skill_id": r["skill_id"],
            "proficiency_level": r["proficiency_level"],
            "public_key_id": r["public_key_id"],
            "verification_url": f"/api/verify/{r['id']}",
            "status": "valid_and_active",
        }
        active_creds_by_learner.setdefault(r["learner_id"], {}).setdefault(r["skill_id"], []).append(entry)

    return {
        "skills_by_id": skills_by_id,
        "postings": postings,
        "reqs_by_posting": reqs_by_posting,
        "orgs_by_id": orgs_by_id,
        "prefs_by_learner": prefs_by_learner,
        "mock_learners": mock_learners,
        "confirmed_levels": confirmed_levels_by_learner,
        "confirmed_counts": confirmed_counts_by_learner,
        "provisional": provisional_by_learner,
        "resume_claims": resume_claims_by_learner,
        "active_creds": active_creds_by_learner,
    }


def _serialize_job(p: dict[str, Any], reqs: list[dict[str, Any]], org: dict[str, Any] | None) -> dict[str, Any]:
    created_at = p["created_at"].isoformat() if hasattr(p["created_at"], "isoformat") else str(p["created_at"])
    return {
        "id": p["id"],
        "recruiter_id": p["recruiter_id"],
        "org_id": p["org_id"],
        "organization": org["name"] if org else None,
        "role_id": p["role_id"],
        "title": p["title"],
        "description": p["description"],
        "employment_type": p["employment_type"],
        "work_mode": p["work_mode"],
        "location": p["location"],
        "experience_note": p["experience_note"],
        "salary_min": p["salary_min"],
        "salary_max": p["salary_max"],
        "currency": p["currency"],
        "salary_period": p["salary_period"],
        "status": p["status"],
        "is_fictional_demo": p["is_fictional_demo"],
        "requirements": [
            {"skill_id": r["skill_id"], "min_level": r["min_level"], "requirement_type": r["requirement_type"]}
            for r in sorted(reqs, key=lambda x: x["skill_id"])
        ],
        "created_at": created_at,
    }


def _is_discoverable(lid: str, prefs_by_learner: dict[str, dict[str, Any]]) -> bool:
    pref = prefs_by_learner.get(lid)
    return True if pref is None else bool(pref["discoverable"])


@recruitment_api.get("/jobs")
def list_jobs():
    role_id = request.args.get("role_id")
    skill_id = request.args.get("skill_id")
    location = request.args.get("location")
    work_mode = request.args.get("work_mode")
    emp_type = request.args.get("employment_type")
    status_filter = request.args.get("status", "active")
    q = (request.args.get("q") or "").strip().lower()

    if role_id and not _ROLE_RE.fullmatch(role_id):
        raise BadRequest("Invalid role_id.")
    if skill_id and not _SKILL_RE.fullmatch(skill_id):
        raise BadRequest("Invalid skill_id.")

    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        items = []
        for p in st["postings"]:
            if status_filter != "all" and p["status"] != status_filter:
                continue
            if role_id and p["role_id"] != role_id:
                continue
            if location and location.lower() not in p["location"].lower():
                continue
            if work_mode and p["work_mode"] != work_mode:
                continue
            if emp_type and p["employment_type"] != emp_type:
                continue
            if q and q not in p["title"].lower() and q not in p["description"].lower():
                continue
            reqs = st["reqs_by_posting"].get(p["id"], [])
            if skill_id and not any(r["skill_id"] == skill_id for r in reqs):
                continue
            items.append(_serialize_job(p, reqs, st["orgs_by_id"].get(p["org_id"])))
        return {"data": items, "meta": {"total": len(items), "fictional_demo_data": True}}


@recruitment_api.post("/jobs")
def create_job():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    recruiter_id = _validate_recruiter(payload.get("recruiter_id"))
    role_id = payload.get("role_id")
    if not isinstance(role_id, str) or not _ROLE_RE.fullmatch(role_id):
        raise BadRequest("Invalid role_id.")
    title = str(payload.get("title", "")).strip()
    description = str(payload.get("description", "")).strip()
    if not title or not description:
        raise BadRequest("title and description are required.")

    emp_type = payload.get("employment_type", "full_time")
    work_mode = payload.get("work_mode", "hybrid")
    if emp_type not in _EMP_TYPES or work_mode not in _WORK_MODES:
        raise BadRequest("Invalid employment_type or work_mode.")

    smin = payload.get("salary_min")
    smax = payload.get("salary_max")
    if isinstance(smin, bool) or isinstance(smax, bool) or not isinstance(smin, int) or not isinstance(smax, int):
        raise BadRequest("salary_min and salary_max must be integers.")
    if smin < 0 or smax < smin:
        raise BadRequest("Invalid salary range.")

    reqs = payload.get("requirements", [])
    if not isinstance(reqs, list) or not reqs:
        raise BadRequest("At least one skill requirement is required.")

    with _engine().begin() as conn:
        rec = conn.execute(select(db.recruiters).where(db.recruiters.c.id == recruiter_id)).mappings().one_or_none()
        if rec is None or not rec["is_mock"]:
            raise NotFound("Recruiter not found.")
        if conn.execute(select(db.roles.c.id).where(db.roles.c.id == role_id)).scalar_one_or_none() is None:
            raise NotFound("Job role not found.")

        job_id = f"JOB-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.postings.insert().values(
                id=job_id,
                recruiter_id=recruiter_id,
                org_id=rec["org_id"],
                role_id=role_id,
                title=title,
                description=description,
                employment_type=emp_type,
                work_mode=work_mode,
                location=str(payload.get("location", "Remote")),
                experience_note=str(payload.get("experience_note", "Fresher welcome")),
                salary_min=smin,
                salary_max=smax,
                currency=str(payload.get("currency", "INR")),
                salary_period=str(payload.get("salary_period", "year")),
                status="active",
                is_fictional_demo=True,
            )
        )
        seen_sk: set[str] = set()
        for r in reqs:
            if not isinstance(r, dict):
                raise BadRequest("Each requirement must be an object.")
            sk_id = _validate_skill(r.get("skill_id", ""))
            if sk_id in seen_sk:
                continue
            seen_sk.add(sk_id)
            min_lvl = r.get("min_level", 1)
            rtype = r.get("requirement_type", "required")
            if isinstance(min_lvl, bool) or not isinstance(min_lvl, int) or not (0 <= min_lvl <= 4):
                raise BadRequest("min_level must be 0..4.")
            if rtype not in {"required", "preferred"}:
                raise BadRequest("requirement_type must be 'required' or 'preferred'.")
            conn.execute(
                db.posting_skills.insert().values(
                    id=f"PR-{job_id}-{sk_id}", posting_id=job_id, skill_id=sk_id,
                    min_level=min_lvl, requirement_type=rtype,
                )
            )
        saved = dict(conn.execute(select(db.postings).where(db.postings.c.id == job_id)).mappings().one())
        saved_reqs = [dict(r) for r in conn.execute(select(db.posting_skills).where(db.posting_skills.c.posting_id == job_id)).mappings()]
        org = conn.execute(select(db.organizations).where(db.organizations.c.id == rec["org_id"])).mappings().one_or_none()
        return {"data": _serialize_job(saved, saved_reqs, dict(org) if org else None)}, 201


@recruitment_api.get("/jobs/<job_id>")
def get_job(job_id: str):
    _validate_job(job_id)
    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        p = next((x for x in st["postings"] if x["id"] == job_id), None)
        if p is None:
            raise NotFound("Job posting not found.")
        return {"data": _serialize_job(p, st["reqs_by_posting"].get(job_id, []), st["orgs_by_id"].get(p["org_id"]))}


@recruitment_api.patch("/jobs/<job_id>")
def update_job(job_id: str):
    _validate_job(job_id)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")
    recruiter_id = _validate_recruiter(payload.get("recruiter_id"))

    with _engine().begin() as conn:
        p = conn.execute(select(db.postings).where(db.postings.c.id == job_id)).mappings().one_or_none()
        if p is None:
            raise NotFound("Job posting not found.")
        if p["recruiter_id"] != recruiter_id:
            raise Forbidden("Only the owning recruiter may edit this posting.")
        enforce_recruiter_ownership(p["recruiter_id"], org_id=p["org_id"])

        updates: dict[str, Any] = {}
        for k in ("title", "description", "location", "experience_note"):
            if k in payload and isinstance(payload[k], str) and payload[k].strip():
                updates[k] = payload[k].strip()
        if "status" in payload:
            if payload["status"] not in {"active", "archived", "closed"}:
                raise BadRequest("Invalid status.")
            updates["status"] = payload["status"]
        if updates:
            conn.execute(db.postings.update().where(db.postings.c.id == job_id).values(**updates))
        saved = dict(conn.execute(select(db.postings).where(db.postings.c.id == job_id)).mappings().one())
        reqs = [dict(r) for r in conn.execute(select(db.posting_skills).where(db.posting_skills.c.posting_id == job_id)).mappings()]
        return {"data": _serialize_job(saved, reqs, None)}


@recruitment_api.delete("/jobs/<job_id>")
def archive_job(job_id: str):
    _validate_job(job_id)
    recruiter_id = request.args.get("recruiter_id") or ((request.get_json(silent=True) or {}).get("recruiter_id") if request.is_json else None)
    _validate_recruiter(recruiter_id)
    with _engine().begin() as conn:
        p = conn.execute(select(db.postings).where(db.postings.c.id == job_id)).mappings().one_or_none()
        if p is None:
            raise NotFound("Job posting not found.")
        if p["recruiter_id"] != recruiter_id:
            raise Forbidden("Only the owning recruiter may archive this posting.")
        enforce_recruiter_ownership(p["recruiter_id"], org_id=p["org_id"])
        conn.execute(db.postings.update().where(db.postings.c.id == job_id).values(status="archived"))
        return {"data": {"id": job_id, "status": "archived"}}


@recruitment_api.get("/jobs/<job_id>/candidates")
def get_job_candidates(job_id: str):
    _validate_job(job_id)
    blind_review = request.args.get("blind_review", "false").lower() == "true"
    active_creds_only = request.args.get("active_credentials_only", "false").lower() == "true"
    min_score = float(request.args.get("min_score", "0"))

    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        p = next((x for x in st["postings"] if x["id"] == job_id), None)
        if p is None:
            raise NotFound("Job posting not found.")
        enforce_recruiter_ownership(p["recruiter_id"], org_id=p["org_id"])
        reqs = st["reqs_by_posting"].get(job_id, [])

        candidates = []
        for lid, learner in st["mock_learners"].items():
            if not _is_discoverable(lid, st["prefs_by_learner"]):
                continue
            pref = st["prefs_by_learner"].get(lid)
            use_blind = blind_review or (bool(pref["blind_review"]) if pref else False)
            comp = compute_job_compatibility(
                job=p,
                requirements=reqs,
                confirmed_levels=st["confirmed_levels"].get(lid, {}),
                confirmed_evidence_counts=st["confirmed_counts"].get(lid, {}),
                provisional_skills=st["provisional"].get(lid, set()),
                resume_claimed_skills=st["resume_claims"].get(lid, set()),
                active_credentials_by_skill=st["active_creds"].get(lid, {}),
                skills_by_id=st["skills_by_id"],
            )
            if comp["overall_compatibility"] < min_score:
                continue
            if active_creds_only and not comp["relevant_active_credentials"]:
                continue
            candidates.append(
                format_candidate_card(
                    learner_id=lid,
                    target_role=learner["target_role"],
                    compatibility=comp,
                    confirmed_levels=st["confirmed_levels"].get(lid, {}),
                    active_credentials=st["active_creds"].get(lid, {}),
                    preferences=pref,
                    blind_review=use_blind,
                )
            )
        candidates.sort(key=lambda c: (-c["compatibility"]["overall_compatibility"], c["candidate_id"]))
        return {"data": candidates[:25], "meta": {"total_matching": len(candidates), "blind_review": blind_review}}


@recruitment_api.post("/recruiters/search")
def search_candidates():
    enforce_recruiter_ownership()
    payload = request.get_json(silent=True) or {}
    skill_ids = payload.get("skill_ids", [])
    blind_review = bool(payload.get("blind_review", False))
    active_creds_only = bool(payload.get("active_credentials_only", False))
    min_level = int(payload.get("min_level", 1))

    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        skill_idx, cred_idx = build_candidate_inverted_index(st["confirmed_levels"], st["active_creds"])
        candidate_ids = set(st["mock_learners"].keys())
        for sid in skill_ids:
            _validate_skill(sid)
            pool = cred_idx.get(sid, set()) if active_creds_only else skill_idx.get(sid, set())
            candidate_ids &= pool

        results = []
        for lid in sorted(candidate_ids):
            if not _is_discoverable(lid, st["prefs_by_learner"]):
                continue
            levels = st["confirmed_levels"].get(lid, {})
            if any(levels.get(sid, 0) < min_level for sid in skill_ids):
                continue
            pref = st["prefs_by_learner"].get(lid)
            use_blind = blind_review or (bool(pref["blind_review"]) if pref else False)
            results.append(
                format_candidate_card(
                    learner_id=lid,
                    target_role=st["mock_learners"][lid]["target_role"],
                    compatibility={"matched_filter_skills": skill_ids},
                    confirmed_levels=levels,
                    active_credentials=st["active_creds"].get(lid, {}),
                    preferences=pref,
                    blind_review=use_blind,
                )
            )
        return {"data": results, "meta": {"total": len(results)}}


@recruitment_api.post("/recruiters/query")
def query_candidates_nl():
    enforce_recruiter_ownership()
    payload = request.get_json(silent=True) or {}
    query_id = payload.get("query_id")
    raw_query = payload.get("query", "")

    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        if query_id:
            row = conn.execute(select(db.queries.c.need).where(db.queries.c.id == query_id)).scalar_one_or_none()
            if row is None:
                raise NotFound("Organizer recruiter query ID not found.")
            raw_query = row
        parsed = parse_recruiter_query(str(raw_query), st["skills_by_id"])
        skill_idx, _ = build_candidate_inverted_index(st["confirmed_levels"], st["active_creds"])
        matched_ids = set(st["mock_learners"].keys())
        for sid in parsed["filters"]["skill_ids"]:
            matched_ids &= skill_idx.get(sid, set())
        discoverable = [lid for lid in sorted(matched_ids) if _is_discoverable(lid, st["prefs_by_learner"])]
        return {"data": {"parsed": parsed, "matching_candidate_count": len(discoverable), "candidate_ids": discoverable[:25]}}


@recruitment_api.get("/learners/<learner_id>/job-matches")
def get_learner_job_matches(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        if learner_id not in st["mock_learners"]:
            raise NotFound("Learner not found.")
        matches = []
        for p in st["postings"]:
            if p["status"] != "active":
                continue
            reqs = st["reqs_by_posting"].get(p["id"], [])
            comp = compute_job_compatibility(
                job=p,
                requirements=reqs,
                confirmed_levels=st["confirmed_levels"].get(learner_id, {}),
                confirmed_evidence_counts=st["confirmed_counts"].get(learner_id, {}),
                provisional_skills=st["provisional"].get(learner_id, set()),
                resume_claimed_skills=st["resume_claims"].get(learner_id, set()),
                active_credentials_by_skill=st["active_creds"].get(learner_id, {}),
                skills_by_id=st["skills_by_id"],
            )
            matches.append({
                "job": _serialize_job(p, reqs, st["orgs_by_id"].get(p["org_id"])),
                "compatibility": comp,
            })
        matches.sort(key=lambda m: (-m["compatibility"]["overall_compatibility"], m["job"]["id"]))
        return {"data": {"learner_id": learner_id, "job_matches": matches}}


@recruitment_api.post("/jobs/<job_id>/apply")
def apply_to_job(job_id: str):
    _validate_job(job_id)
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    cover_note = str(payload.get("cover_note", ""))[:1000]

    with _engine().begin() as conn:
        p = conn.execute(select(db.postings).where(db.postings.c.id == job_id)).mappings().one_or_none()
        if p is None or p["status"] != "active":
            raise NotFound("Active job posting not found.")
        existing = conn.execute(
            select(db.job_applications.c.id).where(
                db.job_applications.c.posting_id == job_id,
                db.job_applications.c.learner_id == learner_id,
            )
        ).scalar_one_or_none()
        if existing:
            raise Conflict("Duplicate application for this job posting.")
        app_id = f"APP-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.job_applications.insert().values(
                id=app_id, posting_id=job_id, learner_id=learner_id,
                status="submitted", cover_note=cover_note, recruiter_notes=None,
            )
        )
        return {"data": {"application_id": app_id, "posting_id": job_id, "learner_id": learner_id, "status": "submitted"}}, 201


@recruitment_api.get("/learners/<learner_id>/applications")
def list_learner_applications(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        rows = [
            {
                **dict(r),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(db.job_applications).where(db.job_applications.c.learner_id == learner_id).order_by(db.job_applications.c.created_at.desc())
            ).mappings()
        ]
        return {"data": rows}


@recruitment_api.patch("/applications/<app_id>")
def update_application(app_id: str):
    if not _APP_RE.fullmatch(app_id):
        raise BadRequest("Invalid application ID.")
    payload = request.get_json(silent=True) or {}
    new_status = payload.get("status")
    if new_status not in _APP_STATES:
        raise BadRequest(f"Invalid application status; allowed: {sorted(_APP_STATES)}.")

    with _engine().begin() as conn:
        app_row = conn.execute(select(db.job_applications).where(db.job_applications.c.id == app_id)).mappings().one_or_none()
        if app_row is None:
            raise NotFound("Application not found.")

        if new_status == "withdrawn":
            if payload.get("learner_id") != app_row["learner_id"]:
                raise Forbidden("Only the applicant learner can withdraw an application.")
            enforce_learner_ownership(app_row["learner_id"])
        else:
            posting = conn.execute(select(db.postings).where(db.postings.c.id == app_row["posting_id"])).mappings().one()
            if payload.get("recruiter_id") != posting["recruiter_id"]:
                raise Forbidden("Only the posting's owning recruiter can update application status.")
            enforce_recruiter_ownership(posting["recruiter_id"], org_id=posting["org_id"])

        updates: dict[str, Any] = {"status": new_status}
        if "recruiter_notes" in payload and payload.get("recruiter_id"):
            updates["recruiter_notes"] = str(payload["recruiter_notes"])[:1000]
        conn.execute(db.job_applications.update().where(db.job_applications.c.id == app_id).values(**updates))
        return {"data": {"application_id": app_id, "status": new_status}}


@recruitment_api.route("/recruiters/<recruiter_id>/shortlist", methods=["GET", "POST"])
def recruiter_shortlist(recruiter_id: str):
    _validate_recruiter(recruiter_id)
    with _engine().begin() as conn:
        if request.method == "GET":
            rows = [
                dict(r)
                for r in conn.execute(
                    select(db.recruiter_shortlists.c.id, db.recruiter_shortlists.c.posting_id,
                           db.recruiter_shortlists.c.learner_id, db.recruiter_shortlists.c.notes)
                    .where(db.recruiter_shortlists.c.recruiter_id == recruiter_id)
                ).mappings()
            ]
            return {"data": rows}

        payload = request.get_json(silent=True) or {}
        posting_id = _validate_job(payload.get("posting_id", ""))
        learner_id = _validate_learner(payload.get("learner_id"), check_owner=False)
        posting = conn.execute(select(db.postings).where(db.postings.c.id == posting_id)).mappings().one_or_none()
        if posting is None:
            raise NotFound("Job posting not found.")
        enforce_recruiter_ownership(recruiter_id, org_id=posting["org_id"])
        existing = conn.execute(
            select(db.recruiter_shortlists.c.id).where(
                db.recruiter_shortlists.c.recruiter_id == recruiter_id,
                db.recruiter_shortlists.c.posting_id == posting_id,
                db.recruiter_shortlists.c.learner_id == learner_id,
            )
        ).scalar_one_or_none()
        if existing:
            raise Conflict("Candidate is already shortlisted for this posting.")
        entry_id = f"SL-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.recruiter_shortlists.insert().values(
                id=entry_id, recruiter_id=recruiter_id, posting_id=posting_id,
                learner_id=learner_id, notes=str(payload.get("notes", ""))[:500],
            )
        )
        return {"data": {"id": entry_id, "recruiter_id": recruiter_id, "posting_id": posting_id, "learner_id": learner_id}}, 201


@recruitment_api.delete("/recruiters/<recruiter_id>/shortlist/<entry_id>")
def remove_shortlist(recruiter_id: str, entry_id: str):
    _validate_recruiter(recruiter_id)
    if not _SL_RE.fullmatch(entry_id):
        raise BadRequest("Invalid shortlist entry ID.")
    with _engine().begin() as conn:
        res = conn.execute(
            delete(db.recruiter_shortlists).where(
                db.recruiter_shortlists.c.id == entry_id,
                db.recruiter_shortlists.c.recruiter_id == recruiter_id,
            )
        )
        if res.rowcount == 0:
            raise NotFound("Shortlist entry not found.")
        return {"data": {"deleted": True, "id": entry_id}}


@recruitment_api.get("/analytics/skill-demand")
def get_skill_demand():
    role_filter = request.args.get("role_id")
    if role_filter and not _ROLE_RE.fullmatch(role_filter):
        raise BadRequest("Invalid role_id.")
    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        consenting_levels = {lid: lvls for lid, lvls in st["confirmed_levels"].items() if _is_discoverable(lid, st["prefs_by_learner"])}
        consenting_creds = {lid: cr for lid, cr in st["active_creds"].items() if _is_discoverable(lid, st["prefs_by_learner"])}
        return {
            "data": compute_skill_demand_analytics(
                skills_by_id=st["skills_by_id"],
                active_postings=st["postings"],
                posting_reqs_by_id=st["reqs_by_posting"],
                consenting_confirmed_levels=consenting_levels,
                consenting_active_creds=consenting_creds,
                role_filter=role_filter,
            )
        }


@recruitment_api.get("/analytics/skill-demand/<skill_id>")
def get_skill_demand_detail(skill_id: str):
    _validate_skill(skill_id)
    with _engine().connect() as conn:
        st = _load_recruitment_state(conn)
        if skill_id not in st["skills_by_id"]:
            raise NotFound("Skill not found.")
        consenting_levels = {lid: lvls for lid, lvls in st["confirmed_levels"].items() if _is_discoverable(lid, st["prefs_by_learner"])}
        consenting_creds = {lid: cr for lid, cr in st["active_creds"].items() if _is_discoverable(lid, st["prefs_by_learner"])}
        report = compute_skill_demand_analytics(
            skills_by_id=st["skills_by_id"],
            active_postings=st["postings"],
            posting_reqs_by_id=st["reqs_by_posting"],
            consenting_confirmed_levels=consenting_levels,
            consenting_active_creds=consenting_creds,
        )
        detail = next(s for s in report["skills"] if s["skill_id"] == skill_id)
        return {"data": {**detail, "scope": report["scope"], "active_organizations_count": report["active_organizations_count"]}}


@recruitment_api.patch("/learners/<learner_id>/sharing-preferences")
def update_sharing_preferences(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    with _engine().begin() as conn:
        if conn.execute(select(db.learners.c.id).where(db.learners.c.id == learner_id, db.learners.c.is_mock.is_(True))).scalar_one_or_none() is None:
            raise NotFound("Learner not found.")
        existing = conn.execute(select(db.learner_preferences).where(db.learner_preferences.c.learner_id == learner_id)).mappings().one_or_none()
        vals = {
            "discoverable": bool(payload.get("discoverable", existing["discoverable"] if existing else True)),
            "blind_review": bool(payload.get("blind_review", existing["blind_review"] if existing else False)),
            "expected_salary_min": payload.get("expected_salary_min", existing["expected_salary_min"] if existing else None),
            "expected_salary_max": payload.get("expected_salary_max", existing["expected_salary_max"] if existing else None),
            "preferred_locations": payload.get("preferred_locations", existing["preferred_locations"] if existing else []),
            "work_modes": payload.get("work_modes", existing["work_modes"] if existing else []),
            "employment_types": payload.get("employment_types", existing["employment_types"] if existing else []),
            "languages": payload.get("languages", existing["languages"] if existing else []),
        }
        if existing:
            conn.execute(db.learner_preferences.update().where(db.learner_preferences.c.learner_id == learner_id).values(**vals))
        else:
            conn.execute(db.learner_preferences.insert().values(id=f"LP-{uuid.uuid4().hex[:12]}", learner_id=learner_id, **vals))
        return {"data": {"learner_id": learner_id, **vals}}


@recruitment_api.get("/recruiters/<recruiter_id>/dashboard")
def get_recruiter_dashboard(recruiter_id: str):
    """Comprehensive Recruiter Control Centre with real persisted analytics, pipeline counts & blind-safe application rows."""
    _validate_recruiter(recruiter_id)
    blind_review = request.args.get("blind_review", "true").strip().lower() != "false"
    with _engine().connect() as conn:
        rec = conn.execute(select(db.recruiters).where(db.recruiters.c.id == recruiter_id)).mappings().one_or_none()
        if rec is None:
            raise NotFound("Recruiter not found.")

        postings = [
            dict(r)
            for r in conn.execute(
                select(db.postings).where(db.postings.c.org_id == rec["org_id"])
            ).mappings()
        ]
        posting_by_id = {p["id"]: p for p in postings}
        posting_ids = list(posting_by_id.keys())

        apps = [
            dict(r)
            for r in conn.execute(
                select(db.job_applications)
                .where(db.job_applications.c.posting_id.in_(posting_ids))
                .order_by(db.job_applications.c.created_at.desc())
            ).mappings()
        ] if posting_ids else []
        app_ids = [a["id"] for a in apps]

        pipes = {
            r["application_id"]: dict(r)
            for r in conn.execute(select(db.pipeline_stages).where(db.pipeline_stages.c.application_id.in_(app_ids))).mappings()
        } if app_ids else {}
        schedules = [
            dict(r)
            for r in conn.execute(
                select(db.interview_schedules).where(db.interview_schedules.c.recruiter_id == recruiter_id)
            ).mappings()
        ]
        offers = [
            dict(r)
            for r in conn.execute(
                select(db.job_offers).where(db.job_offers.c.recruiter_id == recruiter_id)
            ).mappings()
        ]
        msgs = [
            dict(r)
            for r in conn.execute(
                select(db.recruitment_messages)
                .where(db.recruitment_messages.c.application_id.in_(app_ids))
                .order_by(db.recruitment_messages.c.created_at.desc())
                .limit(20)
            ).mappings()
        ] if app_ids else []
        pools_cnt = len(list(conn.execute(select(db.talent_pools.c.id).where(db.talent_pools.c.recruiter_id == recruiter_id)).scalars()))
        searches_cnt = len(list(conn.execute(select(db.saved_searches.c.id).where(db.saved_searches.c.recruiter_id == recruiter_id)).scalars()))
        shortlists_cnt = len(list(conn.execute(select(db.recruiter_shortlists.c.id).where(db.recruiter_shortlists.c.recruiter_id == recruiter_id)).scalars()))

        by_stage: dict[str, int] = {}
        app_rows: list[dict[str, Any]] = []
        for a in apps:
            st = (pipes.get(a["id"]) or {}).get("stage") or (
                "shortlisted" if a["status"] == "shortlisted" else "applied"
            )
            by_stage[st] = by_stage.get(st, 0) + 1
            post = posting_by_id.get(a["posting_id"], {})
            from backend.services.blind_alias import opaque_blind_id
            app_rows.append({
                "application_id": a["id"],
                "posting_id": a["posting_id"],
                "posting_title": post.get("title", a["posting_id"]),
                "candidate_id": opaque_blind_id(a["learner_id"]) if blind_review else a["learner_id"],
                "learner_id": None if blind_review else a["learner_id"],
                "identity_masked": blind_review,
                "pipeline_stage": st,
                "application_status": a["status"],
                "created_at": a["created_at"].isoformat() if hasattr(a["created_at"], "isoformat") else str(a["created_at"]),
            })

        total_apps = len(apps)
        shortlisted_or_beyond = sum(
            cnt for stg, cnt in by_stage.items()
            if stg in {"shortlisted", "assessment", "technical_round", "interview", "final_review", "offer", "hired"}
        )
        hired_cnt = by_stage.get("hired", 0)
        return {
            "data": {
                "recruiter_id": recruiter_id,
                "org_id": rec["org_id"],
                "blind_review": blind_review,
                "kpis": {
                    "active_jobs_count": sum(1 for p in postings if p["status"] == "active"),
                    "archived_jobs_count": sum(1 for p in postings if p["status"] != "active"),
                    "applications_total": total_apps,
                    "shortlisted_count": max(shortlists_cnt, by_stage.get("shortlisted", 0)),
                    "awaiting_assessment_count": by_stage.get("assessment", 0) + by_stage.get("screening", 0),
                    "upcoming_schedules_count": sum(1 for s in schedules if s["status"] in {"proposed", "confirmed", "rescheduled"}),
                    "pending_offers_count": sum(1 for o in offers if o["status"] in {"draft", "extended"}),
                    "talent_pools_count": pools_cnt,
                    "saved_searches_count": searches_cnt,
                    "messages_count": len(msgs),
                },
                "pipeline_by_stage": by_stage,
                "conversion_rates": {
                    "denominator_applications": total_apps,
                    "shortlist_rate_pct": round((shortlisted_or_beyond / total_apps) * 100.0, 1) if total_apps else 0.0,
                    "hire_rate_pct": round((hired_cnt / total_apps) * 100.0, 1) if total_apps else 0.0,
                },
                "applications": app_rows,
                "recent_messages": [
                    {
                        "message_id": m["id"],
                        "application_id": m["application_id"],
                        "sender_role": m["sender_role"],
                        "body": m["body"],
                    }
                    for m in msgs[:8]
                ],
            }
        }


@recruitment_api.post("/applications/<application_id>/ranking-override")
def record_ranking_override(application_id: str):
    """Allow an authorized human recruiter to override matching rank with mandatory recorded rationale."""
    if not _APP_RE.fullmatch(application_id):
        raise BadRequest("Invalid application_id.")
    payload = request.get_json(silent=True) or {}
    reason = str(payload.get("reason", "")).strip()
    if not reason:
        raise BadRequest("A recorded human review reason is required for ranking override.")

    with _engine().begin() as conn:
        app_row = conn.execute(
            select(db.job_applications, db.postings.c.recruiter_id, db.postings.c.org_id)
            .select_from(db.job_applications.join(db.postings, db.job_applications.c.posting_id == db.postings.c.id))
            .where(db.job_applications.c.id == application_id)
        ).mappings().one_or_none()
        if app_row is None:
            raise NotFound("Application not found.")
        enforce_recruiter_ownership(app_row["recruiter_id"], org_id=app_row["org_id"])

        audit_id = f"AUD-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.admin_audit_logs.insert().values(
                id=audit_id,
                actor_id=app_row["recruiter_id"],
                action="human_ranking_override",
                target_id=application_id,
                outcome="recorded",
                correlation_id=uuid.uuid4().hex[:12],
                context_json={
                    "reason": reason[:600],
                    "override_priority": str(payload.get("override_priority", "manual_review"))[:60],
                },
            )
        )
        return {"data": {"audit_id": audit_id, "application_id": application_id, "reason": reason[:600], "human_reviewed": True}}, 201
