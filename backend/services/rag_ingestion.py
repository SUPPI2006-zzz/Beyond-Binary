"""Public-safe RAG knowledge base ingestion, normalization, chunking, and incremental indexing."""
from __future__ import annotations

import hashlib
import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.engine import Connection

from backend.models import schema as db
from backend.services.rag_retrieval import EmbeddingProvider
from backend.services.resource_recommender import PUBLIC_FREE_RESOURCES

INDEX_VERSION = "bb-rag-v1.0"
DEFAULT_CHUNK_SIZE = 450
DEFAULT_CHUNK_OVERLAP = 60

_POLICY_DOCS: tuple[dict[str, str], ...] = (
    {
        "source_uri": "policy://proficiency-levels",
        "source_ref": "POLICY-LEVELS",
        "title": "Proficiency Level Definitions (0-4)",
        "body": (
            "Beyond Binary uses a 0-4 proficiency scale. Level 0 means no demonstrated evidence. "
            "Level 1 means guided beginner. Level 2 means can perform normal tasks independently. "
            "Level 3 means can explain, debug and handle unfamiliar variations. "
            "Level 4 means advanced ability, complex reasoning and design."
        ),
    },
    {
        "source_uri": "policy://ats-scoring",
        "source_ref": "POLICY-ATS",
        "title": "Resume Compatibility (ATS) Scoring Policy",
        "body": (
            "Beyond Binary Resume Compatibility Metric weights: Required skill coverage 50, "
            "Project and experience relevance 20, Resume structure and readability 15, "
            "Evidence of accomplishments 10, Role-specific terminology 5. Total 100. "
            "Resume claims are marked resume_claimed and never grant verified proficiency."
        ),
    },
    {
        "source_uri": "policy://credential-verification",
        "source_ref": "POLICY-CREDENTIALS",
        "title": "Digital Credential Eligibility & Ed25519 Verification",
        "body": (
            "Verified digital credentials require confirmed proficiency >= 1, at least 2 independent "
            "confirmed assessment records, confidence >= 0.65, and no unresolved integrity flags. "
            "Resume claims, completed learning resources, and provisional fallback assessments do not qualify. "
            "Credentials are signed with Ed25519 and verifiable publicly via /api/verify/{credential_id} and QR code."
        ),
    },
    {
        "source_uri": "policy://fairness-and-privacy",
        "source_ref": "POLICY-FAIRNESS",
        "title": "Fairness, Language Equality & Privacy Policy",
        "body": (
            "Beyond Binary never ranks or scores learners by gender, name, religion, caste, college tier, "
            "academic marks, age, or home language. English and Kannada receive equal scoring rules. "
            "Assessment answer keys, private signing keys, raw resumes, and private answers are never indexed."
        ),
    },
    {
        "source_uri": "policy://beyond-binary-2-0-innovations",
        "source_ref": "POLICY-INNOVATIONS-2",
        "title": "Beyond Binary 2.0 Proof Graph, Evidence Receipts, Freshness & Accessibility",
        "body": (
            "Beyond Binary 2.0 introduces the Proof Graph (linking resume/GitHub/certificate claims, "
            "Evidence Receipts, skill prerequisites, Ed25519 credentials, and role readiness), "
            "SHA-256 Evidence Receipts with statistical confidence intervals, Proof Freshness half-life decay "
            "with targeted re-assessments, Career Readiness What-If Simulator, Role Challenge Studio, "
            "Reviewer Calibration, Portable Proof Bundles, and Accessibility-First Accommodations (extra time, "
            "dyslexia mode, screen-reader steps) without lowering rubric standards. "
            "Engagement XP, streaks, and leagues never count as verified skill evidence."
        ),
    },
    {
        "source_uri": "policy://authentication-neon",
        "source_ref": "POLICY-AUTH-NEON",
        "title": "Authentication with Neon Managed Better Auth",
        "body": (
            "Beyond Binary uses Neon Managed Better Auth for email and password sign-up and sign-in, "
            "backed by Neon PostgreSQL 18.7. Passwords require at least 12 characters with matching confirmation. "
            "Registration supports 11 career options including Student, Complete Beginner, Backend Developer, "
            "Frontend Developer, Data Analyst, ML Engineer, Full Stack Developer, Cloud/DevOps Engineer, "
            "Cybersecurity Analyst, UI/UX Designer, and Not Sure Yet (Guide Me). "
            "After signing in, the user is redirected to the dashboard and the navbar displays their name and a Sign Out button."
        ),
    },
    {
        "source_uri": "policy://skill-universe-languages",
        "source_ref": "POLICY-SKILL-UNIVERSE",
        "title": "Interactive 3D Skill Universe & Programming Languages",
        "body": (
            "The Explore Skill Universe 3D solar system displays all 32 core taxonomy skills from /api/skills "
            "plus 16 extended programming languages under the Languages filter: TypeScript, Java, C, C++, C#, "
            "Go (Golang), Rust, Kotlin, Swift, PHP, Ruby, Dart, R, Scala, Bash/Shell, and Solidity. "
            "Extended languages start unassessed (Level 0) until verified by practical assessment evidence. "
            "Users can pick any planet or language directly from the Select Planet / Language dropdown, "
            "filter by category or search, toggle Orbits and Labels, or switch to accessible List View."
        ),
    },
    {
        "source_uri": "policy://onboarding-personalization",
        "source_ref": "POLICY-ONBOARDING",
        "title": "Progressive Learner Onboarding & Beginner Guidance",
        "body": (
            "Onboarding (/onboarding) lets learners choose a profile: Complete Beginner, School Student, "
            "College Student, Self-Taught Learner, Fresher, Job Seeker, Working Professional, or Career Switcher. "
            "Learners select from 14 goals, experience level, weekly learning hours, and English or Kannada language. "
            "Preferences persist in Neon PostgreSQL (onboarding_preferences). When a learner selects Beginner "
            "or Complete Beginner, Binary AI prioritizes their beginner onboarding profile instead of any legacy "
            "demo role such as Business Analyst (trainee), and guides them with foundational skills first."
        ),
    },
    {
        "source_uri": "policy://platform-updates",
        "source_ref": "POLICY-PLATFORM-UPDATES",
        "title": "Beyond Binary Latest Platform Features & Architecture",
        "body": (
            "Latest Beyond Binary updates include: Arctic Intelligence light and dark themes with a persistent "
            "flowing ribbon background across all routes; live Gemini (gemini-3.5-flash-lite) generation and "
            "gemini-embedding-001 (3072-dim) hybrid semantic+lexical RAG over Neon PostgreSQL 18.7; "
            "practical adaptive assessments (/assessment) with Quick (5), Standard (10), and Deep (15) challenge lengths "
            "in English and Kannada; Digital Skill Passports (/passport) showing Ed25519-signed credentials and QR verification "
            "(empty until real assessment evidence qualifies and is issued); and a blind-review Recruiter Portal (/recruiter) "
            "using anonymized CAND-Lxxx IDs to hide personal background and prevent bias."
        ),
    },
)


