"""Reviewer Calibration System 2.0: versioned rubrics, reference benchmarks, inter-rater agreement, discrepancy queue & appeals integration."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.models import schema as db

RUBRIC_VERSION = "bb-cal-rubric-v2.0"

RUBRIC_VERSIONS: list[dict[str, Any]] = [
    {
        "version": "bb-cal-rubric-v1.0",
        "effective_date": "2026-01-01",
        "status": "archived",
        "summary": "Initial 0–4 descriptive reasoning rubric.",
    },
    {
        "version": RUBRIC_VERSION,
        "effective_date": "2026-06-01",
        "status": "active",
        "summary": "Evidence-linked 0–4 rubric requiring mechanism explanation, boundary verification, and concrete artifact provenance.",
    },
]

STANDARDIZED_CALIBRATION_RUBRIC: dict[str, str] = {
    "0": "No relevant technical evidence or inaccurate reasoning.",
    "1": "Surface-level keywords without concrete mechanism or verification.",
    "2": "Partially accurate response; misses an edge case, metric, or root cause.",
    "3": "Clear technical explanation backed by example, debugging step, or verification.",
    "4": "Comprehensive engineering/analytical depth including tradeoffs, boundary checks, and evidence.",
}


def record_calibration_score(
    conn: Connection,
    *,
    reviewer_id: str,
    probe_id: str,
    reviewer_score: int,
    notes: str | None = None,
    rubric_version: str = RUBRIC_VERSION,
) -> dict[str, Any]:
    """Compare a human reviewer's score against an anchor probe benchmark and emit corrective calibration feedback."""
    probe = conn.execute(select(db.probes).where(db.probes.c.id == probe_id)).mappings().one_or_none()
    if probe is None:
        raise ValueError("Fairness probe not found.")

    profile = probe.get("profile") or {}
    anchor = max(0, min(4, int(profile.get("expected_level", 3))))
    rev_score = max(0, min(4, int(reviewer_score)))
    deviation = float(rev_score - anchor)

    if abs(deviation) == 0:
        feedback = f"Exact match with {rubric_version} anchor benchmark (Level {anchor})."
    elif deviation > 0:
        feedback = f"Rated +{int(deviation)} higher than {rubric_version} benchmark (Level {anchor}); verify boundary/edge-case rigor."
    else:
        feedback = f"Rated {int(deviation)} lower than {rubric_version} benchmark (Level {anchor}); avoid under-crediting clear evidence."

    cal_id = f"CAL-{uuid.uuid4().hex[:12]}"
    note_payload = f"[{rubric_version}] {notes}" if notes else f"[{rubric_version}]"
    conn.execute(
        db.reviewer_calibrations.insert().values(
            id=cal_id,
            reviewer_id=reviewer_id,
            probe_id=probe_id,
            reviewer_score=rev_score,
            anchor_score=anchor,
            deviation=deviation,
            notes=note_payload[:600],
        )
    )
    return {
        "calibration_id": cal_id,
        "reviewer_id": reviewer_id,
        "probe_id": probe_id,
        "rubric_version": rubric_version,
        "reviewer_score": rev_score,
        "anchor_score": anchor,
        "deviation": deviation,
        "calibration_feedback": feedback,
        "notes": notes,
    }


def adjudicate_calibration_probe(
    conn: Connection,
    *,
    probe_id: str,
    adjudicated_by: str,
    final_score: int,
    rationale: str,
    rubric_version: str = RUBRIC_VERSION,
) -> dict[str, Any]:
    """Record a human adjudication decision resolving inter-reviewer discrepancy with linked rubric rationale."""
    probe = conn.execute(select(db.probes).where(db.probes.c.id == probe_id)).mappings().one_or_none()
    if probe is None:
        raise ValueError("Fairness probe not found.")
    score_val = max(0, min(4, int(final_score)))
    cal_id = f"CAL-ADJ-{uuid.uuid4().hex[:10]}"
    note_text = f"[ADJUDICATION · {rubric_version}] {rationale.strip()}"
    conn.execute(
        db.reviewer_calibrations.insert().values(
            id=cal_id,
            reviewer_id=adjudicated_by,
            probe_id=probe_id,
            reviewer_score=score_val,
            anchor_score=score_val,
            deviation=0.0,
            notes=note_text[:800],
        )
    )
    return {
        "adjudication_id": cal_id,
        "probe_id": probe_id,
        "rubric_version": rubric_version,
        "adjudicated_by": adjudicated_by,
        "final_calibrated_score": score_val,
        "rationale": rationale.strip(),
    }


