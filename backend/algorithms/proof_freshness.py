"""Proof Freshness Engine 2.0: configurable skill policies, 6 lifecycle states, history preservation & Min-Heap Priority Queue."""
from __future__ import annotations

import heapq
import math
from datetime import datetime, timezone
from typing import Any

DEFAULT_HALF_LIFE_DAYS = 180.0

FRESHNESS_POLICY_BY_CATEGORY: dict[str, dict[str, Any]] = {
    "Foundations": {"half_life_days": 240.0, "policy_label": "Foundational 240d half-life"},
    "Core": {"half_life_days": 240.0, "policy_label": "Core CS 240d half-life"},
    "Programming": {"half_life_days": 180.0, "policy_label": "Language 180d half-life"},
    "Web": {"half_life_days": 150.0, "policy_label": "Frontend/Web 150d half-life"},
    "AI & Data": {"half_life_days": 120.0, "policy_label": "Fast-evolving AI/Data 120d half-life"},
    "Security": {"half_life_days": 120.0, "policy_label": "Security 120d half-life"},
}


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
    revoked: bool = False,
) -> dict[str, Any]:
    """
    Compute exponential half-life decay freshness score in [0.0, 1.0].
    Age NEVER silently mutates or lowers historical earned proficiency levels;
    instead it sets explicit lifecycle status & reassessment reminders.
    """
    current = now or datetime.now(timezone.utc)
    verified_dt = _parse_dt(verified_at)
    days_elapsed = max(0.0, (current - verified_dt).total_seconds() / 86400.0)
    score = math.exp(-math.log(2.0) * (days_elapsed / max(1.0, half_life_days)))
    score = round(max(0.0, min(1.0, score)), 3)

    expired = False
    if expires_at is not None:
        exp_dt = _parse_dt(expires_at)
        expired = current > exp_dt

    if revoked:
        status = "revoked_credential"
    elif expired:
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
        "needs_reassessment": revoked or expired or status in {"aging", "stale"},
        "historical_score_preserved": True,
    }


def prioritize_freshness_queue(
    skill_evidence: dict[str, dict[str, Any]],
    *,
    required_skill_ids: set[str] | None = None,
    credentials_by_skill: dict[str, list[dict[str, Any]]] | None = None,
    skills_by_id: dict[str, dict[str, Any]] | None = None,
    unverified_claim_ids: set[str] | None = None,
    custom_policies: dict[str, float] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """
    Use a Min-Heap Priority Queue to rank verified & claimed skills across all 6 lifecycle states:
    revoked_credential -> expired_credential -> stale -> unverified_claim -> aging -> fresh.
    """
    req_set = required_skill_ids or set()
    creds_map = credentials_by_skill or {}
    sk_map = skills_by_id or {}
    unverified_set = (unverified_claim_ids or set()) - set(skill_evidence.keys())
    custom = custom_policies or {}
    current = now or datetime.now(timezone.utc)

    heap: list[tuple[int, float, int, str, dict[str, Any]]] = []
    by_skill: dict[str, dict[str, Any]] = {}

    tier_map = {
        "revoked_credential": 0,
        "expired_credential": 1,
        "stale": 2,
        "unverified_claim": 3,
        "aging": 4,
        "fresh": 5,
    }

    for sid, ev in skill_evidence.items():
        verified_at = ev.get("updated_at") or ev.get("created_at") or current
        cat = str(sk_map.get(sid, {}).get("category") or "")
        pol = FRESHNESS_POLICY_BY_CATEGORY.get(cat, {"half_life_days": DEFAULT_HALF_LIFE_DAYS, "policy_label": "Standard 180d half-life"})
        half_life = float(custom.get(sid, pol["half_life_days"]))

        cred_list = creds_map.get(sid, [])
        latest_exp = None
        has_active = any(not bool(c.get("revoked")) for c in cred_list)
        all_revoked = bool(cred_list) and not has_active
        for cred in cred_list:
            if cred.get("expires_at"):
                latest_exp = cred["expires_at"]

        fresh = compute_freshness_score(
            verified_at,
            now=current,
            half_life_days=half_life,
            expires_at=latest_exp,
            revoked=all_revoked,
        )
        # Upcoming reassessment window (days remaining until dropping below 0.75 'fresh' threshold)
        days_until_aging = max(0.0, half_life * (-math.log(0.75) / math.log(2.0)) - fresh["days_since_verified"])
        entry = {
            "skill_id": sid,
            "skill_name": sk_map.get(sid, {}).get("name", sid),
            "category": cat,
            "policy_label": pol["policy_label"],
            "estimated_level": int(ev.get("estimated_level", 0)),
            "is_target_required": sid in req_set,
            **fresh,
            "days_until_reassessment_due": round(days_until_aging, 1),
            "recommended_action": (
                "targeted_reassessment"
                if fresh["needs_reassessment"]
                else ("schedule_upcoming_review" if days_until_aging <= 30 else "up_to_date")
            ),
        }
        by_skill[sid] = entry
        heapq.heappush(heap, (tier_map[fresh["status"]], fresh["freshness_score"], 0 if sid in req_set else 1, sid, entry))

    for sid in sorted(unverified_set):
        cat = str(sk_map.get(sid, {}).get("category") or "")
        entry = {
            "skill_id": sid,
            "skill_name": sk_map.get(sid, {}).get("name", sid),
            "category": cat,
            "policy_label": "Unverified resume claim",
            "estimated_level": 0,
            "is_target_required": sid in req_set,
            "freshness_score": 0.0,
            "days_since_verified": 0.0,
            "half_life_days": DEFAULT_HALF_LIFE_DAYS,
            "status": "unverified_claim",
            "needs_reassessment": True,
            "historical_score_preserved": True,
            "days_until_reassessment_due": 0.0,
            "recommended_action": "verify_with_practical_assessment",
        }
        by_skill[sid] = entry
        heapq.heappush(heap, (tier_map["unverified_claim"], 0.0, 0 if sid in req_set else 1, sid, entry))

    ordered: list[dict[str, Any]] = []
    while heap:
        _, _, _, _, entry = heapq.heappop(heap)
        ordered.append(entry)

    evidenced_only = [x for x in ordered if x["status"] != "unverified_claim"]
    avg_freshness = round(sum(x["freshness_score"] for x in evidenced_only) / len(evidenced_only), 3) if evidenced_only else 1.0

    return {
        "overall_freshness": avg_freshness,
        "stale_or_expired_count": sum(1 for x in ordered if x["status"] in {"stale", "expired_credential", "revoked_credential"}),
        "aging_count": sum(1 for x in ordered if x["status"] == "aging"),
        "revoked_count": sum(1 for x in ordered if x["status"] == "revoked_credential"),
        "unverified_claims_count": sum(1 for x in ordered if x["status"] == "unverified_claim"),
        "upcoming_reminders": [x for x in ordered if not x["needs_reassessment"] and x["days_until_reassessment_due"] <= 30],
        "priority_queue": ordered,
        "by_skill": by_skill,
    }
