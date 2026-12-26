"""Placement Officer Dashboard: consent-based student records, readiness analytics, skill heatmaps, campus drives & nominations."""
from __future__ import annotations

import csv
import io
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, Response, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.algorithms.skill_gap_engine import analyze_role_skill_gap
from backend.middleware.auth import enforce_learner_ownership, enforce_placement_officer
from backend.models import schema as db

placement_api = Blueprint("placement", __name__, url_prefix="/api/placement")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any, *, check_owner: bool = True) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id.")
    if check_owner:
        enforce_learner_ownership(raw)
    return raw


def _ensure_demo_officer(conn) -> str:
    existing = conn.execute(select(db.placement_officers.c.id).limit(1)).scalar_one_or_none()
    if existing:
        return existing
    officer_id = "PO01"
    conn.execute(
        db.placement_officers.insert().values(
            id=officer_id,
            user_id=None,
            institution_name="Hubballi Institute of Technology (Demo)",
            display_name="Placement Cell Officer",
            department="Training & Placements",
            is_mock=True,
        )
    )
    return officer_id


@placement_api.get("/consent/<learner_id>")
def get_placement_consent(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        row = conn.execute(select(db.placement_consents).where(db.placement_consents.c.learner_id == learner_id)).mappings().one_or_none()
        if row is None:
            return {
                "data": {
                    "learner_id": learner_id,
                    "consent_granted": False,
                    "share_resumes": False,
                    "share_readiness": False,
                    "institution_name": "Hubballi Institute of Technology (Demo)",
                }
            }
        return {
            "data": {
                "learner_id": row["learner_id"],
                "consent_granted": bool(row["consent_granted"]),
                "share_resumes": bool(row["share_resumes"]),
                "share_readiness": bool(row["share_readiness"]),
                "institution_name": row["institution_name"],
            }
        }


@placement_api.put("/consent/<learner_id>")
def update_placement_consent(learner_id: str):
    _validate_learner(learner_id)
    payload = request.get_json(silent=True) or {}
    consent = bool(payload.get("consent_granted", False))
    share_resumes = bool(payload.get("share_resumes", False)) if consent else False
    share_readiness = bool(payload.get("share_readiness", True)) if consent else False
    institution = str(payload.get("institution_name", "Hubballi Institute of Technology (Demo)")).strip()[:120]

    with _engine().begin() as conn:
        learner = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
        if not learner:
            raise NotFound("Learner not found.")
        now = datetime.now(timezone.utc)
        existing = conn.execute(select(db.placement_consents.c.id).where(db.placement_consents.c.learner_id == learner_id)).scalar_one_or_none()
        if existing:
            conn.execute(
                db.placement_consents.update()
                .where(db.placement_consents.c.id == existing)
                .values(
                    institution_name=institution,
                    consent_granted=consent,
                    share_resumes=share_resumes,
                    share_readiness=share_readiness,
                    updated_at=now,
                )
            )
        else:
            conn.execute(
                db.placement_consents.insert().values(
                    id=f"PCON-{uuid.uuid4().hex[:10]}",
                    learner_id=learner_id,
                    institution_name=institution,
                    consent_granted=consent,
                    share_resumes=share_resumes,
                    share_readiness=share_readiness,
                    updated_at=now,
                )
            )
        return {
            "data": {
                "learner_id": learner_id,
                "institution_name": institution,
                "consent_granted": consent,
                "share_resumes": share_resumes,
                "share_readiness": share_readiness,
            }
        }


@placement_api.get("/dashboard")
def placement_dashboard():
    """Consent-gated cohort readiness analytics, department breakdown & skill heatmap with institution isolation."""
    enforce_placement_officer()
    dept_filter = (request.args.get("department") or "").strip().lower()
    inst_filter = (request.args.get("institution") or "").strip()
    try:
        min_readiness = float(request.args.get("min_readiness", "0"))
    except ValueError:
        min_readiness = 0.0

    with _engine().begin() as conn:
        officer_id = _ensure_demo_officer(conn)
        officer = conn.execute(select(db.placement_officers).where(db.placement_officers.c.id == officer_id)).mappings().one_or_none()
        allowed_institution = officer["institution_name"] if officer else "Hubballi Institute of Technology (Demo)"
        if inst_filter and inst_filter.lower() != allowed_institution.lower():
            raise Forbidden("Cross-institution access denied: officer is restricted to their own institution.")

        consents = {
            r["learner_id"]: dict(r)
            for r in conn.execute(
                select(db.placement_consents).where(
                    db.placement_consents.c.consent_granted.is_(True),
                    db.placement_consents.c.institution_name == allowed_institution,
                )
            ).mappings()
        }
        skills_list = [dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()]
        skills_by_id = {s["id"]: s for s in skills_list}
        edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()]
        kg = SkillKnowledgeGraph(skills_by_id, edges)
        roles_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.roles)).mappings()}
        reqs_by_role: dict[str, list[dict[str, Any]]] = {}
        for r in conn.execute(
            select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level, db.skills.c.name)
            .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
        ).mappings():
            reqs_by_role.setdefault(r["role_id"], []).append(dict(r))

        student_records: list[dict[str, Any]] = []
        heatmap_counts: dict[str, dict[str, int]] = {}
        dept_buckets: dict[str, list[float]] = {}
        readiness_dist = {"ready_75_plus": 0, "developing_45_74": 0, "foundational_under_45": 0}
        creds_total = 0

        for lid, c_row in sorted(consents.items()):
            learner = conn.execute(select(db.learners).where(db.learners.c.id == lid)).mappings().one_or_none()
            if not learner:
                continue
            prof_json = learner.get("profile") if isinstance(learner.get("profile"), dict) else {}
            dept = str(prof_json.get("department") or prof_json.get("branch") or "Computer Science")
            if dept_filter and dept_filter not in dept.lower():
                continue

            ev = {
                r["skill_id"]: dict(r)
                for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == lid)).mappings()
            }
            for sid, ev_row in ev.items():
                lvl = int(ev_row["estimated_level"])
                bucket = heatmap_counts.setdefault(sid, {"skill_id": sid, "name": skills_by_id.get(sid, {}).get("name", sid), "l1": 0, "l2": 0, "l3_plus": 0})
                if lvl >= 3:
                    bucket["l3_plus"] += 1
                elif lvl == 2:
                    bucket["l2"] += 1
                elif lvl == 1:
                    bucket["l1"] += 1

            target_role = learner["target_role"] or "J01"
            readiness_pct = 0.0
            if c_row["share_readiness"] and target_role in roles_by_id:
                gap = analyze_role_skill_gap(
                    role=roles_by_id[target_role],
                    required_skills=reqs_by_role.get(target_role, []),
                    demonstrated_profiles=ev,
                    provisional_only_skills=set(),
                    resume_claimed_skills=set(),
                    graph=kg,
                )
                readiness_pct = float(gap["confirmed_readiness"])
            if readiness_pct < min_readiness:
                continue

            cred_cnt = len(list(conn.execute(select(db.credentials.c.id).where(db.credentials.c.learner_id == lid)).scalars()))
            creds_total += cred_cnt
            if readiness_pct >= 75.0:
                readiness_dist["ready_75_plus"] += 1
            elif readiness_pct >= 45.0:
                readiness_dist["developing_45_74"] += 1
            else:
                readiness_dist["foundational_under_45"] += 1
            dept_buckets.setdefault(dept, []).append(readiness_pct)

            student_records.append({
                "learner_id": lid,
                "institution_name": c_row["institution_name"],
                "department": dept,
                "target_role": target_role,
                "confirmed_readiness_pct": readiness_pct,
                "verified_skills_count": sum(1 for v in ev.values() if int(v["estimated_level"]) >= 1),
                "verified_credentials_count": cred_cnt,
                "share_resumes": bool(c_row["share_resumes"]),
            })

        total_learners = len(list(conn.scalars(select(db.learners.c.id).where(db.learners.c.is_mock.is_(True)))))
        avg_readiness = round(sum(s["confirmed_readiness_pct"] for s in student_records) / len(student_records), 1) if student_records else 0.0

        return {
            "data": {
                "officer_id": officer_id,
                "institution_name": allowed_institution,
                "consent_guardrail": "Only learners who explicitly granted placement consent for this institution appear in this dashboard.",
                "cohort_analytics": {
                    "consenting_students_count": len(student_records),
                    "non_consenting_excluded_count": max(0, total_learners - len(consents)),
                    "average_confirmed_readiness_pct": avg_readiness,
                    "verified_credentials_total": creds_total,
                    "readiness_distribution": readiness_dist,
                },
                "department_analytics": [
                    {"department": d, "students_count": len(vals), "average_readiness_pct": round(sum(vals) / len(vals), 1)}
                    for d, vals in sorted(dept_buckets.items())
                ],
                "training_recommendations": [
                    f"Prioritize {h['name']} ({h['skill_id']}) workshops for students below Level 2."
                    for h in sorted(heatmap_counts.values(), key=lambda x: x["l2"] + x["l3_plus"])[:3]
                ],
                "student_records": student_records,
                "skill_heatmap": sorted(heatmap_counts.values(), key=lambda x: x["skill_id"]),
            }
        }


