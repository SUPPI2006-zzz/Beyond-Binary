"""Custom adaptive assessment engine using hash maps, sorted arrays + binary search, graphs/topo-sort, inverted index, TF-IDF cosine, greedy scheduling & min-heap priority queues."""
from __future__ import annotations

import bisect
import hashlib
import heapq
import math
import random
import re
from collections import Counter, defaultdict
from typing import Any

from backend.algorithms.challenge_bank import PRACTICAL_CHALLENGES
from backend.algorithms.knowledge_graph import SkillKnowledgeGraph

SESSION_MODES: dict[str, int] = {
    "quick": 5,
    "standard": 10,
    "deep": 15,
}

_VARIANT_NAMES = ("Asha", "Kiran", "Meera", "Dev", "Rohan", "Nisha")
_VARIANT_SYSTEMS = ("Clinic Queue API", "Campus Library Tracker", "Warehouse Inventory Service", "Solar Telemetry Pipeline")


def validate_challenge_definition(item: dict[str, Any]) -> bool:
    """Validate that a generated/selected challenge has non-empty prompt and valid rubric."""
    if not item.get("id") or not item.get("skill_id"):
        return False
    if not (item.get("prompt_en") or "").strip():
        return False
    if not isinstance(item.get("rubric"), dict) or not item.get("rubric"):
        return False
    return True


