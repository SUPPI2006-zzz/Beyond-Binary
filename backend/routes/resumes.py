"""REST API endpoints for resume analysis, ATS compatibility, and role matching."""
from __future__ import annotations

import json
import re
import uuid
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import delete, select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound, RequestEntityTooLarge, UnsupportedMediaType

from backend.algorithms.ats_engine import (
    ALGORITHM_VERSION,
    ATSWeights,
    evaluate_role_compatibility,
    rank_all_roles,
)
from backend.algorithms.skill_extractor import ExtractedSkill, ExtractionResult, extract_resume_info
from backend.middleware.auth import enforce_learner_ownership
from backend.models import schema as db
from backend.services.document_parser import (
    MAX_UPLOAD_BYTES,
    DocumentValidationError,
    ParsedDocument,
    parse_direct_text,
    parse_ocr_document,
    parse_uploaded_file,
)
from backend.services.rag_context import build_resume_rag_context

resumes_api = Blueprint("resumes", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")
_RESUME_ID_RE = re.compile(r"RA-[0-9a-f]{12}")
_ALLOWED_LANGUAGES = {"en", "kn"}

_INTERFACE_MESSAGES = {
    "en": {
        "analysis_complete": "Resume analyzed successfully. Extracted skills are marked as resume_claimed and require practical assessment for verification.",
        "duplicate_found": "Identical resume and target role already analyzed for this learner; returning stored analysis.",
        "deleted": "Resume analysis deleted.",
    },
    "kn": {
        "analysis_complete": "ರೆಸ್ಯೂಮ್ ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಂಡಿದೆ. ಗುರುತಿಸಲಾದ ಕೌಶಲ್ಯಗಳು 'resume_claimed' ಆಗಿದ್ದು, ಪರಿಶೀಲನೆಗೆ ಪ್ರಾಯೋಗಿಕ ಪರೀಕ್ಷೆ ಅಗತ್ಯವಿದೆ.",
        "duplicate_found": "ಇದೇ ರೆಸ್ಯೂಮ್ ಮತ್ತು ಹುದ್ದೆಯ ವಿಶ್ಲೇಷಣೆ ಈಗಾಗಲೇ ಇದೆ; ಸಂಗ್ರಹಿಸಿದ ಫಲಿತಾಂಶವನ್ನು ನೀಡಲಾಗಿದೆ.",
        "deleted": "ರೆಸ್ಯೂಮ್ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಅಳಿಸಲಾಗಿದೆ.",
    },
}


def _engine():
    return current_app.extensions["database"]


def _json_error(code: int, message: str):
    return {"error": {"code": code, "message": message}}, code


def _validate_learner_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _validate_role_id(raw: Any) -> str:
    if not isinstance(raw, str) or not _ROLE_RE.fullmatch(raw):
        raise BadRequest("Invalid role_id format; expected J followed by 2 digits.")
    return raw


def _validate_resume_id(raw: str) -> str:
    if not _RESUME_ID_RE.fullmatch(raw):
        raise BadRequest("Invalid resume analysis ID.")
    return raw


def _validate_language(raw: Any) -> str:
    if raw is None or raw == "":
        return "en"
    if not isinstance(raw, str) or raw not in _ALLOWED_LANGUAGES:
        raise BadRequest("Unsupported language; allowed values are 'en' or 'kn'.")
    return raw


def _parse_weights(raw: Any) -> ATSWeights | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError as exc:
            raise BadRequest("Invalid weights JSON.") from exc
    if not isinstance(raw, dict):
        raise BadRequest("Weights must be an object.")
    allowed = {
        "required_skill_coverage",
        "project_and_experience_relevance",
        "resume_structure_and_readability",
        "evidence_of_accomplishments",
        "role_specific_terminology",
    }
    if set(raw) - allowed:
        raise BadRequest("Unknown weight key provided.")
    kwargs: dict[str, float] = {}
    defaults = ATSWeights()
    for key in allowed:
        val = raw.get(key, getattr(defaults, key))
        if not isinstance(val, (int, float)) or isinstance(val, bool) or val < 0 or val > 100:
            raise BadRequest(f"Weight '{key}' must be a number between 0 and 100.")
        kwargs[key] = float(val)
    if sum(kwargs.values()) <= 0:
        raise BadRequest("Sum of ATS weights must be greater than 0.")
    return ATSWeights(**kwargs)


def _load_catalog(conn):
    skills = [dict(r) for r in conn.execute(
        select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases).order_by(db.skills.c.id)
    ).mappings()]
    roles = [dict(r) for r in conn.execute(
        select(db.roles.c.id, db.roles.c.title, db.roles.c.description).order_by(db.roles.c.id)
    ).mappings()]
    reqs_raw = conn.execute(
        select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level, db.skills.c.name)
        .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
        .order_by(db.requirements.c.role_id, db.requirements.c.skill_id)
    ).mappings()
    reqs_by_role: dict[str, list[dict[str, Any]]] = {}
    for r in reqs_raw:
        reqs_by_role.setdefault(r["role_id"], []).append(dict(r))

    resources_raw = conn.execute(
        select(db.resources.c.id, db.resources.c.skill_id, db.resources.c.title, db.resources.c.kind,
               db.resources.c.language, db.resources.c.minutes, db.resources.c.fictional)
        .order_by(db.resources.c.id)
    ).mappings()
    resources_by_skill: dict[str, list[dict[str, Any]]] = {}
    for r in resources_raw:
        resources_by_skill.setdefault(r["skill_id"], []).append(dict(r))

    return skills, roles, reqs_by_role, resources_by_skill


