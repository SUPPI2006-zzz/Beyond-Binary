"""Prerequisite-aware personalized learning roadmap optimizer using topological sort, priority queue, and greedy weekly bin-packing."""
from __future__ import annotations

import heapq
import math
from typing import Any

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.services.resource_recommender import recommend_resources_for_skill


def generate_personalized_roadmap(
    *,
    gap_report: dict[str, Any],
    graph: SkillKnowledgeGraph,
    skills_by_id: dict[str, dict[str, Any]],
    resource_index: dict[str, list[dict[str, Any]]],
    weekly_hours: int,
    preferred_language: str = "en",
    connectivity: str = "stable",
    device: str = "laptop",
    completed_activity_ids: set[str] | None = None,
) -> dict[str, Any]:
    """
    Generate a prerequisite-safe week-by-week learning roadmap.

    Time complexity: O((V + E) log V + T * W) where V = skills, E = prerequisite edges,
    T = learning tasks, W = total weeks.
    Space complexity: O(V + E + T).
    """
    lang = "kn" if preferred_language == "kn" else "en"
    weekly_budget = max(60, int(weekly_hours) * 60)
    completed_set = completed_activity_ids or set()

    skill_gap_map: dict[str, dict[str, Any]] = {s["skill_id"]: s for s in gap_report["skills"]}
    needed_ids: list[str] = list(gap_report.get("recommended_learning_sequence", []))
    needed_set: set[str] = set(needed_ids)

    if not needed_ids:
        return {
            "total_weeks": 0,
            "total_estimated_minutes": 0,
            "weekly_budget_minutes": weekly_budget,
            "ordered_skills": [],
            "weeks": [],
            "note": (
                "ಎಲ್ಲಾ ಅಗತ್ಯ ಕೌಶಲ್ಯಗಳು ಈಗಾಗಲೇ ಪೂರ್ಣಗೊಂಡಿವೆ."
                if lang == "kn"
                else "All role skill requirements are already satisfied."
            ),
        }

    # Build task metadata per needed skill
    tasks_by_skill: dict[str, dict[str, Any]] = {}
    for sid in needed_ids:
        sk = skills_by_id[sid]
        gap_info = skill_gap_map.get(sid)
        gap_lvl = int(gap_info["skill_gap"]) if gap_info else 1
        req_lvl = int(gap_info["required_level"]) if gap_info else 1
        status = gap_info["status"] if gap_info else "missing_prerequisite"
        importance = float(gap_info["weight"]) if gap_info else 1.0

        rec = recommend_resources_for_skill(
            skill_id=sid,
            skill_name=sk["name"],
            target_level=req_lvl,
            resource_index=resource_index,
            preferred_language=lang,
            connectivity=connectivity,
            device=device,
            limit=2,
        )

        # Resume claims can be verified with a quick 15-min assessment before full study
        if status == "resume_claim_awaiting_assessment":
            est_mins = 30
        elif rec["resources"]:
            est_mins = max(30, min(weekly_budget * 2, sum(r["minutes"] for r in rec["resources"]) + 30))
        else:
            est_mins = max(45, gap_lvl * 60)

        dependents_unlocked = len(graph.transitive_dependents(sid) & needed_set)
        tasks_by_skill[sid] = {
            "skill_id": sid,
            "skill_name": sk["name"],
            "gap": gap_lvl,
            "required_level": req_lvl,
            "status": status,
            "importance": importance,
            "dependents_unlocked": dependents_unlocked,
            "estimated_minutes": est_mins,
            "resource_bundle": rec,
        }

    # Kahn + Priority Queue ordering over needed_set
    in_degree: dict[str, int] = {}
    for sid in needed_set:
        in_degree[sid] = sum(1 for req in graph.direct_prerequisites(sid) if req in needed_set)

    heap: list[tuple[int, float, int, int, str]] = []
    for sid, deg in in_degree.items():
        if deg == 0:
            t = tasks_by_skill[sid]
            heapq.heappush(
                heap,
                (-t["dependents_unlocked"], -t["importance"], -t["gap"], t["estimated_minutes"], sid),
            )

    prioritized_order: list[str] = []
    while heap:
        _, _, _, _, sid = heapq.heappop(heap)
        prioritized_order.append(sid)
        for dep in graph.direct_dependents(sid):
            if dep in in_degree:
                in_degree[dep] -= 1
                if in_degree[dep] == 0:
                    t = tasks_by_skill[dep]
                    heapq.heappush(
                        heap,
                        (-t["dependents_unlocked"], -t["importance"], -t["gap"], t["estimated_minutes"], dep),
                    )

    # Greedy weekly bin-packing respecting prerequisite completion week
    weeks: list[dict[str, Any]] = []
    skill_finish_week: dict[str, int] = {}

    def _ensure_week(week_num: int) -> dict[str, Any]:
        while len(weeks) < week_num:
            w_idx = len(weeks) + 1
            weeks.append({
                "week": w_idx,
                "learning_objectives": [],
                "ordered_skills": [],
                "activities": [],
                "estimated_minutes": 0,
                "reassessment_checkpoints": [],
                "expected_targets": [],
            })
        return weeks[week_num - 1]

    for sid in prioritized_order:
        t = tasks_by_skill[sid]
        prereq_weeks = [skill_finish_week[p] for p in graph.direct_prerequisites(sid) if p in skill_finish_week]
        earliest_week = max(prereq_weeks) if prereq_weeks else 1

        remaining_mins = t["estimated_minutes"]
        cur_week_num = earliest_week
        part_num = 1
        total_parts = max(1, math.ceil(remaining_mins / weekly_budget))

        while remaining_mins > 0:
            w = _ensure_week(cur_week_num)
            free_mins = weekly_budget - w["estimated_minutes"]
            if free_mins < min(15, remaining_mins):
                cur_week_num += 1
                continue

            alloc = min(remaining_mins, free_mins)
            act_id = f"W{cur_week_num}_{sid}_P{part_num}"
            is_checkpoint = t["status"] == "resume_claim_awaiting_assessment"

            if lang == "kn":
                title = (
                    f"{t['skill_name']} ({sid}) - ಪ್ರಾಯೋಗಿಕ ಮೌಲ್ಯಮಾಪನ ಪರಿಶೀಲನೆ"
                    if is_checkpoint
                    else f"{t['skill_name']} ({sid}) ಕಲಿಕೆ (ಭಾಗ {part_num})"
                )
                practical_act = f"{t['skill_name']} ಮೇಲೆ 1 ಪ್ರಾಯೋಗಿಕ ಅಭ್ಯಾಸ ಪೂರ್ಣಗೊಳಿಸಿ."
            else:
                title = (
                    f"Verify {t['skill_name']} ({sid}) via Practical Assessment"
                    if is_checkpoint
                    else (f"Learn & Practice {t['skill_name']} ({sid}) - Part {part_num}/{total_parts}" if total_parts > 1 else f"Learn & Practice {t['skill_name']} ({sid})")
                )
                practical_act = f"Complete a hands-on exercise for {t['skill_name']} and prepare for reassessment."

            rec_bundle = t["resource_bundle"]
            activity = {
                "activity_id": act_id,
                "skill_id": sid,
                "skill_name": t["skill_name"],
                "title": title,
                "estimated_minutes": alloc,
                "is_assessment_checkpoint": is_checkpoint,
                "resources": rec_bundle["resources"],
                "resource_gap": rec_bundle["resource_gap"],
                "fallback_activity": rec_bundle["fallback_activity"],
                "language_fallback_note": rec_bundle["language_fallback_note"],
                "practical_activity": practical_act,
                "status": "completed" if act_id in completed_set else "pending",
            }
            w["activities"].append(activity)
            w["estimated_minutes"] += alloc
            if sid not in w["ordered_skills"]:
                w["ordered_skills"].append(sid)
                obj = (
                    f"{t['skill_name']} ({sid}) ಕೌಶಲ್ಯವನ್ನು ಹಂತ {t['required_level']} ಕ್ಕೆ ತಯಾರಿಸಿ."
                    if lang == "kn"
                    else f"Build {t['skill_name']} ({sid}) toward required Level {t['required_level']}."
                )
                w["learning_objectives"].append(obj)
                w["expected_targets"].append({"skill_id": sid, "target_level": t["required_level"]})

            remaining_mins -= alloc
            if remaining_mins == 0:
                skill_finish_week[sid] = cur_week_num
                w["reassessment_checkpoints"].append({
                    "skill_id": sid,
                    "action": "attempt_practical_assessment",
                    "note": f"Reassess {t['skill_name']} ({sid}) to confirm proficiency.",
                })
            else:
                part_num += 1
                cur_week_num += 1

    total_minutes = sum(w["estimated_minutes"] for w in weeks)
    return {
        "total_weeks": len(weeks),
        "total_estimated_minutes": total_minutes,
        "weekly_budget_minutes": weekly_budget,
        "ordered_skills": prioritized_order,
        "weeks": weeks,
        "algorithm_notes": {
            "ordering": "Kahn topological sort + priority queue (dependents unlocked, importance, gap)",
            "scheduling": "Greedy weekly bin-packing with task splitting; not claimed as global optimum",
            "complexity": "O((V + E) log V + T * W) time, O(V + E + T) space",
        },
    }
