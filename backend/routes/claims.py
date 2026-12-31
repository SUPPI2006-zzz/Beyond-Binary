"""REST API endpoints for OCR parsing, claim classification, GitHub/portfolio/certificate checks & Project Defence."""
from __future__ import annotations

import json
import re
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

from backend.algorithms.skill_extractor import extract_resume_info
from backend.middleware.auth import current_auth_user, enforce_learner_ownership, require_admin_or_issuer_token
from backend.models import schema as db
from backend.services.claim_verifier import (
    classify_learner_claims,
    follow_up_project_defence,
    get_claim_to_evidence_dashboard,
    list_project_defences,
    review_artifact,
    review_project_defence,
    start_project_defence,
    submit_project_defence,
    update_artifact_submission,
    verify_certificate_claim,
    verify_github_claim,
    verify_portfolio_claim,
)
from backend.services.crypto_keys import load_or_init_issuer_key
from backend.services.document_parser import (
    MAX_UPLOAD_BYTES,
    DocumentValidationError,
    extract_certificate_metadata,
    get_ocr_capabilities,
    parse_ocr_document,
)

claims_api = Blueprint("claims", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_ROLE_RE = re.compile(r"J[0-9]{2}")


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format; expected L followed by 3 digits.")
    enforce_learner_ownership(raw)
    return raw


def _require_mock_learner(conn, learner_id: str) -> None:
    row = conn.execute(select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)).scalar_one_or_none()
    if not row:
        raise NotFound("Learner not found.")


@claims_api.get("/resumes/ocr-capabilities")
def ocr_capabilities():
    return {"data": get_ocr_capabilities()}


@claims_api.post("/resumes/ocr")
def analyze_resume_ocr():
    learner_id = _validate_learner(request.form.get("learner_id"))
    file_storage = request.files.get("file")
    if file_storage is None or not file_storage.filename:
        raise BadRequest("Uploaded file is required under field 'file'.")
    ocr_fallback_text = request.form.get("ocr_text_fallback")
    raw_bytes = file_storage.read(MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        return {"error": {"code": 413, "message": "Uploaded file exceeds 5 MB limit.", "reason": "payload_too_large"}}, 413
    try:
        parsed, ocr_meta = parse_ocr_document(file_storage.filename, raw_bytes, ocr_text_fallback=ocr_fallback_text)
    except DocumentValidationError as exc:
        return {"error": {"code": exc.status_code, "message": exc.message, "reason": exc.error_code}}, exc.status_code

    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        skills = [
            dict(r)
            for r in conn.execute(
                select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)
            ).mappings()
        ]
        extraction = extract_resume_info(parsed.text, skills)
        return {
            "data": {
                "learner_id": learner_id,
                "fingerprint": parsed.fingerprint,
                "source_type": parsed.source_type,
                "ocr_metadata": ocr_meta,
                "extracted_text_preview": parsed.text[:2500],
                "extracted_skills": [
                    {
                        "skill_id": s.skill_id,
                        "name": s.name,
                        "match_type": s.match_type,
                        "confidence": s.confidence,
                        "matched_aliases": list(s.matched_aliases),
                        "self_reported": True,
                        "independently_verified": False,
                        "status": "resume_claimed",
                        "excerpt": s.excerpt,
                    }
                    for s in extraction.skills
                ],
                "structured_info": extraction.structured_info,
                "sections_detected": extraction.structured_info.get("sections_detected", []),
            }
        }


@claims_api.get("/claims/classified/<learner_id>")
def get_classified_claims(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        return {"data": classify_learner_claims(conn, learner_id)}


@claims_api.get("/claims/dashboard/<learner_id>")
def get_unified_claim_dashboard(learner_id: str):
    _validate_learner(learner_id)
    role_id = request.args.get("role_id")
    if role_id and not _ROLE_RE.fullmatch(role_id):
        raise BadRequest("Invalid role_id format.")
    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        return {"data": get_claim_to_evidence_dashboard(conn, learner_id, role_id=role_id)}


@claims_api.post("/claims/verify/github")
def post_verify_github():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    github_url = str(payload.get("github_url", "")).strip()
    claimed_skills = payload.get("claimed_skills") or []
    repo_manifest = payload.get("repo_manifest")
    fetch_live = bool(payload.get("fetch_live", False))
    external_consent_granted = bool(payload.get("external_consent_granted", False))

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        try:
            res = verify_github_claim(
                conn,
                learner_id=learner_id,
                github_url=github_url,
                claimed_skills=claimed_skills,
                repo_manifest=repo_manifest,
                fetch_live=fetch_live,
                external_consent_granted=external_consent_granted,
            )
        except PermissionError as exc:
            raise Forbidden(str(exc)) from exc
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}, 201


