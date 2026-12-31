"""Idempotent Beyond Binary 2.0 demo seed script (safe alongside seed.py & seed_complete_demo.py)."""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import func, select
from backend.config import database_url
from backend.models import schema as db
from backend.routes.journey import _DEFAULT_MODULES
from backend.services.claim_verifier import verify_github_claim
from backend.services.evidence_receipts import issue_evidence_receipt
from backend.services.rag_ingestion import reindex_knowledge_base


def seed_v2_demo(engine) -> dict[str, int]:
    """Seed realistic fictional Beyond Binary 2.0 demo records idempotently."""
    counts: dict[str, int] = {}
    with engine.begin() as conn:
        # 1. Learning modules
        if (conn.scalar(select(func.count()).select_from(db.learning_modules)) or 0) == 0:
            allowed_cols = set(db.learning_modules.c.keys())
            for mod in _DEFAULT_MODULES:
                conn.execute(
                    db.learning_modules.insert().values(**{k: v for k, v in mod.items() if k in allowed_cols})
                )
        counts["learning_modules"] = conn.scalar(select(func.count()).select_from(db.learning_modules)) or 0

        # 2. Sample GitHub verification & Evidence Receipt for L050
        l050 = conn.execute(select(db.learners.c.id).where(db.learners.c.id == "L050")).scalar_one_or_none()
        if l050:
            if (conn.scalar(select(func.count()).select_from(db.verification_artifacts).where(db.verification_artifacts.c.learner_id == "L050")) or 0) == 0:
                verify_github_claim(
                    conn,
                    learner_id="L050",
                    github_url="https://github.com/demo-l050/attendance-api",
                    claimed_skills=["S01", "S05"],
                    repo_manifest={
                        "languages": ["Python", "SQL"],
                        "has_tests": True,
                        "has_readme": True,
                        "commit_count": 12,
                        "summary": "Flask SQLite attendance tracker with pytest validation",
                    },
                    fetch_live=False,
                )
            if (conn.scalar(select(func.count()).select_from(db.evidence_receipts).where(db.evidence_receipts.c.learner_id == "L050")) or 0) == 0:
                issue_evidence_receipt(
                    conn,
                    learner_id="L050",
                    skill_id="S01",
                    source_type="assessment",
                    source_id="DEMO-SEED-L050",
                    prompt_text="Explain Python even-sum trace and mutable default fix.",
                    response_text="Uses modulo check and cache=None sentinel to avoid shared dict state.",
                    proficiency_level=2,
                    confidence=0.78,
                    rubric_breakdown={"correctness": "strong", "reasoning_quality": "clear"},
                    evaluator_version="bb-eval-v1.0",
                    explanation="Seeded demo Evidence Receipt for L050.",
                    evidence_count=2,
                )
            # Placement consent & engagement for L050
            if conn.execute(select(db.placement_consents.c.id).where(db.placement_consents.c.learner_id == "L050")).scalar_one_or_none() is None:
                conn.execute(
                    db.placement_consents.insert().values(
                        id="PCON-DEMO-L050",
                        learner_id="L050",
                        institution_name="Hubballi Institute of Technology (Demo)",
                        consent_granted=True,
                        share_resumes=True,
                        share_readiness=True,
                        updated_at=datetime.now(timezone.utc),
                    )
                )
            if conn.execute(select(db.learner_engagement.c.id).where(db.learner_engagement.c.learner_id == "L050")).scalar_one_or_none() is None:
                conn.execute(
                    db.learner_engagement.insert().values(
                        id="ENG-DEMO-L050",
                        learner_id="L050",
                        xp=240,
                        current_streak_days=5,
                        longest_streak_days=7,
                        league="silver",
                        last_active_date=datetime.now(timezone.utc).date().isoformat(),
                        opt_in_leaderboard=True,
                    )
                )

        # 3. Placement officer & sample campus drive
        if (conn.scalar(select(func.count()).select_from(db.placement_officers)) or 0) == 0:
            conn.execute(
                db.placement_officers.insert().values(
                    id="PO01",
                    user_id=None,
                    institution_name="Hubballi Institute of Technology (Demo)",
                    display_name="Placement Cell Officer",
                    department="Training & Placements",
                    is_mock=True,
                )
            )
        if (conn.scalar(select(func.count()).select_from(db.campus_drives)) or 0) == 0:
            conn.execute(
                db.campus_drives.insert().values(
                    id="DRV-DEMO-01",
                    officer_id="PO01",
                    organization_name="North Karnataka Digital Works (Fictional)",
                    role_id="J01",
                    title="2027 Junior Software Developer Campus Drive",
                    drive_date="2027-02-15",
                    min_readiness=40.0,
                    status="active",
                    details_json={"fictional_demo": True},
                )
            )

        # 4. Role Challenge Studio sample
        if (conn.scalar(select(func.count()).select_from(db.role_challenges)) or 0) == 0:
            conn.execute(
                db.role_challenges.insert().values(
                    id="RCH-DEMO-01",
                    recruiter_id="REC01",
                    role_id="J01",
                    skill_id="S05",
                    title="SQL Parameterized Query Audit",
                    challenge_type="role_simulation",
                    difficulty=0.2,
                    prompt_en="Spot the SQL injection risk in string-formatted SELECT queries and rewrite using parameterized bindings.",
                    prompt_kn=None,
                    rubric_json={"expected_evidence": ["parameterized", "placeholder", "injection", "bind"]},
                    fairness_checked=True,
                    status="active",
                )
            )

        # 5. Reindex RAG with Beyond Binary 2.0 policy docs
        reindex_knowledge_base(conn)
        counts["rag_documents"] = conn.scalar(select(func.count()).select_from(db.documents)) or 0

    return counts


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Seed Beyond Binary 2.0 demo data.")
    parser.add_argument("--sqlite", action="store_true", help="Force local SQLite database/beyond_binary.sqlite3")
    args = parser.parse_args()
    url = f"sqlite:///{ROOT / 'database/beyond_binary.sqlite3'}" if args.sqlite else database_url()
    eng = db.connect(url)
    db.metadata.create_all(eng)
    print(seed_v2_demo(eng))