def _fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> list[str]:
    """Split normalized text into bounded chunks with controlled overlap."""
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start += step
    return chunks


def collect_public_safe_documents(conn: Connection) -> list[dict[str, Any]]:
    """
    Gather strictly public-safe knowledge documents from catalog tables and policies.
    Never reads answer_key, sample_answers, raw resumes, private signing keys, or learner answers.
    """
    docs: list[dict[str, Any]] = []

    # 1. Skills & prerequisites
    prereqs_by_skill: dict[str, list[str]] = {}
    for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings():
        prereqs_by_skill.setdefault(r["skill_id"], []).append(r["requires"])

    for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases).order_by(db.skills.c.id)).mappings():
        pre_list = sorted(prereqs_by_skill.get(r["id"], []))
        pre_txt = f"Prerequisites: {', '.join(pre_list)}." if pre_list else "Prerequisites: none."
        aliases_txt = f"Aliases: {r['aliases']}." if r["aliases"] else ""
        body = f"Skill {r['id']}: {r['name']} (category: {r['category']}). {aliases_txt} {pre_txt}".strip()
        docs.append({
            "source_uri": f"skill://{r['id']}",
            "source_ref": r["id"],
            "source_type": "skill",
            "title": f"{r['name']} ({r['id']})",
            "language": "bilingual",
            "body": body,
            "metadata": {"skill_id": r["id"], "category": r["category"], "prerequisites": pre_list},
        })

    # 2. Job roles & requirements
    reqs_by_role: dict[str, list[str]] = {}
    for r in conn.execute(select(db.requirements.c.role_id, db.requirements.c.skill_id, db.requirements.c.min_level)).mappings():
        reqs_by_role.setdefault(r["role_id"], []).append(f"{r['skill_id']} (Level {r['min_level']})")

    for r in conn.execute(select(db.roles.c.id, db.roles.c.title, db.roles.c.description).order_by(db.roles.c.id)).mappings():
        req_txt = ", ".join(sorted(reqs_by_role.get(r["id"], [])))
        body = f"Job role {r['id']}: {r['title']}. {r['description']} Required skills: {req_txt}."
        docs.append({
            "source_uri": f"role://{r['id']}",
            "source_ref": r["id"],
            "source_type": "role",
            "title": f"{r['title']} ({r['id']})",
            "language": "en",
            "body": body,
            "metadata": {"role_id": r["id"]},
        })

    # 3. Organizer fictional learning resources + curated public free resources
    for r in conn.execute(select(db.resources).order_by(db.resources.c.id)).mappings():
        body = (
            f"Fictional demo resource {r['id']}: {r['title']}. Skill: {r['skill_id']}. "
            f"Language: {r['language']}. Format: {r['kind']}. Duration: {r['minutes']} minutes. "
            f"Data use: {r['data_use']}. Cost: {r['cost']}. Up to Level {r['teaches_up_to_level']}."
        )
        docs.append({
            "source_uri": f"resource://{r['id']}",
            "source_ref": r["id"],
            "source_type": "resource",
            "title": f"{r['title']} ({r['id']})",
            "language": "kn" if str(r["language"]).lower() == "kannada" else "en",
            "body": body,
            "metadata": {"skill_id": r["skill_id"], "fictional": True, "cost": r["cost"]},
        })

    for pub in PUBLIC_FREE_RESOURCES:
        body = (
            f"Verified public free resource {pub['id']}: {pub['title']} by {pub['provider']}. "
            f"Skill: {pub['skill_id']}. URL: {pub['url']}. Duration: {pub['minutes']} minutes. Data use: {pub['data_use']}."
        )
        docs.append({
            "source_uri": f"resource://{pub['id']}",
            "source_ref": pub["id"],
            "source_type": "resource",
            "title": pub["title"],
            "language": "en",
            "body": body,
            "metadata": {"skill_id": pub["skill_id"], "fictional": False, "url": pub["url"]},
        })

    # 4. Active fictional job postings
    for p in conn.execute(select(db.postings).where(db.postings.c.status == "active").order_by(db.postings.c.id)).mappings():
        body = (
            f"Fictional demo job posting {p['id']}: {p['title']} (role {p['role_id']}). "
            f"Location: {p['location']}, Mode: {p['work_mode']}, Salary: {p['salary_min']}-{p['salary_max']} {p['currency']}/{p['salary_period']}. "
            f"{p['description']}"
        )
        docs.append({
            "source_uri": f"job://{p['id']}",
            "source_ref": p["id"],
            "source_type": "job_posting",
            "title": f"{p['title']} ({p['id']})",
            "language": "en",
            "body": body,
            "metadata": {"job_id": p["id"], "role_id": p["role_id"], "fictional": True},
        })

    # 5. Public policy docs
    for pd in _POLICY_DOCS:
        docs.append({
            "source_uri": pd["source_uri"],
            "source_ref": pd["source_ref"],
            "source_type": "policy_doc",
            "title": pd["title"],
            "language": "en",
            "body": pd["body"],
            "metadata": {"policy": True},
        })

    return docs


