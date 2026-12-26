"""Evidence Receipt 2.0: immutable SHA-256 Evidence Receipts, receipt comparison, reviewer feedback & disputed/superseded states."""
from __future__ import annotations

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_confidence_interval(
    confidence: float,
    *,
    evidence_count: int = 1,
    rubric_consistency: float = 0.85,
) -> dict[str, float]:
    """Compute a bounded Wilson-style statistical confidence interval around confidence."""
    c = max(0.05, min(0.99, float(confidence)))
    n = max(1, int(evidence_count))
    spread = min(0.32, (0.28 / math.sqrt(n)) * (1.15 - 0.3 * max(0.0, min(1.0, rubric_consistency))))
    return {
        "point": round(c, 3),
        "low": round(max(0.0, c - spread), 3),
        "high": round(min(1.0, c + spread), 3),
        "sample_size": n,
    }


def _receipt_digest_payload(
    *,
    learner_id: str,
    skill_id: str | None,
    source_type: str,
    source_id: str,
    prompt_hash: str,
    proficiency_level: int,
    confidence: float,
    evaluator_version: str,
    rubric_breakdown: dict[str, Any],
) -> dict[str, Any]:
    return {
        "learner_id": learner_id,
        "skill_id": skill_id,
        "source_type": source_type,
        "source_id": source_id,
        "prompt_hash": prompt_hash,
        "proficiency_level": int(proficiency_level),
        "confidence": round(float(confidence), 4),
        "evaluator_version": evaluator_version,
        "rubric_breakdown": rubric_breakdown,
    }