@placement_api.patch("/nominations/<nomination_id>")
def update_nomination_status(nomination_id: str):
    enforce_placement_officer()
    payload = request.get_json(silent=True) or {}
    status = str(payload.get("status", "")).strip()
    if status not in {"nominated", "shortlisted", "selected", "withdrawn", "exception_review"}:
        raise BadRequest("Invalid nomination status.")
    with _engine().begin() as conn:
        nom = conn.execute(select(db.drive_nominations).where(db.drive_nominations.c.id == nomination_id)).mappings().one_or_none()
        if nom is None:
            raise NotFound("Nomination not found.")
        conn.execute(db.drive_nominations.update().where(db.drive_nominations.c.id == nomination_id).values(status=status))
        return {"data": {"nomination_id": nomination_id, "status": status}}


def _csv_safe(val: Any) -> str:
    s = str(val if val is not None else "")
    if s and s[0] in ("=", "+", "-", "@"):
        return "'" + s
    return s


@placement_api.get("/export.csv")
def export_placement_csv():
    """Consent-gated CSV export for Placement Officers (never exports non-consenting students)."""
    dash = placement_dashboard()["data"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["learner_id", "institution_name", "department", "target_role", "confirmed_readiness_pct", "verified_skills_count", "verified_credentials_count"])
    for r in dash["student_records"]:
        writer.writerow([
            _csv_safe(r["learner_id"]),
            _csv_safe(r["institution_name"]),
            _csv_safe(r["department"]),
            _csv_safe(r["target_role"]),
            r["confirmed_readiness_pct"],
            r["verified_skills_count"],
            r["verified_credentials_count"],
        ])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=placement-cohort-report.csv"})


