"""Reusable RAG context-building interface for future Phase 7 chatbot integration."""
from __future__ import annotations

from typing import Any
import json
from sqlalchemy import select, text
from sqlalchemy.engine import Connection

from backend.models import schema as db
from backend.services.claim_verifier import classify_learner_claims, list_project_defences


def build_resume_rag_context(
    conn: Connection,
    *,
    resume_id: str,
    learner_id: str,
    role_id: str | None = None,
) -> dict[str, Any] | None:
    """
    Build sanitized, learner-authorized structured context for future RAG answers.

    Excludes raw resume text, personal identifiers, assessment answer keys,
    passwords, and credentials.
    """
    analysis = conn.execute(
        select(
            db.resumes.c.id,
            db.resumes.c.learner_id,
            db.resumes.c.language,
            db.resumes.c.target_role_id,
            db.resumes.c.overall_score,
            db.resumes.c.score_breakdown,
            db.resumes.c.recommendations,
            db.resumes.c.algorithm_version,
            db.resumes.c.created_at,
        )
        .select_from(db.resumes.join(db.learners, db.resumes.c.learner_id == db.learners.c.id))
        .where(
            db.resumes.c.id == resume_id,
            db.resumes.c.learner_id == learner_id,
            db.learners.c.is_mock.is_(True),
        )
    ).mappings().one_or_none()

    if analysis is None:
        return None

    claimed_skills = [
        dict(r)
        for r in conn.execute(
            select(db.resume_skills.c.skill_id, db.skills.c.name, db.resume_skills.c.status)
            .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
            .where(db.resume_skills.c.resume_id == resume_id)
            .order_by(db.resume_skills.c.skill_id)
        ).mappings()
    ]

    effective_role_id = role_id or analysis["target_role_id"]
    role_match = None
    role_requirements: list[dict[str, Any]] = []
    if effective_role_id:
        match_row = conn.execute(
            select(
                db.resume_role_matches.c.role_id,
                db.resume_role_matches.c.score,
                db.resume_role_matches.c.matched_skills,
                db.resume_role_matches.c.missing_skills,
                db.resume_role_matches.c.breakdown,
                db.resume_role_matches.c.recommendations,
            ).where(
                db.resume_role_matches.c.resume_id == resume_id,
                db.resume_role_matches.c.role_id == effective_role_id,
            )
        ).mappings().one_or_none()
        if match_row:
            role_match = dict(match_row)

        role_requirements = [
            dict(r)
            for r in conn.execute(
                select(db.requirements.c.skill_id, db.skills.c.name, db.requirements.c.min_level)
                .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
                .where(db.requirements.c.role_id == effective_role_id)
                .order_by(db.requirements.c.skill_id)
            ).mappings()
        ]

    return {
        "context_type": "authorized_learner_resume_summary",
        "resume_id": analysis["id"],
        "learner_id": analysis["learner_id"],
        "language": analysis["language"],
        "target_role_id": effective_role_id,
        "overall_score": analysis["overall_score"],
        "algorithm_version": analysis["algorithm_version"],
        "claimed_skills": claimed_skills,
        "role_requirements": role_requirements,
        "role_match": role_match,
        "score_breakdown": analysis["score_breakdown"],
        "recommendations": analysis["recommendations"],
        "privacy_scope": "private_learner_context_only",
    }