def _get_mock_learner(conn, learner_id: str) -> dict[str, Any]:
    row = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role, db.learners.c.is_mock)
        .where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Learner not found.")
    return dict(row)


def _authorize_resume(conn, resume_id: str, learner_id: str | None) -> dict[str, Any]:
    row = conn.execute(
        select(db.resumes, db.learners.c.is_mock)
        .select_from(db.resumes.join(db.learners, db.resumes.c.learner_id == db.learners.c.id))
        .where(db.resumes.c.id == resume_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Resume analysis not found.")
    if not learner_id or not _LEARNER_RE.fullmatch(learner_id) or row["learner_id"] != learner_id:
        raise Forbidden("Access restricted to the owning synthetic demo learner.")
    enforce_learner_ownership(row["learner_id"])
    return dict(row)


def _serialize_analysis(conn, row: dict[str, Any], language: str) -> dict[str, Any]:
    skills_rows = [
        dict(r)
        for r in conn.execute(
            select(
                db.resume_skills.c.skill_id,
                db.skills.c.name,
                db.skills.c.category,
                db.resume_skills.c.status,
                db.resume_skills.c.match_type,
                db.resume_skills.c.excerpt,
            )
            .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
            .where(db.resume_skills.c.resume_id == row["id"])
            .order_by(db.resume_skills.c.skill_id)
        ).mappings()
    ]
    created_at = row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"])
    confidence_map = {"exact": 0.85, "bilingual": 0.82, "alias": 0.78, "context": 0.65, "manual_correction": 0.8}
    enriched_skills = [
        {
            **s,
            "confidence": confidence_map.get(s.get("match_type"), 0.75),
            "self_reported": True,
            "independently_verified": False,
        }
        for s in skills_rows
    ]
    return {
        "id": row["id"],
        "learner_id": row["learner_id"],
        "document_fingerprint": row["document_fingerprint"],
        "source_type": row["source_type"],
        "language": row["language"],
        "target_role_id": row["target_role_id"],
        "parser_version": row["parser_version"],
        "algorithm_version": row["algorithm_version"],
        "overall_score": row["overall_score"],
        "extracted_skills": enriched_skills,
        "extracted_info": row["extracted_info"],
        "score_breakdown": row["score_breakdown"],
        "recommendations": row["recommendations"],
        "rag_context": build_resume_rag_context(
            conn, resume_id=row["id"], learner_id=row["learner_id"], role_id=row["target_role_id"]
        ),
        "created_at": created_at,
        "notice": _INTERFACE_MESSAGES[language]["analysis_complete"],
    }


def _run_and_persist_analysis(
    parsed: ParsedDocument,
    learner_id: str,
    target_role_id: str | None,
    language: str,
    weights: ATSWeights | None,
):
    engine = _engine()
    with engine.begin() as conn:
        learner = _get_mock_learner(conn, learner_id)
        effective_role_id = target_role_id or learner.get("target_role")

        skills, roles, reqs_by_role, resources_by_skill = _load_catalog(conn)
        roles_by_id = {r["id"]: r for r in roles}
        if effective_role_id is not None and effective_role_id not in roles_by_id:
            raise NotFound("Target job role not found.")

        existing = conn.execute(
            select(db.resumes).where(
                db.resumes.c.learner_id == learner_id,
                db.resumes.c.document_fingerprint == parsed.fingerprint,
                db.resumes.c.target_role_id == effective_role_id,
            )
        ).mappings().first()
        if existing is not None:
            data = _serialize_analysis(conn, dict(existing), language)
            data["notice"] = _INTERFACE_MESSAGES[language]["duplicate_found"]
            return {"data": data, "meta": {"duplicate": True}}, 200

        extraction = extract_resume_info(parsed.text, skills)
        role_eval = None
        if effective_role_id is not None:
            role_eval = evaluate_role_compatibility(
                extraction=extraction,
                raw_text=parsed.text,
                role=roles_by_id[effective_role_id],
                required_skills=reqs_by_role.get(effective_role_id, []),
                language=language,
                weights=weights,
                resources_by_skill=resources_by_skill,
            )

        resume_id = f"RA-{uuid.uuid4().hex[:12]}"
        overall_score = role_eval["overall_score"] if role_eval else None
        score_breakdown = role_eval if role_eval else None
        recommendations = role_eval["recommendations"] if role_eval else []

        conn.execute(
            db.resumes.insert().values(
                id=resume_id,
                learner_id=learner_id,
                document_fingerprint=parsed.fingerprint,
                source_type=parsed.source_type,
                language=language,
                target_role_id=effective_role_id,
                parser_version=parsed.parser_version,
                algorithm_version=ALGORITHM_VERSION,
                overall_score=overall_score,
                extracted_info=extraction.structured_info,
                score_breakdown=score_breakdown,
                recommendations=recommendations,
            )
        )

        for s in extraction.skills:
            conn.execute(
                db.resume_skills.insert().values(
                    id=f"RS-{uuid.uuid4().hex[:12]}",
                    resume_id=resume_id,
                    skill_id=s.skill_id,
                    status=s.status,
                    match_type=s.match_type,
                    excerpt=s.excerpt,
                )
            )

        if role_eval is not None and effective_role_id is not None:
            conn.execute(
                db.resume_role_matches.insert().values(
                    id=f"RM-{uuid.uuid4().hex[:12]}",
                    resume_id=resume_id,
                    role_id=effective_role_id,
                    score=role_eval["overall_score"],
                    matched_skills=role_eval["matched_skills"],
                    missing_skills=role_eval["missing_skills"],
                    breakdown=role_eval["components"],
                    recommendations=role_eval["recommendations"],
                    algorithm_version=ALGORITHM_VERSION,
                )
            )

        saved = conn.execute(select(db.resumes).where(db.resumes.c.id == resume_id)).mappings().one()
        data = _serialize_analysis(conn, dict(saved), language)
        return {"data": data, "meta": {"duplicate": False}}, 201


def _reconstruct_extraction(conn, row: dict[str, Any]) -> ExtractionResult:
    info = row["extracted_info"] or {}
    skill_rows = conn.execute(
        select(
            db.resume_skills.c.skill_id,
            db.skills.c.name,
            db.skills.c.category,
            db.resume_skills.c.status,
            db.resume_skills.c.match_type,
            db.resume_skills.c.excerpt,
        )
        .select_from(db.resume_skills.join(db.skills, db.resume_skills.c.skill_id == db.skills.c.id))
        .where(db.resume_skills.c.resume_id == row["id"])
        .order_by(db.resume_skills.c.skill_id)
    ).mappings()

    extracted = [
        ExtractedSkill(
            skill_id=r["skill_id"],
            name=r["name"],
            category=r["category"],
            status=r["status"],
            match_type=r["match_type"],
            matched_term=r["name"],
            excerpt=r["excerpt"],
        )
        for r in skill_rows
    ]
    sections_raw = {
        "summary": [info["summary"]] if info.get("summary") else [],
        "skills": info.get("technical_skills", []),
        "projects": info.get("projects", []),
        "work_experience": info.get("work_experience", []),
        "internships": info.get("internships", []),
        "certifications": info.get("certifications", []),
        "education": info.get("education", []),
        "accomplishments": info.get("accomplishments", []),
    }
    return ExtractionResult(
        skills=extracted,
        skill_ids={s.skill_id for s in extracted},
        structured_info=info,
        sections_raw=sections_raw,
        word_count=int(info.get("word_count", 0)),
        bullet_count=int(info.get("bullet_count", 0)),
    )


@resumes_api.post("/resumes/analyze")
def analyze_resume_upload():
    if request.content_length and request.content_length > MAX_UPLOAD_BYTES + 131072:
        raise RequestEntityTooLarge("Uploaded payload exceeds the 5 MB maximum size limit.")
    if "file" not in request.files:
        raise BadRequest("Missing 'file' field in multipart/form-data.")

    file_storage = request.files["file"]
    learner_id = _validate_learner_id(request.form.get("learner_id"))
    raw_role = request.form.get("target_role_id")
    target_role_id = _validate_role_id(raw_role) if raw_role else None
    language = _validate_language(request.form.get("language"))
    weights = _parse_weights(request.form.get("weights")) if request.form.get("weights") else None

    data = file_storage.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise RequestEntityTooLarge("Uploaded file exceeds the 5 MB maximum size limit.")

    ocr_text_fallback = request.form.get("ocr_text_fallback")
    try:
        ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in (file_storage.filename or "") else ""
        if ext in {"png", "jpg", "jpeg", "webp"} or ocr_text_fallback:
            parsed, _ = parse_ocr_document(
                file_storage.filename or "", data, ocr_text_fallback=ocr_text_fallback
            )
        else:
            parsed = parse_uploaded_file(file_storage.filename or "", data)
    except DocumentValidationError as exc:
        if exc.status_code == 413:
            raise RequestEntityTooLarge(exc.message) from exc
        if exc.status_code == 415:
            raise UnsupportedMediaType(exc.message) from exc
        return {"error": {"code": exc.status_code, "message": exc.message, "reason": exc.error_code}}, exc.status_code

    return _run_and_persist_analysis(parsed, learner_id, target_role_id, language, weights)


@resumes_api.post("/resumes/analyze-text")
def analyze_resume_text():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = _validate_learner_id(payload.get("learner_id"))
    raw_role = payload.get("target_role_id")
    target_role_id = _validate_role_id(raw_role) if raw_role else None
    language = _validate_language(payload.get("language"))
    weights = _parse_weights(payload.get("weights"))

    try:
        parsed = parse_direct_text(payload.get("text"))
    except DocumentValidationError as exc:
        if exc.status_code == 413:
            raise RequestEntityTooLarge(exc.message) from exc
        return _json_error(exc.status_code, exc.message)

    return _run_and_persist_analysis(parsed, learner_id, target_role_id, language, weights)


@resumes_api.get("/resumes/<resume_id>")
def get_resume_analysis(resume_id: str):
    _validate_resume_id(resume_id)
    learner_id = request.args.get("learner_id")
    language = _validate_language(request.args.get("language"))
    with _engine().connect() as conn:
        row = _authorize_resume(conn, resume_id, learner_id)
        return {"data": _serialize_analysis(conn, row, language if request.args.get("language") else row["language"])}


@resumes_api.get("/learners/<learner_id>/resumes")
def list_learner_resumes(learner_id: str):
    _validate_learner_id(learner_id)
    if set(request.args) - {"limit", "offset"}:
        raise BadRequest()

    def _num(key: str, default: str, low: int, high: int) -> int:
        raw = request.args.get(key, default)
        if len(request.args.getlist(key)) > 1 or not re.fullmatch(r"[0-9]{1,9}", raw):
            raise BadRequest()
        val = int(raw)
        if not low <= val <= high:
            raise BadRequest()
        return val

    limit = _num("limit", "25", 1, 100)
    offset = _num("offset", "0", 0, 999999999)

    with _engine().connect() as conn:
        _get_mock_learner(conn, learner_id)
        rows = conn.execute(
            select(
                db.resumes.c.id,
                db.resumes.c.learner_id,
                db.resumes.c.document_fingerprint,
                db.resumes.c.source_type,
                db.resumes.c.language,
                db.resumes.c.target_role_id,
                db.resumes.c.overall_score,
                db.resumes.c.algorithm_version,
                db.resumes.c.created_at,
            )
            .where(db.resumes.c.learner_id == learner_id)
            .order_by(db.resumes.c.created_at.desc(), db.resumes.c.id)
            .limit(limit + 1)
            .offset(offset)
        ).mappings().all()

        items = []
        for r in rows[:limit]:
            d = dict(r)
            d["created_at"] = d["created_at"].isoformat() if hasattr(d["created_at"], "isoformat") else str(d["created_at"])
            items.append(d)
        return {"data": items, "meta": {"limit": limit, "offset": offset, "has_more": len(rows) > limit}}


@resumes_api.post("/resumes/<resume_id>/match-role")
def match_resume_to_role(resume_id: str):
    _validate_resume_id(resume_id)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise BadRequest("Request body must be valid JSON.")

    learner_id = payload.get("learner_id")
    role_id = _validate_role_id(payload.get("role_id"))
    language = _validate_language(payload.get("language"))
    weights = _parse_weights(payload.get("weights"))

    with _engine().begin() as conn:
        row = _authorize_resume(conn, resume_id, learner_id)
        _, roles, reqs_by_role, resources_by_skill = _load_catalog(conn)
        roles_by_id = {r["id"]: r for r in roles}
        if role_id not in roles_by_id:
            raise NotFound("Job role not found.")

        extraction = _reconstruct_extraction(conn, row)
        result = evaluate_role_compatibility(
            extraction=extraction,
            raw_text="",
            role=roles_by_id[role_id],
            required_skills=reqs_by_role.get(role_id, []),
            language=language if payload.get("language") else row["language"],
            weights=weights,
            resources_by_skill=resources_by_skill,
        )

        existing_match = conn.execute(
            select(db.resume_role_matches.c.id).where(
                db.resume_role_matches.c.resume_id == resume_id,
                db.resume_role_matches.c.role_id == role_id,
            )
        ).scalar_one_or_none()
        if existing_match:
            conn.execute(
                db.resume_role_matches.update()
                .where(db.resume_role_matches.c.id == existing_match)
                .values(
                    score=result["overall_score"],
                    matched_skills=result["matched_skills"],
                    missing_skills=result["missing_skills"],
                    breakdown=result["components"],
                    recommendations=result["recommendations"],
                    algorithm_version=ALGORITHM_VERSION,
                )
            )
        else:
            conn.execute(
                db.resume_role_matches.insert().values(
                    id=f"RM-{uuid.uuid4().hex[:12]}",
                    resume_id=resume_id,
                    role_id=role_id,
                    score=result["overall_score"],
                    matched_skills=result["matched_skills"],
                    missing_skills=result["missing_skills"],
                    breakdown=result["components"],
                    recommendations=result["recommendations"],
                    algorithm_version=ALGORITHM_VERSION,
                )
            )

        return {"data": {"resume_id": resume_id, "learner_id": row["learner_id"], **result}}


@resumes_api.get("/resumes/<resume_id>/role-matches")
def compare_all_roles(resume_id: str):
    _validate_resume_id(resume_id)
    learner_id = request.args.get("learner_id")
    language = _validate_language(request.args.get("language"))

    with _engine().connect() as conn:
        row = _authorize_resume(conn, resume_id, learner_id)
        _, roles, reqs_by_role, resources_by_skill = _load_catalog(conn)
        extraction = _reconstruct_extraction(conn, row)
        ranked = rank_all_roles(
            extraction=extraction,
            raw_text="",
            roles=roles,
            requirements_by_role=reqs_by_role,
            language=language if request.args.get("language") else row["language"],
            resources_by_skill=resources_by_skill,
        )
        return {
            "data": {
                "resume_id": resume_id,
                "learner_id": row["learner_id"],
                "algorithm_version": ALGORITHM_VERSION,
                "role_matches": ranked,
            }
        }


@resumes_api.patch("/resumes/<resume_id>")
def correct_resume_analysis(resume_id: str):
    """Allow the owning learner to manually correct/retry an extracted resume (remains self_reported 'resume_claimed')."""
    _validate_resume_id(resume_id)
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner_id(payload.get("learner_id"))
    corrected_text = payload.get("corrected_text")
    manual_skill_ids = payload.get("manual_skill_ids")
    target_role_id = _validate_role_id(payload["target_role_id"]) if payload.get("target_role_id") else None
    language = _validate_language(payload.get("language"))

    with _engine().begin() as conn:
        row = _authorize_resume(conn, resume_id, learner_id)
        skills, roles, reqs_by_role, resources_by_skill = _load_catalog(conn)
        skills_by_id = {s["id"]: s for s in skills}
        roles_by_id = {r["id"]: r for r in roles}
        effective_role_id = target_role_id or row.get("target_role_id")
        if effective_role_id and effective_role_id not in roles_by_id:
            raise NotFound("Target job role not found.")

        if isinstance(corrected_text, str) and corrected_text.strip():
            try:
                parsed = parse_direct_text(corrected_text)
            except DocumentValidationError as exc:
                return _json_error(exc.status_code, exc.message)
            extraction = extract_resume_info(parsed.text, skills)
            fingerprint = parsed.fingerprint
            source_type = f"{row['source_type']}_corrected"
        else:
            extraction = _reconstruct_extraction(conn, row)
            fingerprint = row["document_fingerprint"]
            source_type = row["source_type"]

        # Merge any manually corrected skills strictly as status='resume_claimed' (never verified)
        if isinstance(manual_skill_ids, list):
            clean_ids = sorted({str(s).strip() for s in manual_skill_ids if str(s).strip() in skills_by_id})
            existing_map = {s.skill_id: s for s in extraction.skills}
            merged: list[ExtractedSkill] = []
            for sid in clean_ids:
                if sid in existing_map:
                    merged.append(existing_map[sid])
                else:
                    sk = skills_by_id[sid]
                    merged.append(
                        ExtractedSkill(
                            skill_id=sid,
                            name=sk["name"],
                            category=sk["category"],
                            status="resume_claimed",
                            match_type="manual_correction",
                            matched_term=sk["name"],
                            excerpt="Added/confirmed in learner manual resume correction.",
                            confidence=0.8,
                        )
                    )
            extraction.skills = merged
            extraction.skill_ids = set(clean_ids)
            extraction.structured_info["manual_correction_applied"] = True

        role_eval = None
        if effective_role_id:
            role_eval = evaluate_role_compatibility(
                extraction=extraction,
                raw_text=corrected_text or "",
                role=roles_by_id[effective_role_id],
                required_skills=reqs_by_role.get(effective_role_id, []),
                language=language if payload.get("language") else row["language"],
                resources_by_skill=resources_by_skill,
            )

        conn.execute(delete(db.resume_skills).where(db.resume_skills.c.resume_id == resume_id))
        for s in extraction.skills:
            conn.execute(
                db.resume_skills.insert().values(
                    id=f"RS-{uuid.uuid4().hex[:12]}",
                    resume_id=resume_id,
                    skill_id=s.skill_id,
                    status="resume_claimed",
                    match_type=s.match_type,
                    excerpt=s.excerpt,
                )
            )
        conn.execute(
            db.resumes.update()
            .where(db.resumes.c.id == resume_id)
            .values(
                document_fingerprint=fingerprint,
                source_type=source_type,
                target_role_id=effective_role_id,
                overall_score=role_eval["overall_score"] if role_eval else row["overall_score"],
                extracted_info=extraction.structured_info,
                score_breakdown=role_eval if role_eval else row["score_breakdown"],
                recommendations=role_eval["recommendations"] if role_eval else row["recommendations"],
            )
        )
        updated = conn.execute(select(db.resumes).where(db.resumes.c.id == resume_id)).mappings().one()
        return {"data": _serialize_analysis(conn, dict(updated), language if payload.get("language") else row["language"])}


@resumes_api.delete("/resumes/<resume_id>")
def delete_resume_analysis(resume_id: str):
    _validate_resume_id(resume_id)
    learner_id = request.args.get("learner_id")
    if not learner_id and request.is_json:
        body = request.get_json(silent=True) or {}
        if isinstance(body, dict):
            learner_id = body.get("learner_id")

    with _engine().begin() as conn:
        row = _authorize_resume(conn, resume_id, learner_id)
        conn.execute(delete(db.resume_role_matches).where(db.resume_role_matches.c.resume_id == resume_id))
        conn.execute(delete(db.ats).where(db.ats.c.resume_id == resume_id))
        conn.execute(delete(db.resume_skills).where(db.resume_skills.c.resume_id == resume_id))
        conn.execute(delete(db.resumes).where(db.resumes.c.id == resume_id))
        return {"data": {"deleted": True, "id": resume_id, "notice": _INTERFACE_MESSAGES[row["language"]]["deleted"]}}
