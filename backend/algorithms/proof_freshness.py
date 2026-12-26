"""Proof Freshness Engine using exponential half-life decay and a Min-Heap Priority Queue."""
from __future__ import annotations

import heapq
import math
from datetime import datetime, timezone
from typing import Any

DEFAULT_HALF_LIFE_DAYS = 180.0


def _parse_dt(raw: Any) -> datetime:
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    if isinstance(raw, str) and raw.strip():
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def compute_freshness_score(
    verified_at: Any,
    *,
    now: datetime | None = None,
    half_life_days: float = DEFAULT_HALF_LIFE_DAYS,
    expires_at: Any | None = None,
) -> dict[str, Any]:
    """Compute exponential half-life decay freshness score in [0.0, 1.0]."""
    current = now or datetime.now(timezone.utc)
    verified_dt = _parse_dt(verified_at)
    days_elapsed = max(0.0, (current - verified_dt).total_seconds() / 86400.0)
    score = math.exp(-math.log(2.0) * (days_elapsed / max(1.0, half_life_days)))
    score = round(max(0.0, min(1.0, score)), 3)

    expired = False
    if expires_at is not None:
        exp_dt = _parse_dt(expires_at)
        expired = current > exp_dt

    if expired:
        status = "expired_credential"
    elif score >= 0.75:
        status = "fresh"
    elif score >= 0.45:
        status = "aging"
    else:
        status = "stale"

    return {
        "freshness_score": score,
        "days_since_verified": round(days_elapsed, 1),
        "half_life_days": half_life_days,
        "status": status,
        "needs_reassessment": expired or status in {"aging", "stale"},
    }


def prioritize_freshness_queue(
    skill_evidence: dict[str, dict[str, Any]],
    *,
    required_skill_ids: set[str] | None = None,
    credentials_by_skill: dict[str, list[dict[str, Any]]] | None = None,
    skills_by_id: dict[str, dict[str, Any]] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """
    Use a min-heap priority queue to rank verified skills by re-verification urgency.
    Priority tuple: (urgency_tier, freshness_score, is_not_required, skill_id).
    """
    req_set = required_skill_ids or set()
    creds_map = credentials_by_skill or {}
    sk_map = skills_by_id or {}
    current = now or datetime.now(timezone.utc)

    heap: list[tuple[int, float, int, str, dict[str, Any]]] = []
    by_skill: dict[str, dict[str, Any]] = {}

    for sid, ev in skill_evidence.items():
        verified_at = ev.get("updated_at") or ev.get("created_at") or current
        half_life = 240.0 if (sk_map.get(sid, {}).get("category") in {"Foundations", "Core"}) else DEFAULT_HALF_LIFE_DAYS
        latest_exp = None
        for cred in creds_map.get(sid, []):
            if cred.get("expires_at"):
                latest_exp = cred["expires_at"]
        fresh = compute_freshness_score(verified_at, now=current, half_life_days=half_life, expires_at=latest_exp)
        tier = {"expired_credential": 0, "stale": 1, "aging": 2, "fresh": 3}[fresh["status"]]
        entry = {
            "skill_id": sid,
            "skill_name": sk_map.get(sid, {}).get("name", sid),
            "estimated_level": int(ev.get("estimated_level", 0)),
            "is_target_required": sid in req_set,
            **fresh,
            "recommended_action": (
                "targeted_reassessment"
                if fresh["needs_reassessment"]
                else "up_to_date"
            ),
        }
        by_skill[sid] = entry
        heapq.heappush(heap, (tier, fresh["freshness_score"], 0 if sid in req_set else 1, sid, entry))

    ordered: list[dict[str, Any]] = []
    while heap:
        _, _, _, _, entry = heapq.heappop(heap)
        ordered.append(entry)

    stale_count = sum(1 for x in ordered if x["status"] in {"stale", "expired_credential"})
    aging_count = sum(1 for x in ordered if x["status"] == "aging")
    avg_freshness = round(sum(x["freshness_score"] for x in ordered) / len(ordered), 3) if ordered else 1.0

    return {
        "overall_freshness": avg_freshness,
        "stale_or_expired_count": stale_count,
        "aging_count": aging_count,
        "priority_queue": ordered,
        "by_skill": by_skill,
    }
