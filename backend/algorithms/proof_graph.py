"""Beyond Binary Proof Graph: integrates Skill Knowledge Graph with Claims, Evidence Receipts, Credentials, and Roles."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.algorithms.proof_freshness import prioritize_freshness_queue
from backend.models import schema as db


def build_proof_graph(
    conn: Connection,
    *,
    learner_id: str,
    target_role_id: str | None = None,
) -> dict[str, Any]:
    """
    Construct the unified Beyond Binary Proof Graph for a learner.
    Combines:
      - SkillKnowledgeGraph DAG (DFS cycle check + Kahn's topological sort)
      - Claims (resume claims + GitHub/portfolio/certificate artifacts)
      - Evidence (learner_skill_profiles + Evidence Receipts + project defences)
      - Credentials (Ed25519 signed credentials)
      - Role Requirements & DFS blocker explanations
    """
    skills_list = [
        dict(r)
        for r in conn.execute(
            select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases).order_by(db.skills.c.id)
        ).mappings()
    ]
    skills_by_id = {s["id"]: s for s in skills_list}
    edges_raw = [
        (r["skill_id"], r["requires"])
        for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()
    ]
    kg = SkillKnowledgeGraph(skills_by_id, edges_raw)

    learner_row = conn.execute(
        select(db.learners.c.id, db.learners.c.target_role).where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    effective_role_id = target_role_id or (learner_row["target_role"] if learner_row else None)

    role_reqs: list[dict[str, Any]] = []
    role_meta = None
    if effective_role_id:
        role_meta = conn.execute(
            select(db.roles.c.id, db.roles.c.title).where(db.roles.c.id == effective_role_id)
        ).mappings().one_or_none()
        role_reqs = [
            dict(r)
            for r in conn.execute(
                select(db.requirements.c.skill_id, db.requirements.c.min_level)
                .where(db.requirements.c.role_id == effective_role_id)
                .order_by(db.requirements.c.skill_id)
            ).mappings()
        ]
    req_skill_ids = {r["skill_id"] for r in role_reqs}
    req_min_levels = {r["skill_id"]: int(r["min_level"]) for r in role_reqs}

    # Claims from latest resume + organizer claimed_skills
    claimed_skills = set(conn.scalars(select(db.claims.c.skill_id).where(db.claims.c.learner_id == learner_id)))
    latest_resume = conn.execute(
        select(db.resumes.c.id).where(db.resumes.c.learner_id == learner_id).order_by(db.resumes.c.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    if latest_resume:
        claimed_skills |= set(conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == latest_resume)))

    # Corroborating verification artifacts (GitHub / Portfolio / Certificates)
    artifacts = [
        dict(r)
        for r in conn.execute(
            select(db.verification_artifacts).where(db.verification_artifacts.c.learner_id == learner_id)
        ).mappings()
    ]
    corroborated_by_skill: dict[str, list[dict[str, Any]]] = {}
    for art in artifacts:
        if art["verification_status"] in {"verified", "partial"}:
            for sid in art.get("claimed_skills") or []:
                corroborated_by_skill.setdefault(sid, []).append({
                    "artifact_id": art["id"],
                    "artifact_type": art["artifact_type"],
                    "status": art["verification_status"],
                    "score": art["corroboration_score"],
                })

    # Demonstrated skill profiles
    skill_evidence = {
        r["skill_id"]: dict(r)
        for r in conn.execute(
            select(db.learner_skill_profiles_view if False else db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)
        ).mappings()
    }

    # Evidence Receipts
    receipts = [
        dict(r)
        for r in conn.execute(
            select(db.evidence_receipts).where(db.evidence_receipts.c.learner_id == learner_id).order_by(db.evidence_receipts.c.created_at.desc())
        ).mappings()
    ]
    receipts_by_skill: dict[str, list[dict[str, Any]]] = {}
    for rc in receipts:
        if rc.get("skill_id"):
            receipts_by_skill.setdefault(rc["skill_id"], []).append({
                "receipt_id": rc["id"],
                "source_type": rc["source_type"],
                "proficiency_level": rc["proficiency_level"],
                "confidence": rc["confidence"],
            })

    # Active Credentials
    creds = [
        dict(r)
        for r in conn.execute(
            select(db.credentials, db.verification.c.revoked)
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.learner_id == learner_id)
        ).mappings()
    ]
    creds_by_skill: dict[str, list[dict[str, Any]]] = {}
    for c in creds:
        creds_by_skill.setdefault(c["skill_id"], []).append({
            "credential_id": c["id"],
            "proficiency_level": c["proficiency_level"],
            "revoked": bool(c["revoked"]),
            "expires_at": c["expires_at"].isoformat() if hasattr(c["expires_at"], "isoformat") else c["expires_at"],
        })

    # Freshness evaluation via Min-Heap
    freshness = prioritize_freshness_queue(
        skill_evidence,
        required_skill_ids=req_skill_ids,
        credentials_by_skill=creds_by_skill,
        skills_by_id=skills_by_id,
    )

    # Topological order of relevant subgraph (target role skills + claimed + evidenced skills)
    focus_skills = req_skill_ids | claimed_skills | set(skill_evidence.keys())
    if not focus_skills:
        focus_skills = {"S01", "S02", "S05"}
    topo_order = kg.topological_sort(focus_skills)

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []

    for sid in topo_order:
        sk = skills_by_id[sid]
        ev = skill_evidence.get(sid)
        level = int(ev["estimated_level"]) if ev else 0
        is_claimed = sid in claimed_skills
        corrobs = corroborated_by_skill.get(sid, [])
        sk_receipts = receipts_by_skill.get(sid, [])
        sk_creds = [c for c in creds_by_skill.get(sid, []) if not c["revoked"]]
        fresh_info = freshness["by_skill"].get(sid)

        if sk_creds:
            proof_state = "credentialed"
        elif ev and level >= 1:
            proof_state = "evidenced"
        elif corrobs:
            proof_state = "corroborated_claim"
        elif is_claimed:
            proof_state = "unverified_claim"
        elif sid in req_skill_ids:
            proof_state = "missing_required"
        else:
            proof_state = "prerequisite"

        # DFS transitive prerequisites check
        prereq_ids = kg.direct_prerequisites(sid)
        missing_prereqs = [p for p in prereq_ids if int(skill_evidence.get(p, {}).get("estimated_level", 0)) < 1]

        req_lvl = req_min_levels.get(sid)
        if req_lvl is not None and level < req_lvl:
            reasons = []
            if missing_prereqs:
                reasons.append(f"Blocked by unverified prerequisites: {', '.join(missing_prereqs)}")
            if is_claimed and level == 0:
                reasons.append("Claimed on resume/profile but lacks practical assessment evidence.")
            if level > 0 and level < req_lvl:
                reasons.append(f"Current level {level} is below role requirement {req_lvl}.")
            if fresh_info and fresh_info["needs_reassessment"]:
                reasons.append(f"Evidence freshness is {fresh_info['status']} ({fresh_info['freshness_score']}).")
            if not reasons:
                reasons.append("No assessment evidence recorded yet.")
            blockers.append({
                "skill_id": sid,
                "skill_name": sk["name"],
                "current_level": level,
                "required_level": req_lvl,
                "missing_prerequisites": missing_prereqs,
                "reasons": reasons,
            })

        nodes.append({
            "id": f"SKILL:{sid}",
            "node_type": "skill",
            "skill_id": sid,
            "label": sk["name"],
            "category": sk["category"],
            "proof_state": proof_state,
            "confirmed_level": level,
            "required_level": req_lvl,
            "is_claimed": is_claimed,
            "corroboration_count": len(corrobs),
            "receipt_count": len(sk_receipts),
            "active_credential_count": len(sk_creds),
            "freshness": fresh_info,
            "missing_prerequisites": missing_prereqs,
        })

        for p in prereq_ids:
            if p in topo_order:
                edges.append({
                    "source": f"SKILL:{p}",
                    "target": f"SKILL:{sid}",
                    "edge_type": "prerequisite",
                })

        for art in corrobs:
            art_node_id = f"ART:{art['artifact_id']}"
            if not any(n["id"] == art_node_id for n in nodes):
                nodes.append({
                    "id": art_node_id,
                    "node_type": "artifact",
                    "label": f"{art['artifact_type'].title()} ({art['status']})",
                    "status": art["status"],
                })
            edges.append({"source": art_node_id, "target": f"SKILL:{sid}", "edge_type": "corroborates"})

        for rc in sk_receipts[:2]:
            rc_node_id = f"RCP:{rc['receipt_id']}"
            if not any(n["id"] == rc_node_id for n in nodes):
                nodes.append({
                    "id": rc_node_id,
                    "node_type": "receipt",
                    "label": f"Receipt {rc['receipt_id']} (L{rc['proficiency_level']})",
                    "source_type": rc["source_type"],
                    "confidence": rc["confidence"],
                })
            edges.append({"source": rc_node_id, "target": f"SKILL:{sid}", "edge_type": "proves"})

        for cr in sk_creds[:1]:
            cr_node_id = f"CRED:{cr['credential_id']}"
            if not any(n["id"] == cr_node_id for n in nodes):
                nodes.append({
                    "id": cr_node_id,
                    "node_type": "credential",
                    "label": f"Signed {cr['credential_id']}",
                    "proficiency_level": cr["proficiency_level"],
                })
            edges.append({"source": f"SKILL:{sid}", "target": cr_node_id, "edge_type": "issues"})

    if role_meta:
        role_node_id = f"ROLE:{role_meta['id']}"
        nodes.append({
            "id": role_node_id,
            "node_type": "role",
            "label": role_meta["title"],
            "role_id": role_meta["id"],
        })
        for r in role_reqs:
            edges.append({
                "source": f"SKILL:{r['skill_id']}",
                "target": role_node_id,
                "edge_type": "required_for",
                "min_level": r["min_level"],
            })

    verified_count = sum(1 for sid in focus_skills if int(skill_evidence.get(sid, {}).get("estimated_level", 0)) >= 1)
    unverified_claims = sorted(sid for sid in claimed_skills if int(skill_evidence.get(sid, {}).get("estimated_level", 0)) == 0)

    return {
        "learner_id": learner_id,
        "target_role": dict(role_meta) if role_meta else None,
        "topological_unlock_order": topo_order,
        "nodes": nodes,
        "edges": edges,
        "blockers": blockers,
        "summary": {
            "total_focus_skills": len(topo_order),
            "verified_skills_count": verified_count,
            "unverified_claims_count": len(unverified_claims),
            "unverified_claim_ids": unverified_claims,
            "receipts_count": len(receipts),
            "active_credentials_count": sum(1 for c in creds if not c["revoked"]),
            "overall_freshness": freshness["overall_freshness"],
            "stale_skills_count": freshness["stale_or_expired_count"],
        },
        "freshness_queue": freshness["priority_queue"],
    }