@placement_api.get("/drives")
def list_campus_drives():
    enforce_placement_officer()
    with _engine().begin() as conn:
        _ensure_demo_officer(conn)
        drives = [dict(r) for r in conn.execute(select(db.campus_drives).order_by(db.campus_drives.c.created_at.desc())).mappings()]
        noms_by_drive: dict[str, list[dict[str, Any]]] = {}
        for n in conn.execute(select(db.drive_nominations)).mappings():
            noms_by_drive.setdefault(n["drive_id"], []).append({
                "nomination_id": n["id"],
                "learner_id": n["learner_id"],
                "readiness_score": n["readiness_score"],
                "justification": n["justification"],
                "status": n["status"],
            })
        return {
            "data": [
                {
                    "drive_id": d["id"],
                    "organization_name": d["organization_name"],
                    "role_id": d["role_id"],
                    "title": d["title"],
                    "drive_date": d["drive_date"],
                    "min_readiness": d["min_readiness"],
                    "status": d["status"],
                    "nominations": noms_by_drive.get(d["id"], []),
                }
                for d in drives
            ]
        }


@placement_api.post("/drives")
def create_campus_drive():
    enforce_placement_officer()
    payload = request.get_json(silent=True) or {}
    org_name = str(payload.get("organization_name", "")).strip()
    role_id = str(payload.get("role_id", "")).strip()
    title = str(payload.get("title", "")).strip()
    drive_date = str(payload.get("drive_date", "")).strip()
    if not org_name or not _ROLE_RE.fullmatch(role_id) or not title or not drive_date:
        raise BadRequest("organization_name, valid role_id, title, and drive_date are required.")

    with _engine().begin() as conn:
        officer_id = _ensure_demo_officer(conn)
        role_exists = conn.execute(select(db.roles.c.id).where(db.roles.c.id == role_id)).scalar_one_or_none()
        if not role_exists:
            raise NotFound("Role not found.")
        drive_id = f"DRV-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.campus_drives.insert().values(
                id=drive_id,
                officer_id=officer_id,
                organization_name=org_name[:120],
                role_id=role_id,
                title=title[:140],
                drive_date=drive_date,
                min_readiness=float(payload.get("min_readiness", 50.0)),
                status="active",
                details_json=payload.get("details") or {},
            )
        )
        return {"data": {"drive_id": drive_id, "title": title[:140], "status": "active"}}, 201


