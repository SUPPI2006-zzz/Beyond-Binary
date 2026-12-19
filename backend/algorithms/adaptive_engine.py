"""Custom adaptive assessment engine using hash maps, sorted arrays + binary search, sets, and priority queues."""
from __future__ import annotations

import bisect
import heapq
from typing import Any

from backend.algorithms.challenge_bank import PRACTICAL_CHALLENGES

SESSION_MODES: dict[str, int] = {
    "quick": 5,
    "standard": 10,
    "deep": 15,
}


def build_challenge_pool(organizer_items: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """
    Build hash maps for O(1) challenge lookup and sorted-by-difficulty lists per skill.
    """
    by_id: dict[str, dict[str, Any]] = {}
    by_skill: dict[str, list[dict[str, Any]]] = {}

    for c in PRACTICAL_CHALLENGES:
        item = {
            **c,
            "source_kind": "practical",
            "answer_key": None,
        }
        by_id[item["id"]] = item
        by_skill.setdefault(item["skill_id"], []).append(item)

    for row in organizer_items:
        item = {
            "id": row["id"],
            "skill_id": row["skill_id"],
            "challenge_type": row["kind"],
            "difficulty": float(row["difficulty"]),
            "difficulty_tier": "beginner" if row["difficulty"] < -0.5 else ("advanced" if row["difficulty"] > 0.8 else "intermediate"),
            "prompt_en": row["prompt"],
            "prompt_kn": row["prompt"],  # Organizer items are English; practical bank has native Kannada
            "expected_evidence": [],
            "rubric": {"0": "Incorrect", "4": "Exact match"},
            "estimated_minutes": 2,
            "follow_up_ids": [],
            "source_kind": "organizer_item",
            "answer_key": row.get("answer_key"),
        }
        by_id[item["id"]] = item
        by_skill.setdefault(item["skill_id"], []).append(item)

    # Sort each skill's array by (difficulty, source_kind != 'practical', id) for binary search
    for sid in by_skill:
        by_skill[sid].sort(key=lambda x: (x["difficulty"], 0 if x["source_kind"] == "practical" else 1, x["id"]))

    return by_id, by_skill


def select_by_binary_search(
    sorted_items: list[dict[str, Any]],
    target_difficulty: float,
    attempted_ids: set[str],
    prefer_practical: bool = True,
) -> dict[str, Any] | None:
    """Use binary search (`bisect_left`) on a difficulty-sorted array to pick the closest unattempted challenge."""
    candidates = [it for it in sorted_items if it["id"] not in attempted_ids]
    if not candidates:
        return None
    if prefer_practical:
        practical = [it for it in candidates if it["source_kind"] == "practical"]
        if practical:
            candidates = practical

    diffs = [it["difficulty"] for it in candidates]
    idx = bisect.bisect_left(diffs, target_difficulty)
    if idx == 0:
        return candidates[0]
    if idx >= len(candidates):
        return candidates[-1]
    before = candidates[idx - 1]
    after = candidates[idx]
    return before if abs(before["difficulty"] - target_difficulty) <= abs(after["difficulty"] - target_difficulty) else after


def initialize_session_state(
    *,
    required_skill_ids: list[str],
    resume_claimed_ids: set[str],
    existing_evidence: dict[str, dict[str, Any]],
    target_skill_id: str | None = None,
) -> dict[str, Any]:
    """Initialize adaptive session state with priority-ordered skills."""
    skill_set: set[str] = set(required_skill_ids) | set(resume_claimed_ids)
    if target_skill_id:
        skill_set.add(target_skill_id)
    if not skill_set:
        skill_set = {"S01", "S05", "S07"}

    skill_states: dict[str, dict[str, Any]] = {}
    for sid in sorted(skill_set):
        prior = existing_evidence.get(sid)
        prior_level = int(prior["estimated_level"]) if prior else 0
        start_diff = -0.8 if prior_level <= 1 else (0.2 if prior_level == 2 else 1.2)
        skill_states[sid] = {
            "skill_id": sid,
            "is_required": sid in required_skill_ids,
            "is_resume_claimed": sid in resume_claimed_ids,
            "target_difficulty": start_diff,
            "session_evidence_count": 0,
            "scores": [],
            "difficulties": [],
            "pending_follow_up_id": None,
            "last_reason": "initial_priority",
        }

    return {
        "skill_states": skill_states,
        "attempted_ids": [],
        "selection_log": [],
        "drafts": {},
    }


def select_next_challenge(
    state: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    by_skill: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, Any] | None, str]:
    """
    Use a min-heap priority queue to pick the next skill needing evidence,
    then binary search to pick the closest difficulty challenge.
    """
    attempted: set[str] = set(state.get("attempted_ids", []))
    skill_states: dict[str, dict[str, Any]] = state["skill_states"]

    # Check if any skill has a pending diagnostic follow-up
    for sid in sorted(skill_states):
        f_id = skill_states[sid].get("pending_follow_up_id")
        if f_id and f_id not in attempted and f_id in by_id:
            skill_states[sid]["pending_follow_up_id"] = None
            reason = f"diagnostic_follow_up_for_{sid}"
            state["selection_log"].append({"challenge_id": f_id, "skill_id": sid, "reason": reason})
            return by_id[f_id], reason

    # Priority queue: fewer session evidence first, then required skills, then resume claims
    heap: list[tuple[int, int, int, str]] = []
    for sid, st in skill_states.items():
        if sid not in by_skill:
            continue
        heapq.heappush(
            heap,
            (
                int(st["session_evidence_count"]),
                0 if st["is_required"] else 1,
                0 if st["is_resume_claimed"] else 1,
                sid,
            ),
        )

    while heap:
        _, _, _, sid = heapq.heappop(heap)
        st = skill_states[sid]
        picked = select_by_binary_search(by_skill[sid], float(st["target_difficulty"]), attempted)
        if picked is not None:
            if st["session_evidence_count"] == 0 and st["is_resume_claimed"]:
                reason = f"verify_resume_claim_{sid}_at_difficulty_{st['target_difficulty']}"
            elif st["session_evidence_count"] == 0:
                reason = f"untested_required_skill_{sid}_at_difficulty_{st['target_difficulty']}"
            else:
                reason = f"{st.get('last_reason', 'adaptive_step')}_{sid}_at_difficulty_{st['target_difficulty']}"
            state["selection_log"].append({"challenge_id": picked["id"], "skill_id": sid, "reason": reason})
            return picked, reason

    # Fallback: any unattempted practical challenge from any skill
    for sid in sorted(by_skill):
        picked = select_by_binary_search(by_skill[sid], 0.0, attempted)
        if picked is not None:
            reason = f"breadth_coverage_{sid}"
            state["selection_log"].append({"challenge_id": picked["id"], "skill_id": sid, "reason": reason})
            return picked, reason

    return None, "pool_exhausted"


