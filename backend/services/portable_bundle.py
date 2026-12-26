"""Portable Proof Bundle: offline-verifiable credential + Evidence Receipt + Proof Graph archive."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.proof_graph import build_proof_graph
from backend.models import schema as db
from backend.services.credential_service import format_credential_response, verify_submitted_credential
from backend.services.evidence_receipts import list_learner_receipts


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_portable_proof_bundle(
    conn: Connection,
    *,
    learner_id: str,
    trusted_keys: dict[str, str],
) -> dict[str, Any]:
    """Assemble a self-contained verifiable Portable Proof Bundle with SHA-256 manifest root."""
    cred_rows = conn.execute(
        select(db.credentials, db.verification.c.revoked, db.verification.c.revocation_reason)
        .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
        .where(db.credentials.c.learner_id == learner_id)
        .order_by(db.credentials.c.issued_at.desc())
    ).mappings().all()

    credentials = [
        format_credential_response(dict(r), revoked=r["revoked"], revocation_reason=r["revocation_reason"])
        for r in cred_rows
    ]
    receipts = list_learner_receipts(conn, learner_id=learner_id, limit=100)
    proof_graph = build_proof_graph(conn, learner_id=learner_id)

    core_payload = {
        "bundle_version": "bb-portable-bundle-v1.0",
        "learner_id": learner_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "issuer_public_keys": trusted_keys,
        "credentials": [c["signed_credential"] for c in credentials],
        "evidence_receipts": receipts,
        "proof_graph_summary": proof_graph["summary"],
        "topological_unlock_order": proof_graph["topological_unlock_order"],
    }
    manifest_root_hash = hashlib.sha256(_canonical_json(core_payload).encode("utf-8")).hexdigest()
    return {
        **core_payload,
        "manifest_root_hash": manifest_root_hash,
    }


def verify_portable_bundle(
    conn: Connection,
    bundle: dict[str, Any],
    *,
    trusted_keys: dict[str, str],
) -> dict[str, Any]:
    """Verify a submitted Portable Proof Bundle's manifest hash and every embedded Ed25519 credential."""
    if not isinstance(bundle, dict) or "manifest_root_hash" not in bundle:
        return {"valid": False, "reason": "Missing manifest_root_hash."}

    submitted_hash = bundle.get("manifest_root_hash")
    core_keys = (
        "bundle_version",
        "learner_id",
        "exported_at",
        "issuer_public_keys",
        "credentials",
        "evidence_receipts",
        "proof_graph_summary",
        "topological_unlock_order",
    )
    reconstructed = {k: bundle[k] for k in core_keys if k in bundle}
    expected_hash = hashlib.sha256(_canonical_json(reconstructed).encode("utf-8")).hexdigest()
    manifest_valid = expected_hash == submitted_hash

    merged_keys = {**trusted_keys, **(bundle.get("issuer_public_keys") or {})}
    cred_results = []
    for cred in bundle.get("credentials") or []:
        res = verify_submitted_credential(conn, cred, trusted_keys=merged_keys)
        cred_results.append({
            "credential_id": cred.get("credential_id"),
            "skill_id": cred.get("skill_id"),
            "valid": res["valid"],
            "status": res["status"],
        })

    all_creds_valid = all(c["valid"] for c in cred_results) if cred_results else True
    return {
        "valid": bool(manifest_valid and all_creds_valid),
        "manifest_integrity_valid": manifest_valid,
        "credentials_checked": len(cred_results),
        "all_credentials_valid": all_creds_valid,
        "credential_results": cred_results,
        "receipts_count": len(bundle.get("evidence_receipts") or []),
    }