def build_challenge_pool(
    organizer_items: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """
    Build hash maps for O(1) challenge lookup and sorted-by-difficulty lists per skill.
    """
    by_id: dict[str, dict[str, Any]] = {}
    by_skill: dict[str, list[dict[str, Any]]] = {}

    for c in PRACTICAL_CHALLENGES:
        item = {
            **c,
            "question_format": c.get("question_format") or c.get("challenge_type"),
            "source_kind": "practical",
            "answer_key": c.get("answer_key"),
        }
        by_id[item["id"]] = item
        by_skill.setdefault(item["skill_id"], []).append(item)

    for row in organizer_items:
        item = {
            "id": row["id"],
            "skill_id": row["skill_id"],
            "challenge_type": row["kind"],
            "question_format": row["kind"],
            "difficulty": float(row["difficulty"]),
            "difficulty_tier": "beginner" if row["difficulty"] < -0.5 else ("advanced" if row["difficulty"] > 0.8 else "intermediate"),
            "prompt_en": row["prompt"],
            "prompt_kn": row["prompt"],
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


def compute_topological_skill_order(
    skills_by_id: dict[str, dict[str, Any]],
    prereq_edges: list[tuple[str, str]],
) -> dict[str, int]:
    """Use SkillKnowledgeGraph (DAG + Kahn's topological sort) to rank prerequisite foundations first."""
    kg = SkillKnowledgeGraph(skills_by_id, prereq_edges)
    order = kg.topological_sort(list(skills_by_id.keys()))
    return {sid: idx for idx, sid in enumerate(order)}


def build_question_inverted_index(by_id: dict[str, dict[str, Any]]) -> dict[str, set[str]]:
    """Build inverted index mapping skill_id, format, domain, and content tokens -> challenge IDs."""
    index: dict[str, set[str]] = defaultdict(set)
    for cid, ch in by_id.items():
        index[f"skill:{ch['skill_id']}"].add(cid)
        index[f"type:{ch.get('challenge_type', '')}"].add(cid)
        if ch.get("domain"):
            index[f"domain:{ch['domain']}"].add(cid)
        tokens = re.findall(r"[a-z0-9]{3,}", f"{ch.get('prompt_en', '')} {ch.get('domain', '')}".lower())
        for tok in tokens:
            index[tok].add(cid)
    return dict(index)


def search_questions_tfidf(
    by_id: dict[str, dict[str, Any]],
    query_text: str,
    *,
    top_k: int = 8,
) -> list[tuple[str, float]]:
    """Match & rank relevant challenges against a role/topic query using TF-IDF + cosine similarity."""
    q_tokens = re.findall(r"[a-z0-9]{2,}", (query_text or "").lower())
    if not q_tokens or not by_id:
        return []
    items = list(by_id.values())
    docs_tokens = [
        re.findall(r"[a-z0-9]{2,}", f"{it.get('domain', '')} {it.get('challenge_type', '')} {it.get('prompt_en', '')}".lower())
        for it in items
    ]
    n_docs = len(docs_tokens)
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        df.update(set(toks))

    def _vec(toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        total = max(1, len(toks))
        return {t: (c / total) * (math.log((1 + n_docs) / (1 + df.get(t, 0))) + 1.0) for t, c in tf.items()}

    qv = _vec(q_tokens)
    qnorm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    scored: list[tuple[str, float]] = []
    for it, dtoks in zip(items, docs_tokens):
        dv = _vec(dtoks)
        dnorm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        cos = sum(qv.get(k, 0.0) * v for k, v in dv.items()) / (qnorm * dnorm)
        if cos > 0:
            scored.append((it["id"], round(cos, 4)))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored[:top_k]


def generate_question_variant(
    challenge: dict[str, Any],
    *,
    variant_seed: str | None,
    role_title: str | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """
    Create a deterministic, reproducible personalized variant of a challenge using `variant_seed`.
    Modifies datasets, numeric parameters, constraints, scenario labels, and MCQ/MSQ option ordering
    while keeping `expected_evidence` and `answer_key` strictly synchronized and validated.
    """
    variant = {
        **challenge,
        "expected_evidence": list(challenge.get("expected_evidence") or []),
        "rubric": dict(challenge.get("rubric") or {}),
    }
    if not variant_seed:
        return variant

    seed_int = int(hashlib.sha256(f"{variant_seed}:{challenge['id']}".encode("utf-8")).hexdigest()[:12], 16)
    rng = random.Random(seed_int)
    cid = challenge["id"]
    prompt_en = variant["prompt_en"]
    prompt_kn = variant["prompt_kn"]

    # 1. Parameterized dataset variation for Python even-sum (C001)
    if cid == "C001":
        evens = [rng.choice([2, 4, 6, 8]), rng.choice([2, 4, 6, 8]), rng.choice([4, 6, 8, 10])]
        odds = [rng.choice([1, 3, 5, 7]), rng.choice([3, 5, 7, 9])]
        dataset = [odds[0], evens[0], odds[1], evens[1], evens[2]]
        expected_sum = sum(evens)
        ds_str = str(dataset)
        prompt_en = prompt_en.replace("[1, 2, 3, 4, 6]", ds_str)
        prompt_kn = prompt_kn.replace("[1, 2, 3, 4, 6]", ds_str)
        variant["expected_evidence"] = [str(expected_sum), "even", "0", "empty", "loop", "modulo"]

    # 2. Parameterized numerical calculation (C031)
    elif cid == "C031":
        batches = [(80, 12, "15"), (160, 24, "15"), (200, 36, "18"), (250, 35, "14"), (150, 33, "22")]
        total_req, failed_req, pct = rng.choice(batches)
        prompt_en = f"A telemetry batch processed {total_req} API requests, and {failed_req} failed validation. Compute the failure percentage (numeric value only, e.g. `{pct}`)."
        prompt_kn = f"ಒಂದು ಟೆಲಿಮೆಟ್ರಿ ಬ್ಯಾಚ್ {total_req} API ವಿನಂತಿಗಳನ್ನು ಸಂಸ್ಕರಿಸಿದೆ ಮತ್ತು {failed_req} ವಿಫಲವಾಗಿವೆ. ವಿಫಲತೆಯ ಶೇಕಡಾವಾರು ಪ್ರಮಾಣವನ್ನು ಲೆಕ್ಕಹಾಕಿ (ಸಂಖ್ಯೆ ಮಾತ್ರ)."
        variant["answer_key"] = pct
        variant["expected_evidence"] = [pct]

    # 3. Deterministic option permutation with key remapping for MCQ / MSQ
    elif variant.get("options") and variant.get("challenge_type") in {"mcq", "msq"}:
        orig_opts = list(variant["options"])
        orig_key_raw = str(variant.get("answer_key") or "")
        correct_texts = {
            opt["text"]
            for opt in orig_opts
            if opt["key"] in {k.strip().upper() for k in orig_key_raw.split(",") if k.strip()}
        }
        shuffled = [dict(o) for o in orig_opts]
        rng.shuffle(shuffled)
        labels = ["A", "B", "C", "D", "E"][:len(shuffled)]
        remapped_opts: list[dict[str, str]] = []
        new_keys: list[str] = []
        for lbl, opt in zip(labels, shuffled):
            remapped_opts.append({"key": lbl, "text": opt["text"]})
            if opt["text"] in correct_texts:
                new_keys.append(lbl)
        opt_lines = "\n".join(f"{o['key']}) {o['text']}" for o in remapped_opts)
        header_en = prompt_en.split("\n")[0]
        header_kn = prompt_kn.split("\n")[0]
        prompt_en = f"{header_en}\n{opt_lines}"
        prompt_kn = f"{header_kn}\n{opt_lines}"
        variant["options"] = remapped_opts
        variant["answer_key"] = ", ".join(new_keys) if variant["challenge_type"] == "msq" else (new_keys[0] if new_keys else orig_key_raw)

    # 4. Scenario / System / Dataset / Constraint parametrization for other challenges
    else:
        sys_name = rng.choice(_VARIANT_SYSTEMS)
        lead_name = rng.choice(_VARIANT_NAMES)
        scale_factor = rng.choice(["5x", "10x", "20x"])
        prompt_en = f"[Variant · {variant_seed[:8]} · Context: {sys_name} (Lead: {lead_name}, Scale: {scale_factor})]\n{prompt_en}"
        prompt_kn = f"[ರೂಪಾಂತರ · {variant_seed[:8]} · ಸಂದರ್ಭ: {sys_name}]\n{prompt_kn}"

    if role_title and language == "en":
        prompt_en = f"[Role Variant · {role_title}]\n{prompt_en}"

    variant["prompt_en"] = prompt_en
    variant["prompt_kn"] = prompt_kn
    variant["variant_seed"] = variant_seed
    return variant


def build_assessment_schedule(
    skill_states: dict[str, dict[str, Any]],
    by_skill: dict[str, list[dict[str, Any]]],
    *,
    time_budget_minutes: int = 25,
    prereq_rank: dict[str, int] | None = None,
) -> dict[str, Any]:
    """
    Greedy heuristic scheduler packing priority & prerequisite-ordered assessment challenges
    into the learner's requested time budget in O(n log n) time.
    """
    p_rank = prereq_rank or {}
    candidates: list[tuple[int, int, int, str, dict[str, Any]]] = []
    for sid, st in skill_states.items():
        items = by_skill.get(sid) or []
        if not items:
            continue
        first_item = select_by_binary_search(items, float(st.get("target_difficulty", 0.0)), set())
        if not first_item:
            continue
        candidates.append((
            0 if st.get("is_resume_claimed") else 1,
            0 if st.get("is_required") else 1,
            p_rank.get(sid, 999),
            sid,
            first_item,
        ))
    candidates.sort(key=lambda x: (x[0], x[1], x[2], x[3]))

    budget = max(5, int(time_budget_minutes))
    used = 0
    scheduled: list[dict[str, Any]] = []
    for _, _, rank, sid, item in candidates:
        est = max(1, int(item.get("estimated_minutes", 4)))
        if used + est <= budget or not scheduled:
            used += est
            scheduled.append({
                "challenge_id": item["id"],
                "skill_id": sid,
                "estimated_minutes": est,
                "prerequisite_order_rank": rank,
                "difficulty_tier": item.get("difficulty_tier", "intermediate"),
            })
    return {
        "algorithm": "greedy_priority_prerequisite_schedule",
        "time_budget_minutes": budget,
        "scheduled_minutes": used,
        "items": scheduled,
    }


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
    prereq_rank: dict[str, int] | None = None,
    variant_seed: str | None = None,
    preferred_challenge_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Initialize adaptive session state with prerequisite-aware priority ordering & optional variant_seed."""
    skill_set: set[str] = set(required_skill_ids) | set(resume_claimed_ids)
    if target_skill_id:
        skill_set.add(target_skill_id)
    if not skill_set:
        skill_set = {"S01", "S05", "S07"}

    p_rank = prereq_rank or {}
    skill_states: dict[str, dict[str, Any]] = {}
    for sid in sorted(skill_set):
        prior = existing_evidence.get(sid)
        prior_level = int(prior["estimated_level"]) if prior else 0
        start_diff = -0.8 if prior_level <= 1 else (0.2 if prior_level == 2 else 1.2)
        skill_states[sid] = {
            "skill_id": sid,
            "is_required": sid in required_skill_ids,
            "is_resume_claimed": sid in resume_claimed_ids,
            "prereq_rank": p_rank.get(sid, 999),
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
        "variant_seed": variant_seed,
        "variants": {},
        "preferred_challenge_ids": list(preferred_challenge_ids or []),
    }


def select_next_challenge(
    state: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    by_skill: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, Any] | None, str]:
    """
    Use a min-heap priority queue (session evidence count, prereq_rank, required, resume claimed)
    then binary search to pick the closest difficulty challenge.
    """
    attempted: set[str] = set(state.get("attempted_ids", []))
    skill_states: dict[str, dict[str, Any]] = state["skill_states"]

    # Check TF-IDF / role-simulation prioritized queue first when explicitly requested
    for pref_id in state.get("preferred_challenge_ids") or []:
        if pref_id not in attempted and pref_id in by_id and validate_challenge_definition(by_id[pref_id]):
            sid = by_id[pref_id]["skill_id"]
            reason = f"tfidf_role_match_{sid}"
            state["selection_log"].append({"challenge_id": pref_id, "skill_id": sid, "reason": reason})
            return by_id[pref_id], reason

    # Check if any skill has a pending diagnostic follow-up
    for sid in sorted(skill_states):
        f_id = skill_states[sid].get("pending_follow_up_id")
        if f_id and f_id not in attempted and f_id in by_id:
            skill_states[sid]["pending_follow_up_id"] = None
            reason = f"diagnostic_follow_up_for_{sid}"
            state["selection_log"].append({"challenge_id": f_id, "skill_id": sid, "reason": reason})
            return by_id[f_id], reason

    # Priority queue: fewer session evidence first, then required skills, then resume claims, then prereq_rank
    heap: list[tuple[int, int, int, int, str]] = []
    for sid, st in skill_states.items():
        if sid not in by_skill:
            continue
        heapq.heappush(
            heap,
            (
                int(st["session_evidence_count"]),
                0 if st["is_required"] else 1,
                0 if st["is_resume_claimed"] else 1,
                int(st.get("prereq_rank", 999)),
                sid,
            ),
        )

    while heap:
        _, _, _, _, sid = heapq.heappop(heap)
        st = skill_states[sid]
        picked = select_by_binary_search(by_skill[sid], float(st["target_difficulty"]), attempted)
        if picked is not None and validate_challenge_definition(picked):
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
        if picked is not None and validate_challenge_definition(picked):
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
            "prereq_rank": 999,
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


def update_rasch_irt(
    theta: float,
    difficulty_b: float,
    *,
    observed_score: float,
    cumulative_info: float = 0.25,
) -> dict[str, Any]:
    """
    Optional Rasch 1PL Item Response Theory (IRT) ability update using Fisher information.

    P(correct | theta, b) = 1 / (1 + exp(-(theta - b)))
    Information I(theta) = P * (1 - P)
    """
    import math

    observed = max(0.0, min(1.0, float(observed_score)))
    p = 1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, theta - difficulty_b))))
    info = max(0.05, p * (1.0 - p))
    new_info = max(0.1, float(cumulative_info) + info)
    new_theta = max(-3.0, min(3.0, theta + (observed - p) / new_info))
    se_theta = round(1.0 / math.sqrt(new_info), 4)
    return {
        "theta": round(new_theta, 4),
        "se_theta": se_theta,
        "cumulative_info": round(new_info, 4),
        "expected_p": round(p, 4),
        "confidence_stopping_met": se_theta <= 0.45,
    }


def should_stop_adaptive_irt(
    se_theta: float,
    items_answered: int,
    *,
    min_items: int = 3,
    se_threshold: float = 0.45,
) -> bool:
    """Confidence-based adaptive stopping: stop once standard error drops below threshold after min_items."""
    return items_answered >= min_items and float(se_theta) <= float(se_threshold)
