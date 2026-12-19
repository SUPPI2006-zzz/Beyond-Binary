"""Distinct-organization Skill Demand Intelligence analytics."""
from __future__ import annotations

from typing import Any


def compute_skill_demand_analytics(
    *,
    skills_by_id: dict[str, dict[str, Any]],
    active_postings: list[dict[str, Any]],
    posting_reqs_by_id: dict[str, list[dict[str, Any]]],
    consenting_confirmed_levels: dict[str, dict[str, int]],
    consenting_active_creds: dict[str, dict[str, list[dict[str, Any]]]],
    role_filter: str | None = None,
) -> dict[str, Any]:
    """
    Calculate demonstration-platform skill demand:
      Primary metric: Skill Demand Count = Distinct organizations with active postings requiring that skill.
      Normalized: Demand Score = (Organizations requiring skill / Organizations with active postings) * 100.
    """
    scoped_postings = [
        p for p in active_postings
        if p.get("status") == "active" and (role_filter is None or p.get("role_id") == role_filter)
    ]
    active_orgs = {p.get("org_id") or p["recruiter_id"] for p in scoped_postings}
    total_active_orgs = len(active_orgs)

    orgs_requiring: dict[str, set[str]] = {sid: set() for sid in skills_by_id}
    postings_requiring: dict[str, int] = {sid: 0 for sid in skills_by_id}
    postings_preferring: dict[str, int] = {sid: 0 for sid in skills_by_id}
    level_dist: dict[str, dict[str, int]] = {sid: {"1": 0, "2": 0, "3": 0, "4": 0} for sid in skills_by_id}
    roles_by_skill: dict[str, set[str]] = {sid: set() for sid in skills_by_id}

    for p in scoped_postings:
        org_key = p.get("org_id") or p["recruiter_id"]
        for r in posting_reqs_by_id.get(p["id"], []):
            sid = r["skill_id"]
            if sid not in skills_by_id:
                continue
            roles_by_skill[sid].add(p["role_id"])
            if r["requirement_type"] == "required":
                orgs_requiring[sid].add(org_key)
                postings_requiring[sid] += 1
                lvl_key = str(max(1, min(4, int(r["min_level"]))))
                level_dist[sid][lvl_key] += 1
            else:
                postings_preferring[sid] += 1

    demo_supply: dict[str, int] = {sid: 0 for sid in skills_by_id}
    cred_supply: dict[str, int] = {sid: 0 for sid in skills_by_id}
    for lid, levels in consenting_confirmed_levels.items():
        for sid, lvl in levels.items():
            if sid in demo_supply and lvl >= 1:
                demo_supply[sid] += 1
    for lid, creds in consenting_active_creds.items():
        for sid, clist in creds.items():
            if sid in cred_supply and clist:
                cred_supply[sid] += 1

    results: list[dict[str, Any]] = []
    for sid, sk in skills_by_id.items():
        org_count = len(orgs_requiring[sid])
        demand_score = round((org_count / total_active_orgs) * 100.0, 2) if total_active_orgs > 0 else 0.0
        results.append({
            "skill_id": sid,
            "name": sk["name"],
            "category": sk["category"],
            "distinct_organizations_requiring": org_count,
            "demand_score": demand_score,
            "active_postings_requiring": postings_requiring[sid],
            "active_postings_preferring": postings_preferring[sid],
            "required_proficiency_distribution": level_dist[sid],
            "related_job_roles": sorted(roles_by_skill[sid]),
            "consenting_demonstrated_learners": demo_supply[sid],
            "consenting_credentialed_learners": cred_supply[sid],
        })

    results.sort(key=lambda x: (-x["distinct_organizations_requiring"], -x["active_postings_requiring"], x["skill_id"]))
    return {
        "scope": "demonstration_platform_demand",
        "disclaimer": "Calculated from fictional demonstration postings; does not represent real-world labour-market demand.",
        "active_organizations_count": total_active_orgs,
        "active_postings_count": len(scoped_postings),
        "role_filter": role_filter,
        "skills": results,
    }