def build_learner_rag_context(
    conn: Connection,
    *,
    learner_id: str,
    role_id: str | None = None,
) -> dict[str, Any] | None:
    """
    Build combined, learner-authorized RAG context across Phase 2 (resume claims)
    and Phase 3 (demonstrated skills, assessment summaries, progression).

    Excludes hidden answer keys, grading secrets, and raw submissions.
    """
    learner = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
        .where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if learner is None or not learner["is_mock"]:
        return None

    onboarding_prefs: dict[str, Any] | None = None
    try:
        pref_row = conn.execute(
            text("SELECT payload_json FROM onboarding_preferences WHERE learner_id = :lid"),
            {"lid": learner_id},
        ).mappings().one_or_none()
        if pref_row and pref_row.get("payload_json"):
            onboarding_prefs = json.loads(pref_row["payload_json"])
    except Exception:
        onboarding_prefs = None

    profile_id = (onboarding_prefs or {}).get("profile_id", "")
    is_exploratory = profile_id in {"beginner", "complete_beginner", "school_student"} or (
        (onboarding_prefs or {}).get("experience_level") == "none"
    )
    effective_role = role_id or (None if is_exploratory else learner["target_role"])

    demonstrated = [
        dict(r)
        for r in conn.execute(
            select(
                db.learner_skills.c.skill_id,
                db.skills.c.name,
                db.learner_skills.c.estimated_level,
                db.learner_skills.c.confidence,
                db.learner_skills.c.evidence_count,
                db.learner_skills.c.explanation,
            )
            .select_from(db.learner_skills.join(db.skills, db.learner_skills.c.skill_id == db.skills.c.id))
            .where(db.learner_skills.c.learner_id == learner_id)
            .order_by(db.learner_skills.c.skill_id)
        ).mappings()
    ]

    recent_progress = [
        {
            **dict(r),
            "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
        }
        for r in conn.execute(
            select(
                db.progress.c.skill_id,
                db.progress.c.level,
                db.progress.c.confidence,
                db.progress.c.explanation,
                db.progress.c.created_at,
            )
            .where(db.progress.c.learner_id == learner_id)
            .order_by(db.progress.c.created_at.desc())
            .limit(10)
        ).mappings()
    ]

    latest_resume = conn.execute(
        select(db.resumes.c.id)
        .where(db.resumes.c.learner_id == learner_id)
        .order_by(db.resumes.c.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    resume_ctx = (
        build_resume_rag_context(conn, resume_id=latest_resume, learner_id=learner_id, role_id=effective_role)
        if latest_resume
        else None
    )

    demonstrated_by_id = {d["skill_id"]: d for d in demonstrated}
    role_reqs: list[dict[str, Any]] = []
    missing_or_gap_skills: list[dict[str, Any]] = []
    if effective_role:
        for req in conn.execute(
            select(db.requirements.c.skill_id, db.skills.c.name, db.requirements.c.min_level)
            .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
            .where(db.requirements.c.role_id == effective_role)
            .order_by(db.requirements.c.skill_id)
        ).mappings():
            d = dict(req)
            role_reqs.append(d)
            demo = demonstrated_by_id.get(d["skill_id"])
            cur_lvl = demo["estimated_level"] if demo else 0
            if cur_lvl < d["min_level"]:
                missing_or_gap_skills.append({
                    "skill_id": d["skill_id"],
                    "name": d["name"],
                    "required_level": d["min_level"],
                    "demonstrated_level": cur_lvl,
                })

    try:
        cl_summary = classify_learner_claims(conn, learner_id)
        defences = list_project_defences(conn, learner_id)
        claim_to_evidence = {
            "claims": cl_summary.get("claims", [])[:20],
            "artifacts_count": len(cl_summary.get("artifacts", [])),
            "artifacts": [
                {
                    "artifact_id": a["artifact_id"],
                    "type": a["artifact_type"],
                    "title": a["title"],
                    "status": a["verification_status"],
                    "claimed_skills": a["claimed_skills"],
                }
                for a in cl_summary.get("artifacts", [])[:8]
            ],
            "project_defences": [
                {
                    "defence_id": d["defence_id"],
                    "project_title": d["project_title"],
                    "status": d["status"],
                    "receipt_id": d["receipt_id"],
                }
                for d in defences[:5]
            ],
        }
    except Exception:
        claim_to_evidence = None

    return {
        "context_type": "authorized_learner_assessment_and_resume_summary",
        "learner_id": learner_id,
        "target_role_id": effective_role,
        "onboarding_preferences": onboarding_prefs,
        "demonstrated_skills": demonstrated,
        "recent_progression": recent_progress,
        "role_requirements": role_reqs,
        "skills_needing_improvement": missing_or_gap_skills,
        "latest_resume_context": resume_ctx,
        "claim_to_evidence_summary": claim_to_evidence,
        "privacy_scope": "private_learner_context_only",
    }


def build_roadmap_rag_context(
    conn: Connection,
    *,
    learner_id: str,
    roadmap_id: str | None = None,
    gap_report: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Build Phase 4 authorized RAG context with skill gaps, prerequisites, and weekly roadmap."""
    base = build_learner_rag_context(conn, learner_id=learner_id)
    if base is None:
        return None

    roadmap_row = None
    if roadmap_id:
        roadmap_row = conn.execute(
            select(db.roadmaps).where(db.roadmaps.c.id == roadmap_id, db.roadmaps.c.learner_id == learner_id)
        ).mappings().one_or_none()
    else:
        roadmap_row = conn.execute(
            select(db.roadmaps)
            .where(db.roadmaps.c.learner_id == learner_id)
            .order_by(db.roadmaps.c.created_at.desc())
            .limit(1)
        ).mappings().first()

    roadmap_summary = None
    if roadmap_row:
        completed_activities = [
            dict(r)
            for r in conn.execute(
                select(db.roadmap_progress.c.activity_id, db.roadmap_progress.c.skill_id, db.roadmap_progress.c.status)
                .where(db.roadmap_progress.c.roadmap_id == roadmap_row["id"])
            ).mappings()
        ]
        roadmap_summary = {
            "source_id": roadmap_row["id"],
            "role_id": roadmap_row["role_id"],
            "version": roadmap_row["version"],
            "weekly_hours": roadmap_row["weekly_hours"],
            "readiness_snapshot": roadmap_row["readiness_snapshot"],
            "ordered_skills": roadmap_row["skill_dependencies"],
            "weeks": roadmap_row["weeks"],
            "completion_state": completed_activities,
        }

    return {
        **base,
        "context_type": "authorized_learner_career_roadmap_context",
        "gap_analysis": gap_report,
        "active_roadmap": roadmap_summary,
    }


def build_credential_rag_context(conn: Connection, *, learner_id: str) -> dict[str, Any] | None:
    """Extend authorized RAG context with credential eligibility & active credentials (never private keys)."""
    from backend.services.credential_eligibility import evaluate_learner_eligibility

    base = build_learner_rag_context(conn, learner_id=learner_id)
    if base is None:
        return None

    elig = evaluate_learner_eligibility(conn, learner_id=learner_id)
    active_creds = [
        dict(r)
        for r in conn.execute(
            select(
                db.credentials.c.id.label("credential_id"),
                db.credentials.c.skill_id,
                db.credentials.c.proficiency_level,
                db.credentials.c.public_key_id,
                db.verification.c.revoked,
            )
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.learner_id == learner_id)
            .order_by(db.credentials.c.issued_at.desc())
        ).mappings()
    ]

    return {
        **base,
        "context_type": "authorized_learner_credential_passport_context",
        "credential_eligibility": elig,
        "issued_credentials": active_creds,
    }


def build_recruitment_rag_context(conn: Connection, *, learner_id: str) -> dict[str, Any] | None:
    """Extend authorized RAG context with job postings, skill demand, and applications."""
    base = build_credential_rag_context(conn, learner_id=learner_id)
    if base is None:
        return None

    active_jobs = [
        dict(r)
        for r in conn.execute(
            select(
                db.postings.c.id.label("job_id"),
                db.postings.c.title,
                db.postings.c.role_id,
                db.postings.c.location,
                db.postings.c.work_mode,
                db.postings.c.salary_min,
                db.postings.c.salary_max,
            )
            .where(db.postings.c.status == "active")
            .order_by(db.postings.c.id)
            .limit(20)
        ).mappings()
    ]
    apps = [
        dict(r)
        for r in conn.execute(
            select(db.job_applications.c.id, db.job_applications.c.posting_id, db.job_applications.c.status)
            .where(db.job_applications.c.learner_id == learner_id)
        ).mappings()
    ]

    # Beyond Binary 2.0: Proof Graph summary, Evidence Receipts & Proof Freshness for Binary Evidence Copilot
    from backend.algorithms.proof_graph import build_proof_graph
    from backend.services.evidence_receipts import list_learner_receipts

    pg = build_proof_graph(conn, learner_id=learner_id)
    receipts = list_learner_receipts(conn, learner_id=learner_id, limit=5)

    # Sanitized Phase 3 Learning & Interview summaries (never includes hidden answer keys or rubrics)
    completed_mods = [
        dict(r)
        for r in conn.execute(
            select(
                db.learner_module_progress.c.module_id,
                db.learner_module_progress.c.status,
                db.learner_module_progress.c.score,
            )
            .where(db.learner_module_progress.c.learner_id == learner_id)
            .limit(30)
        ).mappings()
    ]
    recent_interviews = [
        dict(r)
        for r in conn.execute(
            select(
                db.interview_sessions.c.id,
                db.interview_sessions.c.status,
                db.interview_sessions.c.language,
                db.interview_sessions.c.report_json,
            )
            .where(db.interview_sessions.c.learner_id == learner_id)
            .order_by(db.interview_sessions.c.created_at.desc())
            .limit(5)
        ).mappings()
    ]
    completed_iv = [
        iv for iv in recent_interviews
        if iv["status"] == "completed" and isinstance(iv.get("report_json"), dict)
    ]
    iv_scores = [
        float(iv["report_json"]["average_rubric_score"])
        for iv in completed_iv
        if iv["report_json"].get("average_rubric_score") is not None
    ]
    iv_improvements = []
    for iv in completed_iv:
        for area in iv["report_json"].get("improvement_areas") or []:
            if area not in iv_improvements:
                iv_improvements.append(area)

    return {
        **base,
        "context_type": "authorized_learner_full_career_context",
        "available_demo_jobs": active_jobs,
        "applications": apps,
        "proof_graph_summary": pg["summary"],
        "proof_blockers": pg["blockers"][:5],
        "freshness_alerts": [f for f in pg["freshness_queue"] if f["needs_reassessment"]][:3],
        "learning_progress_summary": {
            "completed_modules_count": sum(1 for m in completed_mods if m["status"] == "completed"),
            "in_progress_modules_count": sum(1 for m in completed_mods if m["status"] == "in_progress"),
            "recent_module_ids": [m["module_id"] for m in completed_mods[:5]],
        },
        "interview_summary": {
            "completed_interviews_count": len(completed_iv),
            "average_rubric_score": round(sum(iv_scores) / len(iv_scores), 2) if iv_scores else None,
            "focus_improvement_areas": iv_improvements[:4],
        },
        "recent_evidence_receipts": [
            {
                "receipt_id": r["receipt_id"],
                "skill_id": r["skill_id"],
                "source_type": r["source_type"],
                "proficiency_level": r["proficiency_level"],
                "confidence_interval": r["confidence_interval"],
            }
            for r in receipts
        ],
    }
