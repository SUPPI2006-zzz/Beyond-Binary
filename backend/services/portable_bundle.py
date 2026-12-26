"""Portable Proof Bundle 2.0: selective verifiable exports (JSON + printable HTML), Ed25519 verification & offline caveats."""
from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.proof_graph import build_proof_graph
from backend.models import schema as db
from backend.services.credential_service import format_credential_response, verify_submitted_credential
from backend.services.evidence_receipts import list_learner_receipts


def _normalize_json_numbers(obj: Any) -> Any:
    """Normalize whole-number floats (e.g. 1.0 -> 1) so canonical hashes match across JS JSON round-trips."""
    if isinstance(obj, float) and obj.is_integer():
        return int(obj)
    if isinstance(obj, dict):
        return {k: _normalize_json_numbers(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_json_numbers(v) for v in obj]
    return obj


def _canonical_json(payload: Any) -> str:
    return json.dumps(_normalize_json_numbers(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_portable_proof_bundle(
    conn: Connection,
    *,
    learner_id: str,
    trusted_keys: dict[str, str],
    selected_credential_ids: list[str] | None = None,
    selected_receipt_ids: list[str] | None = None,
) -> dict[str, Any]:
    """
    Assemble a privacy-safe, independently inspectable Portable Proof Bundle with SHA-256 manifest root.
    Never embeds private signing keys, interview answers, identity documents, or unpublished drafts.
    """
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
    if selected_credential_ids is not None:
        sel_c = set(selected_credential_ids)
        credentials = [c for c in credentials if c["credential_id"] in sel_c]

    receipts = list_learner_receipts(conn, learner_id=learner_id, limit=100)
    if selected_receipt_ids is not None:
        sel_r = set(selected_receipt_ids)
        receipts = [r for r in receipts if r["receipt_id"] in sel_r]

    proof_graph = build_proof_graph(conn, learner_id=learner_id)

    core_payload = {
        "bundle_version": "bb-portable-bundle-v2.0",
        "learner_id": learner_id,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "issuer_public_keys": trusted_keys,
        "issuer_info": {
            "issuer_name": "Beyond Binary Credential Authority",
            "signature_algorithm": "Ed25519",
            "hash_algorithm": "SHA-256",
            "verification_endpoint": "/api/verify",
            "offline_limitation": "Offline verification confirms Ed25519 signatures and manifest SHA-256 integrity, but CANNOT confirm live revocation status without querying the online issuer endpoint.",
        },
        "credentials": [c["signed_credential"] for c in credentials],
        "qr_verification_links": [
            {
                "credential_id": c["credential_id"],
                "skill_id": c["skill_id"],
                "verify_path": f"/verify?credential_id={c['credential_id']}",
                "revoked_at_export": bool(c.get("revoked")),
                "expires_at": c["signed_credential"].get("expires_at"),
            }
            for c in credentials
        ],
        "evidence_receipts": receipts,
        "proof_graph_summary": proof_graph["summary"],
        "topological_unlock_order": proof_graph["topological_unlock_order"],
        "privacy_exclusions": ["private_interview_transcripts", "identity_documents", "raw_resume_files", "private_signing_keys"],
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
        "issuer_info",
        "credentials",
        "qr_verification_links",
        "evidence_receipts",
        "proof_graph_summary",
        "topological_unlock_order",
        "privacy_exclusions",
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
        "offline_verification_note": "Manifest SHA-256 and Ed25519 signatures verified; confirm live revocation via /api/verify.",
    }


def render_portable_bundle_html(bundle: dict[str, Any]) -> str:
    """Render an XSS-safe standalone printable HTML dossier for Portable Proof Bundle export."""
    esc = html.escape
    creds_html = "".join(
        f"<li><strong>{esc(str(c.get('skill_name') or c.get('skill_id')))}</strong> "
        f"(Level {esc(str(c.get('proficiency_level')))} · ID: {esc(str(c.get('credential_id')))} · "
        f"Expires: {esc(str(c.get('expires_at') or 'N/A'))})</li>"
        for c in (bundle.get("credentials") or [])
    ) or "<li>No verified credentials selected.</li>"
    receipts_html = "".join(
        f"<li><strong>{esc(str(r.get('receipt_id')))}</strong> ({esc(str(r.get('source_type')))} · "
        f"Skill {esc(str(r.get('skill_id')))} · L{esc(str(r.get('proficiency_level')))}) — "
        f"{esc(str(r.get('explanation')))} "
        f"[SHA-256: <code>{esc(str(r.get('evidence_hash'))[:20])}…</code>]</li>"
        for r in (bundle.get("evidence_receipts") or [])
    ) or "<li>No evidence receipts selected.</li>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Beyond Binary Portable Proof Bundle — {esc(str(bundle.get('learner_id')))}</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; color: #0f172a; line-height: 1.5; }}
  .box {{ border: 1px solid #cbd5e1; border-radius: 6px; padding: 1rem; margin: 1rem 0; background: #f8fafc; }}
  code {{ font-family: monospace; font-size: 0.85em; }}
  @media print {{ button {{ display: none; }} }}
</style>
</head>
<body>
  <button onclick="window.print()">Print / Save PDF</button>
  <h1>Beyond Binary Portable Proof Bundle</h1>
  <p>Learner: <strong>{esc(str(bundle.get('learner_id')))}</strong> · Exported: {esc(str(bundle.get('exported_at')))}</p>
  <div class="box">
    <strong>Manifest Root SHA-256:</strong><br />
    <code>{esc(str(bundle.get('manifest_root_hash')))}</code>
    <p><small>Offline limitation: verifies Ed25519 signatures and manifest hash locally; check <code>/api/verify</code> online to confirm live revocation status.</small></p>
  </div>
  <h2>Ed25519 Signed Credentials</h2>
  <ul>{creds_html}</ul>
  <h2>SHA-256 Evidence Receipts</h2>
  <ul>{receipts_html}</ul>
</body>
</html>
"""