def reindex_knowledge_base(
    conn: Connection,
    *,
    embedding_provider: EmbeddingProvider | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
    force: bool = False,
) -> dict[str, Any]:
    """Incrementally ingest, chunk, optionally embed, and prune stale knowledge documents."""
    emb_prov = embedding_provider or EmbeddingProvider()
    docs = collect_public_safe_documents(conn)
    active_uris = {d["source_uri"] for d in docs}

    existing_docs = {
        r["source_uri"]: dict(r)
        for r in conn.execute(select(db.documents.c.id, db.documents.c.source_uri, db.documents.c.content_fingerprint)).mappings()
    }

    added = 0
    updated = 0
    skipped = 0
    embedded_chunks = 0
    total_chunks = 0

    for d in docs:
        fp = _fingerprint(d["title"] + "\n" + d["body"])
        prev = existing_docs.get(d["source_uri"])
        if not force and prev and prev["content_fingerprint"] == fp:
            skipped += 1
            continue

        if prev:
            doc_id = prev["id"]
            conn.execute(delete(db.chunks).where(db.chunks.c.document_id == doc_id))
            conn.execute(
                db.documents.update()
                .where(db.documents.c.id == doc_id)
                .values(
                    title=d["title"],
                    source_type=d["source_type"],
                    source_ref=d["source_ref"],
                    language=d["language"],
                    content_fingerprint=fp,
                    version=INDEX_VERSION,
                    body=d["body"],
                    metadata_json=d["metadata"],
                )
            )
            updated += 1
        else:
            doc_id = f"DOC-{uuid.uuid4().hex[:12]}"
            conn.execute(
                db.documents.insert().values(
                    id=doc_id,
                    source_uri=d["source_uri"],
                    title=d["title"],
                    source_type=d["source_type"],
                    source_ref=d["source_ref"],
                    language=d["language"],
                    content_fingerprint=fp,
                    version=INDEX_VERSION,
                    body=d["body"],
                    metadata_json=d["metadata"],
                )
            )
            added += 1

        for idx, piece in enumerate(chunk_text(d["body"], chunk_size=chunk_size, overlap=overlap)):
            emb_res = emb_prov.embed_text(piece)
            emb_vec = emb_res[0] if emb_res else None
            emb_model = emb_res[1] if emb_res else None
            vec_dim = len(emb_vec) if emb_vec else None
            if emb_vec is not None:
                embedded_chunks += 1
            conn.execute(
                db.chunks.insert().values(
                    id=f"CHK-{uuid.uuid4().hex[:12]}",
                    document_id=doc_id,
                    ordinal=idx,
                    content_fingerprint=_fingerprint(piece),
                    body=piece,
                    embedding=emb_vec,
                    embedding_model=emb_model,
                    vector_dim=vec_dim,
                    metadata_json={"source_ref": d["source_ref"], "source_type": d["source_type"]},
                )
            )
            total_chunks += 1

    # Prune stale documents removed from source catalog
    removed = 0
    for uri, prev in existing_docs.items():
        if uri not in active_uris:
            conn.execute(delete(db.chunks).where(db.chunks.c.document_id == prev["id"]))
            conn.execute(delete(db.documents).where(db.documents.c.id == prev["id"]))
            removed += 1

    return {
        "index_version": INDEX_VERSION,
        "documents_total": len(docs),
        "documents_added": added,
        "documents_updated": updated,
        "documents_skipped_unchanged": skipped,
        "documents_removed_stale": removed,
        "chunks_created": total_chunks,
        "chunks_with_embeddings": embedded_chunks,
        "embedding_status": emb_prov.status(),
    }
