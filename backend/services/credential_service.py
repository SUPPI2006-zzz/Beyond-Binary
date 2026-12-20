"""Digital credential issuance, independent verification, QR generation, and passport assembly."""
from __future__ import annotations

import io
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import qrcode
from qrcode.image.svg import SvgPathImage
from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db
from backend.services.ai_evaluator import EVALUATOR_VERSION, RUBRIC_VERSION
from backend.services.credential_eligibility import evaluate_learner_eligibility
from backend.services.crypto_keys import (
    ALGORITHM_ID,
    ISSUER_ID,
    IssuerSigningKey,
    sign_payload,
    verify_signature,
)

SCHEMA_VERSION = "bb-cred-v1.0"


def public_verification_url(credential_id: str) -> str:
    explicit = os.environ.get("APP_PUBLIC_URL", "").strip()
    if explicit:
        base = explicit.rstrip("/")
    elif os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", "").strip():
        base = f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL'].strip().rstrip('/')}"
    elif os.environ.get("VERCEL_URL", "").strip():
        base = f"https://{os.environ['VERCEL_URL'].strip().rstrip('/')}"
    else:
        base = "http://localhost:5173"
    return f"{base}/verify/{credential_id}"


def ensure_issuer_public_key_registered(conn: Connection, signing_key: IssuerSigningKey) -> None:
    """Register the active issuer public key in DB (never storing the private key)."""
    existing = conn.execute(
        select(db.issuer_keys.c.id).where(db.issuer_keys.c.id == signing_key.key_id)
    ).scalar_one_or_none()
    if existing is None:
        conn.execute(
            db.issuer_keys.insert().values(
                id=signing_key.key_id,
                issuer_id=signing_key.issuer_id,
                algorithm=ALGORITHM_ID,
                public_key_pem=signing_key.public_key_pem,
                status="active",
            )
        )


def generate_qr_bytes(credential_id: str, fmt: str = "png") -> tuple[bytes, str]:
    """Generate a high-contrast, compact QR code encoding the public verification URL."""
    url = public_verification_url(credential_id)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=6,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)

    buf = io.BytesIO()
    if fmt == "svg":
        img = qr.make_image(image_factory=SvgPathImage)
        img.save(buf)
        return buf.getvalue(), "image/svg+xml"

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(buf, format="PNG")
    return buf.getvalue(), "image/png"


def issue_credential(
    conn: Connection,
    *,
    learner_id: str,
    skill_id: str,
    signing_key: IssuerSigningKey,
    expires_in_days: int | None = None,
    public_share_enabled: bool = True,
) -> tuple[dict[str, Any], bool]:
    """
    Issue an Ed25519-signed credential for an eligible skill, or return existing idempotently.
    Returns (credential_record, created_new).
    """
    ensure_issuer_public_key_registered(conn, signing_key)
    elig = evaluate_learner_eligibility(conn, learner_id=learner_id)
    skill_elig = next((s for s in elig["skills"] if s["skill_id"] == skill_id), None)

    if skill_elig is None or not skill_elig["eligible"]:
        reasons = skill_elig["missing_requirements"] if skill_elig else ["No demonstrated evidence for this skill."]
        raise ValueError("; ".join(reasons))

    ev_digest = skill_elig["evidence_digest"]
    existing = conn.execute(
        select(db.digital_credentials if hasattr(db, "digital_credentials") else db.credentials).where(
            db.credentials.c.learner_id == learner_id,
            db.credentials.c.skill_id == skill_id,
            db.credentials.c.evidence_digest == ev_digest,
        )
    ).mappings().first()
    if existing is not None:
        return format_credential_response(dict(existing)), False

    credential_id = f"CRED-{secrets.token_hex(8)}"
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(days=expires_in_days)) if expires_in_days else None

    payload = {
        "credential_id": credential_id,
        "schema_version": SCHEMA_VERSION,
        "issuer_id": signing_key.issuer_id,
        "public_key_id": signing_key.key_id,
        "learner_id": learner_id,
        "skill_id": skill_id,
        "skill_name": skill_elig["skill_name"],
        "proficiency_level": skill_elig["confirmed_level"],
        "evidence_count": skill_elig["confirmed_evidence_count"],
        "evidence_digest": ev_digest,
        "evidence_ids": skill_elig["evidence_ids"],
        "assessment_version": EVALUATOR_VERSION,
        "rubric_version": RUBRIC_VERSION,
        "issued_at": now.isoformat(),
        "expires_at": expires_at.isoformat() if expires_at else None,
        "algorithm": ALGORITHM_ID,
    }
    signature = sign_payload(payload, signing_key)

    conn.execute(
        db.credentials.insert().values(
            id=credential_id,
            learner_id=learner_id,
            skill_id=skill_id,
            evidence_id=skill_elig["evidence_ids"][0],
            evidence_digest=ev_digest,
            proficiency_level=skill_elig["confirmed_level"],
            schema_version=SCHEMA_VERSION,
            public_key_id=signing_key.key_id,
            signed_payload=payload,
            signature=signature,
            issued_at=now,
            expires_at=expires_at,
            public_share_enabled=public_share_enabled,
        )
    )
    conn.execute(
        db.verification.insert().values(
            id=f"CV-{uuid.uuid4().hex[:12]}",
            credential_id=credential_id,
            public_key_id=signing_key.key_id,
            revoked=False,
            revoked_at=None,
            revocation_reason=None,
        )
    )
    saved = conn.execute(select(db.credentials).where(db.credentials.c.id == credential_id)).mappings().one()
    return format_credential_response(dict(saved)), True