def summarize_reviewer_calibration(
    conn: Connection,
    reviewer_id: str | None = None,
    *,
    anonymize_peer_identities: bool = False,
) -> dict[str, Any]:
    """Aggregate MAE, signed bias, pairwise inter-rater agreement, discrepancies, assignment queue & appeals."""
    stmt = select(db.reviewer_calibrations).order_by(db.reviewer_calibrations.c.created_at.desc())
    if reviewer_id:
        stmt = stmt.where(db.reviewer_calibrations.c.reviewer_id == reviewer_id)
    rows = [dict(r) for r in conn.execute(stmt).mappings()]

    by_reviewer: dict[str, list[dict[str, Any]]] = {}
    by_probe: dict[str, list[dict[str, Any]]] = {}
    adjudications: list[dict[str, Any]] = []

    alias_map: dict[str, str] = {}

    def _display_reviewer(raw_id: str) -> str:
        if not anonymize_peer_identities:
            return raw_id
        if raw_id not in alias_map:
            alias_map[raw_id] = f"Reviewer-{len(alias_map) + 1:02d}"
        return alias_map[raw_id]

    for r in rows:
        is_adj = str(r.get("notes") or "").startswith("[ADJUDICATION")
        if is_adj:
            adjudications.append({
                "adjudication_id": r["id"],
                "probe_id": r["probe_id"],
                "adjudicated_by": _display_reviewer(r["reviewer_id"]),
                "final_score": r["reviewer_score"],
                "rationale": str(r["notes"]).replace("[ADJUDICATION]", "").strip(),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            })
            continue
        by_reviewer.setdefault(r["reviewer_id"], []).append(r)
        by_probe.setdefault(r["probe_id"], []).append(r)

    summaries: list[dict[str, Any]] = []
    for rid, items in sorted(by_reviewer.items()):
        devs = [float(i["deviation"]) for i in items]
        mae = round(sum(abs(d) for d in devs) / len(devs), 3)
        bias = round(sum(devs) / len(devs), 3)
        reliability = round(max(0.0, min(100.0, 100.0 * (1.0 - mae / 4.0))), 1)
        if abs(bias) >= 0.75:
            status = "lenient_drift" if bias > 0 else "strict_drift"
        elif mae >= 1.0:
            status = "recalibration_recommended"
        else:
            status = "calibrated"
        summaries.append({
            "reviewer_id": _display_reviewer(rid),
            "probes_evaluated": len(items),
            "mean_absolute_error": mae,
            "signed_bias": bias,
            "reliability_score": reliability,
            "calibration_status": status,
        })

    discrepancies: list[dict[str, Any]] = []
    review_queue: list[dict[str, Any]] = []
    pair_total = 0
    pair_agree_within_1 = 0
    for pid, p_items in sorted(by_probe.items()):
        if len(p_items) >= 2:
            scores = [int(x["reviewer_score"]) for x in p_items]
            spread = max(scores) - min(scores)
            for i in range(len(p_items)):
                for j in range(i + 1, len(p_items)):
                    pair_total += 1
                    if abs(int(p_items[i]["reviewer_score"]) - int(p_items[j]["reviewer_score"])) <= 1:
                        pair_agree_within_1 += 1
            if spread >= 2:
                adj = next((a for a in adjudications if a["probe_id"] == pid), None)
                item = {
                    "probe_id": pid,
                    "score_spread": spread,
                    "scores": [{"reviewer_id": _display_reviewer(x["reviewer_id"]), "score": x["reviewer_score"]} for x in p_items],
                    "status": "adjudicated" if adj else "needs_adjudication",
                    "adjudication": adj,
                }
                discrepancies.append(item)
                if not adj:
                    review_queue.append({
                        "queue_type": "score_discrepancy",
                        "target_id": pid,
                        "priority": "high" if spread >= 3 else "medium",
                        "reason": f"Reviewer spread of {spread} levels requires human adjudication.",
                    })

    # Integrate open learner integrity appeals into the Review Assignment Queue (redacting PII when anonymized)
    open_appeals = list(
        conn.execute(
            select(db.integrity_appeals)
            .where(db.integrity_appeals.c.status == "pending_review")
            .order_by(db.integrity_appeals.c.created_at.desc())
            .limit(10)
        ).mappings()
    )
    for ap in open_appeals:
        review_queue.append({
            "queue_type": "learner_appeal",
            "target_id": ap["id"],
            "flag_id": ap["flag_id"],
            "learner_id": None if anonymize_peer_identities else ap["learner_id"],
            "priority": "high",
            "reason": str(ap["reason"])[:160],
        })

    inter_rater_agreement_pct = round((pair_agree_within_1 / pair_total) * 100.0, 1) if pair_total else 100.0
    recent_history = [
        {
            "calibration_id": r["id"],
            "reviewer_id": _display_reviewer(r["reviewer_id"]),
            "probe_id": r["probe_id"],
            "reviewer_score": r["reviewer_score"],
            "anchor_score": r["anchor_score"],
            "deviation": r["deviation"],
            "notes": r["notes"],
            "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
        }
        for r in rows[:25]
    ]

    return {
        "active_rubric_version": RUBRIC_VERSION,
        "rubric_versions": RUBRIC_VERSIONS,
        "standardized_rubric": STANDARDIZED_CALIBRATION_RUBRIC,
        "reviewers": summaries,
        "inter_rater_agreement_pct": inter_rater_agreement_pct,
        "observed_pair_count": pair_total,
        "calibration_disclaimer": "Agreement metrics reflect observed anchor probe evaluations only and do not extrapolate external statistical accuracy.",
        "discrepancies": discrepancies,
        "review_assignment_queue": review_queue,
        "adjudications": adjudications,
        "recent_history": recent_history,
        "total_calibrations": len(rows),
    }
