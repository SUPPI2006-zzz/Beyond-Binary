"""Career Readiness Simulator: What-If forecasting over SkillKnowledgeGraph + Greedy Weekly Scheduler."""
from __future__ import annotations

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
) -> dict[str, Any]:
    """
    Non-mutating What-If simulation:
    - Computes baseline readiness across all roles using confirmed evidence only.
    - Applies hypothetical verified levels (never saved to DB).
    - Re-evaluates all roles, newly unlocked roles, and estimated weeks via topological sort + greedy scheduling.
    """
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
                    "explanation": "Simulated target verification",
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
        role_comparisons.append({
            "role_id": rid,
            "role_title": role["title"],
            "baseline_readiness_pct": base_pct,
            "simulated_readiness_pct": sim_pct,
            "delta_pct": round(sim_pct - base_pct, 1),
            "newly_unlocked_ready": base_pct < 75.0 <= sim_pct,
            "remaining_gap_skills": [s["skill_id"] for s in sim_gap["skills"] if s["skill_gap"] > 0],
        })

    role_comparisons.sort(key=lambda x: (-x["simulated_readiness_pct"], -x["delta_pct"], x["role_id"]))

    # Optional Greedy Weekly Schedule projection to reach target role from baseline
    focus_role = next((r for r in roles if r["id"] == (target_role_id or "J01")), roles[0] if roles else None)
    projected_weeks = 0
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
            weekly_hours=max(2, min(40, int(weekly_hours))),
            preferred_language="en",
        )
        projected_weeks = len(rmap.get("weeks", []))

    return {
        "learner_id": learner_id,
        "simulation_only": True,
        "applied_hypothetical_levels": hypothetical_skill_levels,
        "weekly_hours": weekly_hours,
        "estimated_weeks_to_target_role": projected_weeks,
        "role_comparisons": role_comparisons,
        "newly_unlocked_roles": [r["role_title"] for r in role_comparisons if r["newly_unlocked_ready"]],
    }