def format_credential_response(row: dict[str, Any], *, revoked: bool = False, revocation_reason: str | None = None) -> dict[str, Any]:
    cid = row["id"]
    url = public_verification_url(cid)
    payload = dict(row["signed_payload"])
    return {
        "credential_id": cid,
        "learner_id": row["learner_id"],
        "skill_id": row["skill_id"],
        "proficiency_level": row["proficiency_level"],
        "schema_version": row["schema_version"],
        "public_key_id": row["public_key_id"],
        "public_share_enabled": row["public_share_enabled"],
        "revoked": revoked,
        "revocation_reason": revocation_reason,
        "verification_url": url,
        "qr_png_url": f"/api/credentials/{cid}/qr?format=png",
        "qr_svg_url": f"/api/credentials/{cid}/qr?format=svg",
        "download_url": f"/api/credentials/{cid}/download",
        "signed_credential": {
            **payload,
            "signature": row["signature"],
        },
        "printable_card": {
            "brand": "Beyond Binary — CodeBharat 2026",
            "credential_id": cid,
            "learner_id": row["learner_id"],
            "skill_name": payload.get("skill_name"),
            "proficiency_level": row["proficiency_level"],
            "issuer": ISSUER_ID,
            "issued_at": payload.get("issued_at"),
            "verification_url": url,
        },
    }


def verify_submitted_credential(
    conn: Connection | None,
    submitted: dict[str, Any],
    *,
    trusted_keys: dict[str, str],
) -> dict[str, Any]:
    """
    Independently verify a signed credential payload.
    Never trusts a public key embedded in the credential itself.
    """
    required_fields = {
        "credential_id", "schema_version", "issuer_id", "public_key_id",
        "learner_id", "skill_id", "skill_name", "proficiency_level",
        "evidence_count", "evidence_digest", "issued_at", "algorithm", "signature",
    }
    if not isinstance(submitted, dict) or not required_fields.issubset(submitted.keys()):
        return {"valid": False, "status": "malformed_credential", "reason": "Missing required credential fields."}

    if submitted.get("schema_version") != SCHEMA_VERSION:
        return {"valid": False, "status": "unsupported_schema", "reason": f"Unsupported schema_version '{submitted.get('schema_version')}'."}

    key_id = submitted.get("public_key_id")
    if submitted.get("issuer_id") != ISSUER_ID or key_id not in trusted_keys:
        return {"valid": False, "status": "unknown_issuer", "reason": "Credential issuer or public key ID is not recognized."}

    signature = submitted.get("signature")
    if not isinstance(signature, str) or not signature:
        return {"valid": False, "status": "malformed_credential", "reason": "Missing digital signature."}

    canonical_body = {k: v for k, v in submitted.items() if k != "signature"}
    if not verify_signature(canonical_body, signature, trusted_keys[key_id]):
        return {"valid": False, "status": "invalid_signature", "reason": "Ed25519 signature verification failed; credential may have been tampered with."}

    # Expiration check
    exp = submitted.get("expires_at")
    if exp:
        try:
            exp_dt = datetime.fromisoformat(str(exp).replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > exp_dt:
                return {"valid": False, "status": "expired", "reason": "Credential has expired.", "signature_valid": True}
        except ValueError:
            return {"valid": False, "status": "malformed_credential", "reason": "Invalid expires_at timestamp."}

    # Registry & revocation check
    if conn is None:
        return {
            "valid": True,
            "status": "signature_valid_revocation_unavailable",
            "signature_valid": True,
            "reason": "Cryptographic signature is valid, but live revocation registry was unavailable.",
        }

    reg = conn.execute(
        select(db.verification.c.revoked, db.verification.c.revoked_at, db.verification.c.revocation_reason)
        .where(db.verification.c.credential_id == submitted["credential_id"])
    ).mappings().one_or_none()

    if reg is None:
        return {
            "valid": False,
            "status": "not_registered",
            "signature_valid": True,
            "reason": "Signature matches issuer key, but credential ID is not in the issuer registry.",
        }

    if reg["revoked"]:
        return {
            "valid": False,
            "status": "revoked",
            "signature_valid": True,
            "revoked_at": reg["revoked_at"].isoformat() if reg["revoked_at"] else None,
            "revocation_reason": reg["revocation_reason"],
            "reason": "Credential is cryptographically authentic but has been revoked by the issuer.",
        }

    return {
        "valid": True,
        "status": "valid_and_active",
        "signature_valid": True,
        "credential_id": submitted["credential_id"],
        "learner_id": submitted["learner_id"],
        "skill_id": submitted["skill_id"],
        "skill_name": submitted["skill_name"],
        "proficiency_level": submitted["proficiency_level"],
        "evidence_count": submitted["evidence_count"],
        "issuer_id": submitted["issuer_id"],
        "public_key_id": key_id,
        "issued_at": submitted["issued_at"],
        "limitation_note": "A valid signature confirms data integrity and issuer authenticity; assessment quality depends on the recorded evaluation method.",
    }
