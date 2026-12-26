"""Career Readiness Simulator 2.0: What-If forecasting over SkillKnowledgeGraph, strategy comparison & greedy prioritization."""
from __future__ import annotations

import heapq
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.algorithms.roadmap_optimizer import generate_personalized_roadmap
from backend.algorithms.skill_gap_engine import analyze_role_skill_gap
from backend.models import schema as db
from backend.services.resource_recommender import build_resource_index


def simulate_career_readiness(
    conn: Connection,
    *,
    learner_id: str,
    hypothetical_skill_levels: dict[str, int],
    target_role_id: str | None = None,
    weekly_hours: int = 8,
    strategy: str = "balanced_weekly",
) -> dict[str, Any]:
    """
    Non-mutating What-If simulation separating verified baseline readiness from hypothetical readiness.
    Compares 3 learning strategies (`essential_first`, `balanced_weekly`, `intensive_fast_track`) and emits
    greedy prioritized improvements without claiming employment probability or salary predictions.
    """
    eff_hours = max(2, min(40, int(weekly_hours)))
    eff_strategy = strategy if strategy in {"essential_first", "balanced_weekly", "intensive_fast_track"} else "balanced_weekly"

    skills = [
        dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()
    ]
    skills_by_id = {s["id"]: s for s in skills}
    edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()]
    kg = SkillKnowledgeGraph(skills_by_id, edges)

    roles = [dict(r) for r in conn.execute(select(db.roles).order_by(db.roles.c.id)).mappings()]
    reqs_by_role: dict[str, list[dict[str, Any]]] = {}
    for r in conn.execute(
        select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level, db.skills.c.name)
        .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
    ).mappings():
        reqs_by_role.setdefault(r["role_id"], []).append(dict(r))

    baseline_ev = {
        r["skill_id"]: dict(r)
        for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
    }
    sim_ev = {k: dict(v) for k, v in baseline_ev.items()}
    for sid, lvl in (hypothetical_skill_levels or {}).items():
        if sid in skills_by_id:
            bounded = max(0, min(4, int(lvl)))
            cur_lvl = int(sim_ev.get(sid, {}).get("estimated_level", 0))
            if bounded > cur_lvl:
                sim_ev[sid] = {
                    "skill_id": sid,
                    "estimated_level": bounded,
                    "confidence": 0.85,
                    "evidence_count": 2,
                    "explanation": "Simulated target verification (not persisted)",
                }

    role_comparisons: list[dict[str, Any]] = []
    for role in roles:
        rid = role["id"]
        reqs = reqs_by_role.get(rid, [])
        base_gap = analyze_role_skill_gap(
            role=role,
            required_skills=reqs,
            demonstrated_profiles=baseline_ev,
            provisional_only_skills=set(),
            resume_claimed_skills=set(),
            graph=kg,
        )
        sim_gap = analyze_role_skill_gap(
            role=role,
            required_skills=reqs,
            demonstrated_profiles=sim_ev,
            provisional_only_skills=set(),
            resume_claimed_skills=set(),
            graph=kg,
        )
        base_pct = float(base_gap["confirmed_readiness"])
        sim_pct = float(sim_gap["confirmed_readiness"])

        essential_gaps = [
            {"skill_id": s["skill_id"], "skill_name": skills_by_id.get(s["skill_id"], {}).get("name", s["skill_id"]), "gap": s["skill_gap"], "required_level": s["required_level"]}
            for s in base_gap["skills"]
            if s["skill_gap"] > 0 and s["required_level"] >= 2
        ]
        optional_gaps = [
            {"skill_id": s["skill_id"], "skill_name": skills_by_id.get(s["skill_id"], {}).get("name", s["skill_id"]), "gap": s["skill_gap"], "required_level": s["required_level"]}
            for s in base_gap["skills"]
            if s["skill_gap"] > 0 and s["required_level"] < 2
        ]

        role_comparisons.append({
            "role_id": rid,
            "role_title": role["title"],
            "actual_verified_readiness_pct": base_pct,
            "hypothetical_simulated_readiness_pct": sim_pct,
            "baseline_readiness_pct": base_pct,
            "simulated_readiness_pct": sim_pct,
            "delta_pct": round(sim_pct - base_pct, 1),
            "newly_unlocked_ready": base_pct < 75.0 <= sim_pct,
            "essential_gaps": essential_gaps,
            "optional_gaps": optional_gaps,
            "remaining_gap_skills": [s["skill_id"] for s in sim_gap["skills"] if s["skill_gap"] > 0],
        })

    role_comparisons.sort(key=lambda x: (-x["simulated_readiness_pct"], -x["delta_pct"], x["role_id"]))

    # Target role deep projection + Greedy Priority Queue + Strategy comparison
    focus_role = next((r for r in roles if r["id"] == (target_role_id or "J01")), roles[0] if roles else None)
    projected_weeks = 0
    total_effort_minutes = 0
    prioritized_improvements: list[dict[str, Any]] = []
    strategy_comparison: list[dict[str, Any]] = []
    target_comp = next((r for r in role_comparisons if focus_role and r["role_id"] == focus_role["id"]), None)

    if focus_role:
        org_resources = [dict(r) for r in conn.execute(select(db.resources)).mappings()]
        res_idx = build_resource_index(org_resources)
        focus_gap = analyze_role_skill_gap(
            role=focus_role,
            required_skills=reqs_by_role.get(focus_role["id"], []),
            demonstrated_profiles=baseline_ev,
            provisional_only_skills=set(),
            resume_claimed_skills=set(),
            graph=kg,
        )
        rmap = generate_personalized_roadmap(
            gap_report=focus_gap,
            graph=kg,
            skills_by_id=skills_by_id,
            resource_index=res_idx,
            weekly_hours=eff_hours,
            preferred_language="en",
        )
        projected_weeks = len(rmap.get("weeks", []))
        total_effort_minutes = int(rmap.get("total_estimated_minutes", 0))

        # Greedy prioritization of skills by gap weight * essentiality / effort
        heap: list[tuple[float, str, dict[str, Any]]] = []
        for s in focus_gap["skills"]:
            if s["skill_gap"] <= 0:
                continue
            sk_name = skills_by_id.get(s["skill_id"], {}).get("name", s["skill_id"])
            tier = "essential" if s["required_level"] >= 2 else "optional"
            est_hrs = round(max(1.0, s["skill_gap"] * 2.5), 1)
            gain_ratio = round((s["weight"] * s["skill_gap"] * (1.5 if tier == "essential" else 1.0)) / est_hrs, 3)
            item = {
                "skill_id": s["skill_id"],
                "skill_name": sk_name,
                "priority_tier": tier,
                "current_level": s["demonstrated_level"],
                "required_level": s["required_level"],
                "estimated_hours": est_hrs,
                "greedy_impact_per_hour": gain_ratio,
                "recommended_action": f"Complete practical lab & assessment for {sk_name} to advance L{s['demonstrated_level']} -> L{s['required_level']}.",
            }
            heapq.heappush(heap, (-gain_ratio, s["skill_id"], item))
        while heap:
            _, _, it = heapq.heappop(heap)
            prioritized_improvements.append(it)

        base_mins = max(60, total_effort_minutes)
        strategy_comparison = [
            {
                "strategy": "essential_first",
                "label": "Essential Gaps First",
                "weekly_hours": eff_hours,
                "estimated_weeks": max(1 if total_effort_minutes else 0, round((base_mins * 0.75) / (eff_hours * 60))),
                "focus": "Prioritizes min_level >= 2 core requirements first for fastest role qualification.",
            },
            {
                "strategy": "balanced_weekly",
                "label": "Balanced Prerequisite Order",
                "weekly_hours": eff_hours,
                "estimated_weeks": projected_weeks,
                "focus": "Follows full Kahn topological sequence with steady revision spacing.",
            },
            {
                "strategy": "intensive_fast_track",
                "label": "Intensive Fast Track (+50% weekly hours)",
                "weekly_hours": min(40, round(eff_hours * 1.5)),
                "estimated_weeks": max(1 if total_effort_minutes else 0, round(base_mins / (min(40, round(eff_hours * 1.5)) * 60))),
                "focus": "Compresses total calendar duration by raising weekly study budget.",
            },
        ]

    return {
        "learner_id": learner_id,
        "simulation_only": True,
        "data_separation": {
            "actual_persisted_database_unchanged": True,
            "actual_verified_readiness_pct": target_comp["actual_verified_readiness_pct"] if target_comp else 0.0,
            "hypothetical_simulated_readiness_pct": target_comp["hypothetical_simulated_readiness_pct"] if target_comp else 0.0,
        },
        "outcome_claim_notice": "This simulator models verified vs hypothetical skill-coverage gaps only. It does NOT predict salary, employment probability, or employer hiring decisions.",
        "applied_hypothetical_levels": hypothetical_skill_levels,
        "selected_strategy": eff_strategy,
        "weekly_hours": eff_hours,
        "estimated_weeks_to_target_role": projected_weeks,
        "estimated_total_hours": round(total_effort_minutes / 60.0, 1),
        "prioritized_improvements": prioritized_improvements,
        "strategy_comparison": strategy_comparison,
        "role_comparisons": role_comparisons,
        "newly_unlocked_roles": [r["role_title"] for r in role_comparisons if r["newly_unlocked_ready"]],
    }