def issue_evidence_receipt(
    conn: Connection,
    *,
    learner_id: str,
    skill_id: str | None,
    source_type: str,
    source_id: str,
    prompt_text: str,
    response_text: str,
    proficiency_level: int,
    confidence: float,
    rubric_breakdown: dict[str, Any],
    evaluator_version: str,
    explanation: str,
    evidence_count: int = 1,
) -> dict[str, Any]:
    """Create and persist a tamper-evident SHA-256 Evidence Receipt."""
    prompt_hash = hashlib.sha256((prompt_text or "").encode("utf-8")).hexdigest()
    response_digest = hashlib.sha256((response_text or "").encode("utf-8")).hexdigest()
    enriched_rubric = {**(rubric_breakdown or {}), "response_sha256": response_digest}
    digest_input = _receipt_digest_payload(
        learner_id=learner_id,
        skill_id=skill_id,
        source_type=source_type,
        source_id=source_id,
        prompt_hash=prompt_hash,
        proficiency_level=proficiency_level,
        confidence=confidence,
        evaluator_version=evaluator_version,
        rubric_breakdown=enriched_rubric,
    )
    evidence_hash = hashlib.sha256(_canonical_json(digest_input).encode("utf-8")).hexdigest()
    ci = compute_confidence_interval(confidence, evidence_count=evidence_count)
    receipt_id = f"RCP-{uuid.uuid4().hex[:12]}"

    conn.execute(
        db.evidence_receipts.insert().values(
            id=receipt_id,
            learner_id=learner_id,
            skill_id=skill_id,
            source_type=source_type,
            source_id=source_id,
            prompt_hash=prompt_hash,
            evidence_hash=evidence_hash,
            proficiency_level=max(0, min(4, int(proficiency_level))),
            confidence=round(float(confidence), 4),
            confidence_interval=ci,
            rubric_breakdown=enriched_rubric,
            evaluator_version=evaluator_version,
            explanation=explanation,
        )
    )
    return {
        "receipt_id": receipt_id,
        "learner_id": learner_id,
        "skill_id": skill_id,
        "source_type": source_type,
        "source_id": source_id,
        "prompt_hash": prompt_hash,
        "evidence_hash": evidence_hash,
        "proficiency_level": max(0, min(4, int(proficiency_level))),
        "confidence": round(float(confidence), 4),
        "confidence_interval": ci,
        "rubric_breakdown": enriched_rubric,
        "evaluator_version": evaluator_version,
        "explanation": explanation,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


def serialize_receipt(row: dict[str, Any]) -> dict[str, Any]:
    created_at = row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"])
    rb = row.get("rubric_breakdown") if isinstance(row.get("rubric_breakdown"), dict) else {}
    return {
        "receipt_id": row["id"],
        "learner_id": row["learner_id"],
        "skill_id": row["skill_id"],
        "source_type": row["source_type"],
        "source_id": row["source_id"],
        "proof_graph_node_id": f"RCP:{row['id']}",
        "prompt_hash": row["prompt_hash"],
        "evidence_hash": row["evidence_hash"],
        "proficiency_level": row["proficiency_level"],
        "confidence": row["confidence"],
        "confidence_interval": row["confidence_interval"],
        "rubric_breakdown": rb,
        "supporting_evidence": rb.get("supporting_evidence") or [row["source_id"]],
        "missing_evidence": rb.get("missing_evidence") or [],
        "evaluation_source": rb.get("grading_source") or (
            "ai_interview_rubric" if row["source_type"] == "interview" else "deterministic_plus_ai_rubric"
        ),
        "evaluator_version": row["evaluator_version"],
        "explanation": row["explanation"],
        "created_at": created_at,
    }


def verify_receipt_integrity(row: dict[str, Any]) -> bool:
    """Recompute canonical SHA-256 hash and verify receipt has not been altered."""
    digest_input = _receipt_digest_payload(
        learner_id=row["learner_id"],
        skill_id=row.get("skill_id"),
        source_type=row["source_type"],
        source_id=row["source_id"],
        prompt_hash=row["prompt_hash"],
        proficiency_level=row["proficiency_level"],
        confidence=row["confidence"],
        evaluator_version=row["evaluator_version"],
        rubric_breakdown=row.get("rubric_breakdown") or {},
    )
    expected = hashlib.sha256(_canonical_json(digest_input).encode("utf-8")).hexdigest()
    return expected == row.get("evidence_hash")


def _feedback_map_for_receipts(conn: Connection, receipt_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not receipt_ids:
        return {}
    logs = conn.execute(
        select(db.admin_audit_logs)
        .where(
            db.admin_audit_logs.c.action == "evidence_receipt_feedback",
            db.admin_audit_logs.c.target_id.in_(receipt_ids),
        )
        .order_by(db.admin_audit_logs.c.created_at.asc())
    ).mappings().all()
    out: dict[str, dict[str, Any]] = {}
    for lg in logs:
        rid = lg["target_id"]
        ctx = lg.get("context_json") if isinstance(lg.get("context_json"), dict) else {}
        entry = out.setdefault(rid, {"human_review_status": "not_reviewed", "reviewer_feedback": []})
        state = str(ctx.get("review_state", "note"))
        if state in {"human_approved", "disputed", "superseded"}:
            entry["human_review_status"] = state
        entry["reviewer_feedback"].append({
            "actor_id": lg["actor_id"],
            "review_state": state,
            "comment": ctx.get("comment", ""),
            "timestamp": lg["created_at"].isoformat() if hasattr(lg["created_at"], "isoformat") else str(lg["created_at"]),
        })
    return out


def record_receipt_feedback(
    conn: Connection,
    *,
    receipt_id: str,
    actor_id: str,
    review_state: str,
    comment: str,
) -> dict[str, Any]:
    """Attach immutable human review status/dispute/supersede annotation without mutating receipt hash."""
    allowed = {"human_approved", "disputed", "superseded", "note"}
    if review_state not in allowed:
        raise ValueError(f"review_state must be one of {', '.join(sorted(allowed))}.")
    row = conn.execute(select(db.evidence_receipts).where(db.evidence_receipts.c.id == receipt_id)).mappings().one_or_none()
    if row is None:
        raise LookupError("Evidence receipt not found.")
    log_id = f"AUD-{uuid.uuid4().hex[:12]}"
    conn.execute(
        db.admin_audit_logs.insert().values(
            id=log_id,
            actor_id=actor_id,
            action="evidence_receipt_feedback",
            target_id=receipt_id,
            outcome=review_state,
            correlation_id=uuid.uuid4().hex[:12],
            context_json={"review_state": review_state, "comment": comment[:600], "skill_id": row["skill_id"]},
        )
    )
    return {"feedback_id": log_id, "receipt_id": receipt_id, "review_state": review_state, "comment": comment[:600]}


def list_learner_receipts(conn: Connection, learner_id: str, limit: int = 50) -> list[dict[str, Any]]:
    rows = conn.execute(
        select(db.evidence_receipts)
        .where(db.evidence_receipts.c.learner_id == learner_id)
        .order_by(db.evidence_receipts.c.created_at.desc())
        .limit(limit)
    ).mappings().all()
    fb_map = _feedback_map_for_receipts(conn, [r["id"] for r in rows])
    cred_rows = list(
        conn.execute(select(db.credentials.c.id, db.credentials.c.skill_id, db.verification.c.revoked)
                     .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
                     .where(db.credentials.c.learner_id == learner_id)).mappings()
    )
    cred_by_skill: dict[str, list[dict[str, Any]]] = {}
    for cr in cred_rows:
        cred_by_skill.setdefault(cr["skill_id"], []).append({"credential_id": cr["id"], "revoked": bool(cr["revoked"])})

    items = []
    for r in rows:
        item = serialize_receipt(dict(r))
        valid = verify_receipt_integrity(dict(r))
        fb = fb_map.get(r["id"], {"human_review_status": "not_reviewed", "reviewer_feedback": []})
        linked_creds = cred_by_skill.get(r["skill_id"] or "", [])
        item["integrity_valid"] = valid
        item["human_review_status"] = fb["human_review_status"]
        item["reviewer_feedback"] = fb["reviewer_feedback"]
        item["linked_credentials"] = linked_creds
        item["verification_signals"] = {
            "sha256_integrity_valid": valid,
            "human_review_status": fb["human_review_status"],
            "external_source_verified": r["source_type"] == "github",
        }
        items.append(item)
    return items


def compare_receipts(conn: Connection, *, learner_id: str, receipt_ids: list[str]) -> dict[str, Any]:
    """Compare 2+ Evidence Receipts belonging to a learner across level, confidence, rubric & review state."""
    all_rcps = {r["receipt_id"]: r for r in list_learner_receipts(conn, learner_id, limit=100)}
    selected = [all_rcps[rid] for rid in receipt_ids if rid in all_rcps]
    if len(selected) < 2:
        raise ValueError("Select at least two existing receipts belonging to this learner to compare.")
    first, second = selected[0], selected[1]
    return {
        "learner_id": learner_id,
        "compared_receipts": selected[:4],
        "comparison": {
            "proficiency_delta": int(second["proficiency_level"]) - int(first["proficiency_level"]),
            "confidence_delta": round(float(second["confidence"]) - float(first["confidence"]), 4),
            "evaluator_version_changed": first["evaluator_version"] != second["evaluator_version"],
            "both_integrity_valid": bool(first["integrity_valid"] and second["integrity_valid"]),
        },
    }