@claims_api.post("/claims/verify/portfolio")
def post_verify_portfolio():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    portfolio_url = str(payload.get("portfolio_url", "")).strip()
    project_summaries = payload.get("project_summaries") or []
    projects = payload.get("projects")
    claimed_skills = payload.get("claimed_skills") or []

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        try:
            res = verify_portfolio_claim(
                conn,
                learner_id=learner_id,
                portfolio_url=portfolio_url,
                project_summaries=project_summaries,
                claimed_skills=claimed_skills,
                projects=projects,
            )
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}, 201


@claims_api.post("/claims/verify/certificate")
def post_verify_certificate():
    uploaded_meta: dict[str, Any] | None = None
    if request.content_type and "multipart/form-data" in request.content_type:
        learner_id = _validate_learner(request.form.get("learner_id"))
        title = str(request.form.get("title", "")).strip()
        issuer = str(request.form.get("issuer", "")).strip()
        raw_skills = request.form.get("skill_ids") or "[]"
        try:
            skill_ids = json.loads(raw_skills) if raw_skills.strip().startswith("[") else [s.strip() for s in raw_skills.split(",") if s.strip()]
        except ValueError:
            skill_ids = []
        credential_id = request.form.get("credential_id") or None
        certificate_url = request.form.get("certificate_url") or None
        issue_date = request.form.get("issue_date") or None
        expiry_date = request.form.get("expiry_date") or None
        transcript_fallback = request.form.get("ocr_text_fallback") or None
        file_storage = request.files.get("file")
        if file_storage and file_storage.filename:
            raw_bytes = file_storage.read(MAX_UPLOAD_BYTES + 1)
            if len(raw_bytes) > MAX_UPLOAD_BYTES:
                return {"error": {"code": 413, "message": "Uploaded file exceeds 5 MB limit."}}, 413
            try:
                uploaded_meta = extract_certificate_metadata(
                    file_storage.filename, raw_bytes, transcript_fallback=transcript_fallback
                )
            except DocumentValidationError as exc:
                return {"error": {"code": exc.status_code, "message": exc.message, "reason": exc.error_code}}, exc.status_code
            if not issuer and uploaded_meta.get("issuer_hint"):
                issuer = str(uploaded_meta["issuer_hint"])
            if not credential_id and uploaded_meta.get("credential_ids_detected"):
                credential_id = uploaded_meta["credential_ids_detected"][0]
    else:
        payload = request.get_json(silent=True) or {}
        learner_id = _validate_learner(payload.get("learner_id"))
        title = str(payload.get("title", "")).strip()
        issuer = str(payload.get("issuer", "")).strip()
        skill_ids = payload.get("skill_ids") or []
        credential_id = payload.get("credential_id")
        certificate_url = payload.get("certificate_url")
        issue_date = payload.get("issue_date")
        expiry_date = payload.get("expiry_date")

    if not title or not issuer:
        raise BadRequest("title and issuer are required.")

    signing_key = current_app.extensions.get("issuer_signing_key")
    if signing_key is None:
        signing_key = load_or_init_issuer_key()
        current_app.extensions["issuer_signing_key"] = signing_key

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        trusted_keys = {
            r["id"]: r["public_key_pem"]
            for r in conn.execute(select(db.issuer_keys.c.id, db.issuer_keys.c.public_key_pem)).mappings()
        }
        trusted_keys[signing_key.key_id] = signing_key.public_key_pem
        try:
            res = verify_certificate_claim(
                conn,
                learner_id=learner_id,
                title=title,
                issuer=issuer,
                skill_ids=skill_ids,
                credential_id=credential_id,
                certificate_url=certificate_url,
                issue_date=issue_date,
                expiry_date=expiry_date,
                uploaded_metadata=uploaded_meta,
                trusted_keys=trusted_keys,
            )
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}, 201