def update_adaptation_after_attempt(
    state: dict[str, Any],
    *,
    challenge: dict[str, Any],
    score: int,
) -> dict[str, Any]:
    """Adjust difficulty and queue diagnostic follow-up based on evaluated score (0..4)."""
    sid = challenge["skill_id"]
    attempted = set(state.get("attempted_ids", []))
    attempted.add(challenge["id"])
    state["attempted_ids"] = sorted(attempted)

    st = state["skill_states"].setdefault(
        sid,
        {
            "skill_id": sid,
            "is_required": False,
            "is_resume_claimed": False,
            "target_difficulty": 0.0,
            "session_evidence_count": 0,
            "scores": [],
            "difficulties": [],
            "pending_follow_up_id": None,
            "last_reason": "added_dynamically",
        },
    )
    st["session_evidence_count"] += 1
    st["scores"].append(int(score))
    st["difficulties"].append(float(challenge["difficulty"]))

    old_diff = float(st["target_difficulty"])
    if score >= 3:
        st["target_difficulty"] = round(min(2.25, old_diff + 0.9), 2)
        st["last_reason"] = "difficulty_increased_after_strong_answer"
    elif score == 2:
        st["target_difficulty"] = round(old_diff, 2)
        st["last_reason"] = "similar_level_diagnostic_after_partial_answer"
        follow_ups = [fid for fid in challenge.get("follow_up_ids", []) if fid not in attempted]
        if follow_ups:
            st["pending_follow_up_id"] = follow_ups[0]
    else:
        st["target_difficulty"] = round(max(-2.0, old_diff - 0.9), 2)
        st["last_reason"] = "difficulty_decreased_after_weak_answer"

    # Contradictory evidence check (e.g. strong followed by weak)
    if len(st["scores"]) >= 2 and st["scores"][-2] >= 3 and score <= 1:
        st["last_reason"] = "contradictory_evidence_diagnostic"

    return st


def aggregate_skill_proficiency(scores: list[int], difficulties: list[float]) -> tuple[int, float, str]:
    """
    Aggregate evidence into organizer proficiency level (0..4) + confidence (0..1).

    Prevents a single beginner question from establishing advanced proficiency.
    """
    n = len(scores)
    if n == 0:
        return 0, 0.0, "No demonstrated evidence yet (insufficient evidence)."

    weights = [max(0.5, 1.0 + (d + 1.5) * 0.35) for d in difficulties]
    weighted_avg = sum(s * w for s, w in zip(scores, weights)) / sum(weights)
    max_diff = max(difficulties)

    if weighted_avg < 0.75:
        level = 0
    elif weighted_avg < 1.75:
        level = 1
    elif weighted_avg < 2.65:
        level = 2
    elif weighted_avg < 3.45:
        level = 3
    else:
        level = 4

    # Guardrail: prevent single/beginner-only items from inflating to Level 3 or 4
    if n == 1 and max_diff < 0.0 and level > 2:
        level = 2
    if level >= 3 and (n < 2 or max_diff < 0.0):
        level = 2
    if level == 4 and (n < 2 or max_diff < 1.0):
        level = 3

    confidence = round(min(0.95, 0.35 + 0.18 * n + (0.1 if max_diff >= 0.5 else 0.0)), 2)
    explanation = (
        f"Estimated Level {level} from {n} evaluated challenge(s) "
        f"(weighted score {weighted_avg:.2f}/4.0, max difficulty {max_diff:.2f})."
    )
    return level, confidence, explanation
