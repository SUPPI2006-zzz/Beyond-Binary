"""Evidence-based job matching engine (60/15/15/10 configurable weights)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

COMPATIBILITY_METRIC_NAME = "Beyond Binary Job Compatibility Estimate"
COMPATIBILITY_DISCLAIMER = (
    "This compatibility score reflects demonstrated skills, active credentials, and practical assessment evidence only. "
    "It is not a hiring probability and does not automate hiring or rejection. Human recruiters retain all decisions."
)


@dataclass(frozen=True)
class JobMatchWeights:
    required_skill_coverage: float = 60.0
    preferred_skills: float = 15.0
    active_credentials: float = 15.0
    practical_evidence: float = 10.0

    def total(self) -> float:
        return self.required_skill_coverage + self.preferred_skills + self.active_credentials + self.practical_evidence


def _round2(val: float) -> float:
    return round(float(val), 2)


def compute_job_compatibility(
    *,
    job: dict[str, Any],
    requirements: list[dict[str, Any]],
    confirmed_levels: dict[str, int],
    confirmed_evidence_counts: dict[str, int],
    provisional_skills: set[str],
    resume_claimed_skills: set[str],
    active_credentials_by_skill: dict[str, list[dict[str, Any]]],
    skills_by_id: dict[str, dict[str, Any]],
    weights: JobMatchWeights | None = None,
) -> dict[str, Any]:
    """Compute explainable job compatibility strictly from confirmed abilities and active credentials."""
    w = weights or JobMatchWeights()
    req_list = [r for r in requirements if r["requirement_type"] == "required" and int(r["min_level"]) > 0]
    pref_list = [r for r in requirements if r["requirement_type"] == "preferred" and int(r["min_level"]) > 0]

    # 1. Confirmed required skill coverage (0..60)
    req_cov_sum = 0.0
    matched_skills: list[dict[str, Any]] = []
    missing_skills: list[dict[str, Any]] = []
    insufficiently_assessed: list[dict[str, Any]] = []
    evidenced_req_count = 0

    for r in sorted(req_list, key=lambda x: x["skill_id"]):
        sid = r["skill_id"]
        min_lvl = int(r["min_level"])
        cur_lvl = int(confirmed_levels.get(sid, 0))
        ev_cnt = int(confirmed_evidence_counts.get(sid, 0))
        sname = skills_by_id.get(sid, {}).get("name", sid)
        cov = min(cur_lvl / min_lvl, 1.0)
        req_cov_sum += cov

        if ev_cnt > 0:
            evidenced_req_count += 1

        if cur_lvl >= min_lvl:
            matched_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": cur_lvl, "status": "satisfied"})
        elif cur_lvl > 0:
            matched_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": cur_lvl, "status": "partial"})
            missing_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": cur_lvl, "gap": min_lvl - cur_lvl})
        elif sid in provisional_skills:
            insufficiently_assessed.append({"skill_id": sid, "name": sname, "status": "provisional_fallback_only"})
            missing_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": 0, "gap": min_lvl})
        elif sid in resume_claimed_skills:
            insufficiently_assessed.append({"skill_id": sid, "name": sname, "status": "resume_claim_unverified"})
            missing_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": 0, "gap": min_lvl})
        else:
            insufficiently_assessed.append({"skill_id": sid, "name": sname, "status": "untested"})
            missing_skills.append({"skill_id": sid, "name": sname, "required_level": min_lvl, "confirmed_level": 0, "gap": min_lvl})

    req_score = _round2((req_cov_sum / len(req_list)) * w.required_skill_coverage) if req_list else w.required_skill_coverage

    # 2. Relevant preferred skills (0..15)
    pref_cov_sum = 0.0
    for r in pref_list:
        sid = r["skill_id"]
        min_lvl = int(r["min_level"])
        cur_lvl = int(confirmed_levels.get(sid, 0))
        pref_cov_sum += min(cur_lvl / min_lvl, 1.0)
    pref_score = _round2((pref_cov_sum / len(pref_list)) * w.preferred_skills) if pref_list else 0.0

    # 3. Relevant active credentials (0..15) — excludes revoked/expired!
    relevant_sids = {r["skill_id"] for r in req_list} | {r["skill_id"] for r in pref_list}
    matched_creds: list[dict[str, Any]] = []
    cred_skill_hits = 0
    for sid in sorted(relevant_sids):
        creds = active_credentials_by_skill.get(sid, [])
        if creds:
            cred_skill_hits += 1
            matched_creds.extend(creds)
    denom_cred = max(1, len(req_list))
    cred_score = _round2(min(1.0, cred_skill_hits / denom_cred) * w.active_credentials)

    # 4. Relevant practical assessment evidence (0..10)
    prac_score = _round2((evidenced_req_count / len(req_list)) * w.practical_evidence) if req_list else 0.0

    total = _round2(min(100.0, req_score + pref_score + cred_score + prac_score))
    recommendations = [
        f"Complete a confirmed assessment for {m['name']} ({m['skill_id']}) toward Level {m['required_level']}."
        for m in missing_skills[:4]
    ]

    return {
        "metric_name": COMPATIBILITY_METRIC_NAME,
        "disclaimer": COMPATIBILITY_DISCLAIMER,
        "job_id": job["id"],
        "overall_compatibility": total,
        "components": [
            {
                "component": "required_skill_coverage",
                "score": req_score,
                "max_score": w.required_skill_coverage,
                "formula": f"avg(min(confirmed/required, 1)) * {w.required_skill_coverage}",
            },
            {
                "component": "preferred_skills",
                "score": pref_score,
                "max_score": w.preferred_skills,
                "formula": f"avg(min(confirmed/preferred, 1)) * {w.preferred_skills}",
            },
            {
                "component": "active_credentials",
                "score": cred_score,
                "max_score": w.active_credentials,
                "formula": f"min(1, {cred_skill_hits}/{denom_cred}) * {w.active_credentials}",
            },
            {
                "component": "practical_evidence",
                "score": prac_score,
                "max_score": w.practical_evidence,
                "formula": f"({evidenced_req_count}/{max(1, len(req_list))}) * {w.practical_evidence}",
            },
        ],
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "insufficiently_assessed_skills": insufficiently_assessed,
        "relevant_active_credentials": matched_creds,
        "practical_evidence_summary": {
            "required_skills_with_confirmed_evidence": evidenced_req_count,
            "total_required_skills": len(req_list),
        },
        "improvement_recommendations": recommendations,
    }