@claims_api.patch("/claims/artifacts/<artifact_id>")
def patch_update_artifact(artifact_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))

    signing_key = current_app.extensions.get("issuer_signing_key")
    if signing_key is None:
        signing_key = load_or_init_issuer_key()
        current_app.extensions["issuer_signing_key"] = signing_key

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        trusted_keys = {
            r["id"]: r["public_key_pem"]
            for r in conn.execute(select(db.issuer_keys.c.id, db.issuer_keys.c.public_key_pem)).mappings()
        }
        trusted_keys[signing_key.key_id] = signing_key.public_key_pem
        try:
            res = update_artifact_submission(
                conn,
                artifact_id=artifact_id,
                learner_id=learner_id,
                payload=payload,
                trusted_keys=trusted_keys,
            )
        except KeyError as exc:
            raise NotFound(str(exc)) from exc
        except PermissionError as exc:
            raise Forbidden(str(exc)) from exc
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}


@claims_api.patch("/claims/artifacts/<artifact_id>/review")
def patch_review_artifact(artifact_id: str):
    require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    auth_user = current_auth_user()
    reviewer_id = (auth_user.user_id if auth_user else None) or str(payload.get("reviewer_id") or "issuer-reviewer")
    decision = str(payload.get("decision", "")).strip()
    feedback = str(payload.get("feedback", "")).strip()
    if not decision:
        raise BadRequest("decision is required ('verified', 'rejected', 'unverifiable', or 'pending').")

    with _engine().begin() as conn:
        try:
            res = review_artifact(
                conn,
                artifact_id=artifact_id,
                reviewer_id=reviewer_id,
                decision=decision,
                feedback=feedback or "Manual reviewer decision recorded.",
            )
        except KeyError as exc:
            raise NotFound(str(exc)) from exc
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}


@claims_api.get("/claims/project-defence/<learner_id>")
def get_project_defence_history(learner_id: str):
    _validate_learner(learner_id)
    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        return {"data": list_project_defences(conn, learner_id)}


@claims_api.post("/claims/project-defence/start")
def post_start_project_defence():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    title = str(payload.get("project_title", "")).strip()
    summary = str(payload.get("project_summary", "")).strip()
    if not title or not summary:
        raise BadRequest("project_title and project_summary are required.")
    claimed_skills = payload.get("claimed_skills") or []
    artifact_id = payload.get("artifact_id")
    language = str(payload.get("language") or "en").strip().lower()

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        res = start_project_defence(
            conn,
            learner_id=learner_id,
            project_title=title,
            project_summary=summary,
            claimed_skills=claimed_skills,
            artifact_id=artifact_id,
            language=language,
        )
        return {"data": res}, 201


