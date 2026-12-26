"""Beyond Binary Proof Graph 2.0: full Claim -> Project/Assessment/Interview -> Receipt -> Skill -> Credential -> Role DAG + DFS/BFS."""
from __future__ import annotations

from collections import deque
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.knowledge_graph import SkillKnowledgeGraph
from backend.algorithms.proof_freshness import prioritize_freshness_queue
from backend.models import schema as db


def _dfs_provenance_chain(
    skill_id: str,
    *,
    adj_rev: dict[str, list[str]],
    nodes_by_id: dict[str, dict[str, Any]],
    limit: int = 8,
) -> list[str]:
    """Iterative DFS from `SKILL:<skill_id>` backward/forward to trace concrete supporting evidence."""
    root = f"SKILL:{skill_id}"
    visited: set[str] = set()
    stack = [root]
    chain: list[str] = []
    while stack and len(chain) < limit:
        cur = stack.pop()
        if cur in visited:
            continue
        visited.add(cur)
        chain.append(cur)
        for dep in reversed(adj_rev.get(cur, [])):
            if dep not in visited:
                stack.append(dep)
    return chain


def _bfs_neighborhood(
    root_node: str,
    *,
    undirected_adj: dict[str, list[str]],
    max_hops: int = 2,
) -> list[dict[str, Any]]:
    """BFS up to `max_hops` hops around any selected Proof Graph node."""
    if root_node not in undirected_adj:
        return []
    seen = {root_node}
    q: deque[tuple[str, int]] = deque([(root_node, 0)])
    out: list[dict[str, Any]] = []
    while q:
        cur, dist = q.popleft()
        out.append({"node_id": cur, "hops": dist})
        if dist < max_hops:
            for nxt in undirected_adj.get(cur, []):
                if nxt not in seen:
                    seen.add(nxt)
                    q.append((nxt, dist + 1))
    return out


