"""Immutable SHA-256 Evidence Receipts with statistical confidence intervals."""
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
    return {
        "receipt_id": row["id"],
        "learner_id": row["learner_id"],
        "skill_id": row["skill_id"],
        "source_type": row["source_type"],
        "source_id": row["source_id"],
        "prompt_hash": row["prompt_hash"],
        "evidence_hash": row["evidence_hash"],
        "proficiency_level": row["proficiency_level"],
        "confidence": row["confidence"],
        "confidence_interval": row["confidence_interval"],
        "rubric_breakdown": row["rubric_breakdown"],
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


def list_learner_receipts(conn: Connection, learner_id: str, limit: int = 50) -> list[dict[str, Any]]:
    rows = conn.execute(
        select(db.evidence_receipts)
        .where(db.evidence_receipts.c.learner_id == learner_id)
        .order_by(db.evidence_receipts.c.created_at.desc())
        .limit(limit)
    ).mappings().all()
    items = []
    for r in rows:
        item = serialize_receipt(dict(r))
        item["integrity_valid"] = verify_receipt_integrity(dict(r))
        items.append(item)
    return items