@claims_api.post("/claims/project-defence/<defence_id>/follow-up")
def post_follow_up_project_defence(defence_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    initial_answers = payload.get("answers") or {}
    if not isinstance(initial_answers, dict):
        raise BadRequest("answers object is required.")

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        try:
            res = follow_up_project_defence(
                conn,
                defence_id=defence_id,
                learner_id=learner_id,
                initial_answers=initial_answers,
            )
        except ValueError as exc:
            raise NotFound(str(exc)) from exc
        return {"data": res}


@claims_api.post("/claims/project-defence/<defence_id>/submit")
def post_submit_project_defence(defence_id: str):
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    answers = payload.get("answers")
    if not isinstance(answers, dict) or not answers:
        raise BadRequest("answers dictionary is required.")

    with _engine().begin() as conn:
        _require_mock_learner(conn, learner_id)
        try:
            res = submit_project_defence(
                conn,
                defence_id=defence_id,
                learner_id=learner_id,
                answers=answers,
            )
        except ValueError as exc:
            raise NotFound(str(exc)) from exc
        return {"data": res}


@claims_api.patch("/claims/project-defence/<defence_id>/review")
def patch_review_project_defence(defence_id: str):
    require_admin_or_issuer_token()
    payload = request.get_json(silent=True) or {}
    auth_user = current_auth_user()
    reviewer_id = (auth_user.user_id if auth_user else None) or str(payload.get("reviewer_id") or "issuer-reviewer")
    decision = str(payload.get("decision", "")).strip()
    notes = str(payload.get("notes", "")).strip()
    if not decision:
        raise BadRequest("decision is required ('confirmed', 'more_evidence_requested', or 'overturned').")

    with _engine().begin() as conn:
        try:
            res = review_project_defence(
                conn,
                defence_id=defence_id,
                reviewer_id=reviewer_id,
                decision=decision,
                notes=notes or "Human review annotation recorded.",
            )
        except KeyError as exc:
            raise NotFound(str(exc)) from exc
        except ValueError as exc:
            raise BadRequest(str(exc)) from exc
        return {"data": res}


@claims_api.get("/claims/integrity-audit/<learner_id>")
def get_claims_integrity_audit(learner_id: str):
    """Batch consistency & integrity check across resume claims, artifacts, SHA-256 receipts & credentials."""
    _validate_learner(learner_id)
    from backend.services.evidence_receipts import list_learner_receipts

    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        cl_summary = classify_learner_claims(conn, learner_id)
        receipts = list_learner_receipts(conn, learner_id, limit=100)
        creds = list(
            conn.execute(
                select(db.credentials.c.id, db.credentials.c.skill_id, db.verification.c.revoked)
                .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
                .where(db.credentials.c.learner_id == learner_id)
            ).mappings()
        )
        all_receipts_valid = all(r["integrity_valid"] for r in receipts)
        expired_or_rejected_arts = [
            a for a in cl_summary.get("artifacts", [])
            if a.get("verification_status") in {"expired", "rejected", "contested"}
        ]
        return {
            "data": {
                "learner_id": learner_id,
                "receipts_checked": len(receipts),
                "all_receipts_sha256_valid": all_receipts_valid,
                "active_credentials_count": sum(1 for c in creds if not c["revoked"]),
                "revoked_credentials_count": sum(1 for c in creds if c["revoked"]),
                "artifacts_count": len(cl_summary.get("artifacts", [])),
                "artifacts_needing_attention": len(expired_or_rejected_arts),
                "overall_integrity_healthy": all_receipts_valid and len(expired_or_rejected_arts) == 0,
            }
        }


@claims_api.post("/claims/verify/github-ownership")
def post_verify_github_ownership():
    """Consent-based GitHub account ownership linking, fork analysis & cross-learner duplicate indicator."""
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    if not payload.get("external_consent_granted"):
        raise Forbidden("Explicit external_consent_granted=true is required before linking GitHub account ownership.")
    github_handle = str(payload.get("github_handle", "")).strip().lstrip("@")
    repo_url = str(payload.get("repo_url", "")).strip()
    is_fork = bool(payload.get("is_fork", False))
    parent_repo = str(payload.get("parent_repo", "")).strip() or None
    authored_commits = max(0, int(payload.get("authored_commits", 0)))
    total_commits = max(1, int(payload.get("total_commits", max(1, authored_commits))))
    if not github_handle or not repo_url:
        raise BadRequest("github_handle and repo_url are required.")

    orig_ratio = round(min(1.0, authored_commits / total_commits), 3)
    from sqlalchemy import func
    with _engine().connect() as conn:
        _require_mock_learner(conn, learner_id)
        other_reuse = conn.execute(
            select(func.count())
            .select_from(db.verification_artifacts)
            .where(db.verification_artifacts.c.source_url == repo_url, db.verification_artifacts.c.learner_id != learner_id)
        ).scalar_one()
    return {
        "data": {
            "learner_id": learner_id,
            "github_handle": github_handle,
            "repo_url": repo_url,
            "ownership_linked": True,
            "is_fork": is_fork,
            "parent_repo": parent_repo,
            "original_contribution_ratio": orig_ratio,
            "duplicate_url_other_learners": int(other_reuse or 0),
            "integrity_note": "Fork or reuse signals trigger human review only — never automatic dishonesty penalties.",
        }
    }