@placement_api.post("/drives/<drive_id>/nominate")
def nominate_student_for_drive(drive_id: str):
    enforce_placement_officer()
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"), check_owner=False)
    justification = str(payload.get("justification", "")).strip()

    with _engine().begin() as conn:
        officer_id = _ensure_demo_officer(conn)
        drive = conn.execute(select(db.campus_drives).where(db.campus_drives.c.id == drive_id)).mappings().one_or_none()
        if drive is None:
            raise NotFound("Campus drive not found.")

        consent = conn.execute(
            select(db.placement_consents).where(
                db.placement_consents.c.learner_id == learner_id,
                db.placement_consents.c.consent_granted.is_(True),
            )
        ).mappings().one_or_none()
        if consent is None:
            raise Forbidden("Cannot nominate student without explicit placement consent.")

        skills_list = [dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()]
        skills_by_id = {s["id"]: s for s in skills_list}
        edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()]
        kg = SkillKnowledgeGraph(skills_by_id, edges)
        role_row = conn.execute(select(db.roles).where(db.roles.c.id == drive["role_id"])).mappings().one()
        reqs = [
            dict(r)
            for r in conn.execute(
                select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level, db.skills.c.name)
                .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
                .where(db.requirements.c.role_id == drive["role_id"])
            ).mappings()
        ]
        ev = {
            r["skill_id"]: dict(r)
            for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
        }
        gap = analyze_role_skill_gap(
            role=dict(role_row),
            required_skills=reqs,
            demonstrated_profiles=ev,
            provisional_only_skills=set(),
            resume_claimed_skills=set(),
            graph=kg,
        )
        readiness_pct = float(gap["confirmed_readiness"])
        auto_just = justification or f"Confirmed readiness {readiness_pct}% for {role_row['title']}."
        nom_id = f"NOM-{uuid.uuid4().hex[:10]}"
        conn.execute(
            db.drive_nominations.insert().values(
                id=nom_id,
                drive_id=drive_id,
                learner_id=learner_id,
                officer_id=officer_id,
                readiness_score=readiness_pct,
                justification=auto_just[:500],
                status="nominated",
            )
        )
        conn.execute(
            db.notifications.insert().values(
                id=f"NOTIF-{uuid.uuid4().hex[:12]}",
                recipient_id=learner_id,
                recipient_role="learner",
                kind="campus_nomination",
                title=f"Nominated for {drive['title']}",
                body=auto_just[:200],
                link_path="/learner",
                is_read=False,
            )
        )
        return {"data": {"nomination_id": nom_id, "drive_id": drive_id, "learner_id": learner_id, "readiness_score": readiness_pct, "status": "nominated"}}, 201