def build_proof_graph(
    conn: Connection,
    *,
    learner_id: str,
    target_role_id: str | None = None,
) -> dict[str, Any]:
    """
    Construct the unified Beyond Binary Proof Graph 2.0 for a learner.
    Connects Learner -> Resume Claims, Verification Artifacts (GitHub/Portfolio/Certs),
    Practical Assessments, AI Interviews, SHA-256 Evidence Receipts, Skill Prerequisites (DAG),
    Ed25519 Credentials, and Target Role Requirements.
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

    # Claims (organizer claims + latest resume skills)
    claimed_skills = set(conn.scalars(select(db.claims.c.skill_id).where(db.claims.c.learner_id == learner_id)))
    latest_resume = conn.execute(
        select(db.resumes.c.id).where(db.resumes.c.learner_id == learner_id).order_by(db.resumes.c.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    resume_claimed: set[str] = set()
    if latest_resume:
        resume_claimed = set(conn.scalars(select(db.resume_skills.c.skill_id).where(db.resume_skills.c.resume_id == latest_resume)))
        claimed_skills |= resume_claimed

    # Verification Artifacts (GitHub, Portfolio, Certificates — track rejected/expired conflicts too)
    artifacts = [
        dict(r)
        for r in conn.execute(
            select(db.verification_artifacts).where(db.verification_artifacts.c.learner_id == learner_id)
        ).mappings()
    ]
    corroborated_by_skill: dict[str, list[dict[str, Any]]] = {}
    conflicts: list[dict[str, Any]] = []
    for art in artifacts:
        if art["verification_status"] in {"verified", "partial"}:
            for sid in art.get("claimed_skills") or []:
                corroborated_by_skill.setdefault(sid, []).append({
                    "artifact_id": art["id"],
                    "artifact_type": art["artifact_type"],
                    "title": art["title"],
                    "status": art["verification_status"],
                    "score": art["corroboration_score"],
                })
        elif art["verification_status"] in {"expired", "rejected", "contested"}:
            conflicts.append({
                "kind": f"artifact_{art['verification_status']}",
                "artifact_id": art["id"],
                "title": art["title"],
                "skills": art.get("claimed_skills") or [],
                "reason": f"{art['artifact_type'].title()} artifact '{art['title']}' has status '{art['verification_status']}'.",
            })

    # Demonstrated skills & historical progression
    skill_evidence = {
        r["skill_id"]: dict(r)
        for r in conn.execute(
            select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)
        ).mappings()
    }

    # Assessments & Completed Interviews (real stored evidence nodes)
    assessments = [
        dict(r)
        for r in conn.execute(
            select(db.sessions)
            .where(db.sessions.c.learner_id == learner_id)
            .order_by(db.sessions.c.created_at.desc())
            .limit(10)
        ).mappings()
    ]
    interviews = [
        dict(r)
        for r in conn.execute(
            select(db.interview_sessions)
            .where(db.interview_sessions.c.learner_id == learner_id, db.interview_sessions.c.status == "completed")
            .order_by(db.interview_sessions.c.created_at.desc())
            .limit(6)
        ).mappings()
    ]

    # Evidence Receipts
    receipts = [
        dict(r)
        for r in conn.execute(
            select(db.evidence_receipts)
            .where(db.evidence_receipts.c.learner_id == learner_id)
            .order_by(db.evidence_receipts.c.created_at.desc())
        ).mappings()
    ]
    receipts_by_skill: dict[str, list[dict[str, Any]]] = {}
    for rc in receipts:
        if rc.get("skill_id"):
            receipts_by_skill.setdefault(rc["skill_id"], []).append({
                "receipt_id": rc["id"],
                "source_type": rc["source_type"],
                "source_id": rc["source_id"],
                "proficiency_level": rc["proficiency_level"],
                "confidence": rc["confidence"],
                "explanation": rc["explanation"],
            })

    # Credentials + Revocations
    creds = [
        dict(r)
        for r in conn.execute(
            select(db.credentials, db.verification.c.revoked, db.verification.c.revocation_reason)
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
            "revocation_reason": c.get("revocation_reason"),
            "expires_at": c["expires_at"].isoformat() if hasattr(c["expires_at"], "isoformat") else c["expires_at"],
        })

    # Freshness evaluation (6 states + custom category policies)
    freshness = prioritize_freshness_queue(
        skill_evidence,
        required_skill_ids=req_skill_ids,
        credentials_by_skill=creds_by_skill,
        skills_by_id=skills_by_id,
        unverified_claim_ids=claimed_skills,
    )

    focus_skills = req_skill_ids | claimed_skills | set(skill_evidence.keys())
    if not focus_skills:
        focus_skills = {"S01", "S02", "S05"}
    topo_order = kg.topological_sort(focus_skills)

    nodes: list[dict[str, Any]] = [{
        "id": f"LEARNER:{learner_id}",
        "node_type": "learner",
        "label": f"Learner {learner_id}",
        "learner_id": learner_id,
    }]
    edges: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []

    def _add_node(node: dict[str, Any]) -> None:
        if not any(n["id"] == node["id"] for n in nodes):
            nodes.append(node)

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

        # Explainability string for why this skill level was assigned
        level_explanation = (
            ev.get("explanation") if ev and ev.get("explanation")
            else (
                f"Assigned Level {level} backed by {len(sk_receipts)} Evidence Receipt(s) and {len(corrobs)} corroborating artifact(s)."
                if level >= 1
                else ("Self-reported claim awaiting practical assessment verification." if is_claimed else "No practical evidence recorded yet.")
            )
        )

        _add_node({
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
            "level_explanation": level_explanation,
        })

        if is_claimed:
            cl_id = f"CLAIM:{sid}"
            _add_node({
                "id": cl_id,
                "node_type": "claim",
                "skill_id": sid,
                "label": f"Claim: {sk['name']}",
                "source": "resume" if sid in resume_claimed else "profile",
                "status": "verified" if level >= 1 else "unverified_claim",
            })
            edges.append({"source": f"LEARNER:{learner_id}", "target": cl_id, "edge_type": "claims"})
            edges.append({"source": cl_id, "target": f"SKILL:{sid}", "edge_type": "asserts"})

        for p in prereq_ids:
            if p in topo_order:
                edges.append({"source": f"SKILL:{p}", "target": f"SKILL:{sid}", "edge_type": "prerequisite"})

        for art in corrobs:
            art_node_id = f"ART:{art['artifact_id']}"
            _add_node({
                "id": art_node_id,
                "node_type": "artifact",
                "label": f"{art['artifact_type'].title()}: {art.get('title') or art['artifact_id']}",
                "artifact_type": art["artifact_type"],
                "status": art["status"],
            })
            edges.append({"source": f"LEARNER:{learner_id}", "target": art_node_id, "edge_type": "submitted"})
            edges.append({"source": art_node_id, "target": f"SKILL:{sid}", "edge_type": "corroborates"})

        for rc in sk_receipts[:3]:
            rc_node_id = f"RCP:{rc['receipt_id']}"
            _add_node({
                "id": rc_node_id,
                "node_type": "receipt",
                "label": f"Receipt {rc['receipt_id']} (L{rc['proficiency_level']})",
                "source_type": rc["source_type"],
                "confidence": rc["confidence"],
                "explanation": rc.get("explanation"),
            })
            edges.append({"source": rc_node_id, "target": f"SKILL:{sid}", "edge_type": "proves"})
            if rc["source_type"] == "interview":
                iv_node = f"INT:{rc['source_id']}"
                _add_node({"id": iv_node, "node_type": "interview", "label": f"AI Interview {rc['source_id']}"})
                edges.append({"source": iv_node, "target": rc_node_id, "edge_type": "generated"})
            elif rc["source_type"] == "assessment":
                as_node = f"ASSESS:{rc['source_id']}"
                _add_node({"id": as_node, "node_type": "assessment", "label": f"Assessment {rc['source_id']}"})
                edges.append({"source": as_node, "target": rc_node_id, "edge_type": "generated"})

        for cr in sk_creds[:2]:
            cr_node_id = f"CRED:{cr['credential_id']}"
            _add_node({
                "id": cr_node_id,
                "node_type": "credential",
                "label": f"Signed {cr['credential_id']}",
                "proficiency_level": cr["proficiency_level"],
                "status": "fresh",
            })
            edges.append({"source": f"SKILL:{sid}", "target": cr_node_id, "edge_type": "issues"})

    # Attach non-receipted interview/assessment activity summaries if any exist
    for iv in interviews[:2]:
        iv_id = f"INT:{iv['id']}"
        _add_node({"id": iv_id, "node_type": "interview", "label": f"Interview {iv['id']} ({iv['language']})"})
        edges.append({"source": f"LEARNER:{learner_id}", "target": iv_id, "edge_type": "completed"})
    for sess in assessments[:2]:
        as_id = f"ASSESS:{sess['id']}"
        _add_node({"id": as_id, "node_type": "assessment", "label": f"Assessment {sess['id']} ({sess['status']})"})
        edges.append({"source": f"LEARNER:{learner_id}", "target": as_id, "edge_type": "attempted"})

    if role_meta:
        role_node_id = f"ROLE:{role_meta['id']}"
        _add_node({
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

    # Build DFS provenance paths & BFS neighborhoods cleanly per skill
    nodes_by_id = {n["id"]: n for n in nodes}
    adj_rev: dict[str, list[str]] = {}
    undirected_adj: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for e in edges:
        adj_rev.setdefault(e["target"], []).append(e["source"])
        undirected_adj.setdefault(e["source"], []).append(e["target"])
        undirected_adj.setdefault(e["target"], []).append(e["source"])

    provenance_paths: dict[str, list[str]] = {}
    neighborhoods: dict[str, list[dict[str, Any]]] = {}
    for sid in topo_order:
        provenance_paths[sid] = _dfs_provenance_chain(sid, adj_rev=adj_rev, nodes_by_id=nodes_by_id)
        neighborhoods[f"SKILL:{sid}"] = _bfs_neighborhood(f"SKILL:{sid}", undirected_adj=undirected_adj, max_hops=2)

    verified_count = sum(1 for sid in focus_skills if int(skill_evidence.get(sid, {}).get("estimated_level", 0)) >= 1)
    unverified_claims = sorted(sid for sid in claimed_skills if int(skill_evidence.get(sid, {}).get("estimated_level", 0)) == 0)
    for sid in unverified_claims:
        conflicts.append({
            "kind": "unverified_claim_gap",
            "skills": [sid],
            "reason": f"Claimed skill {sid} lacks practical assessment corroboration.",
        })

    return {
        "learner_id": learner_id,
        "target_role": dict(role_meta) if role_meta else None,
        "topological_unlock_order": topo_order,
        "nodes": nodes,
        "edges": edges,
        "blockers": blockers,
        "provenance_paths": provenance_paths,
        "neighborhoods": neighborhoods,
        "duplicate_or_conflicting_claims": conflicts,
        "summary": {
            "total_focus_skills": len(topo_order),
            "verified_skills_count": verified_count,
            "unverified_claims_count": len(unverified_claims),
            "unverified_claim_ids": unverified_claims,
            "receipts_count": len(receipts),
            "active_credentials_count": sum(1 for c in creds if not c["revoked"]),
            "overall_freshness": freshness["overall_freshness"],
            "stale_skills_count": freshness["stale_or_expired_count"],
            "conflicts_count": len(conflicts),
        },
        "freshness_queue": freshness["priority_queue"],
    }
