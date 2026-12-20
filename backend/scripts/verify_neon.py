"""Read-only verification script for the live Neon PostgreSQL database.

Never prints DATABASE_URL or passwords. Checks table completeness against
SQLAlchemy metadata, foreign keys, indexes, and row counts.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine, text
from backend.config import database_url
from backend.models import schema as db


def main() -> int:
    url = database_url()
    if not url.startswith("postgresql"):
        print("ERROR: DATABASE_URL is not configured for PostgreSQL.", file=sys.stderr)
        return 1

    engine = create_engine(url, pool_pre_ping=True)
    expected = [t.name for t in db.metadata.sorted_tables]

    with engine.connect() as conn:
        pg_version = conn.execute(text("SELECT version()")).scalar()
        current_db = conn.execute(text("SELECT current_database()")).scalar()
        existing = {
            r[0]
            for r in conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).fetchall()
        }
        fk_count = conn.execute(
            text(
                "SELECT count(*) FROM information_schema.table_constraints "
                "WHERE constraint_schema = 'public' AND constraint_type = 'FOREIGN KEY'"
            )
        ).scalar()
        idx_count = conn.execute(
            text("SELECT count(*) FROM pg_indexes WHERE schemaname = 'public'")
        ).scalar()

        missing = [n for n in expected if n not in existing]
        print(f"DATABASE={current_db}")
        print(f"POSTGRES_VERSION={pg_version}")
        print(f"EXPECTED_TABLES={len(expected)}")
        print(f"EXISTING_TABLES={len(existing)}")
        print(f"MISSING_TABLES={len(missing)}")
        print(f"FOREIGN_KEYS={fk_count}")
        print(f"INDEXES={idx_count}")

        key_tables = [
            "skills",
            "skill_prerequisites",
            "job_roles",
            "job_requirements",
            "learner_profiles",
            "historical_attempts",
            "assessment_questions",
            "descriptive_prompts",
            "sample_answers",
            "learning_resources",
            "recruiter_queries",
            "fairness_probes",
            "organizations",
            "recruiter_profiles",
            "job_postings",
            "rag_documents",
            "rag_chunks",
            "chat_sessions",
            "chat_messages",
            "digital_credentials",
        ]
        print("--- KEY TABLE ROW COUNTS ---")
        for tbl in key_tables:
            if tbl in existing:
                cnt = conn.execute(text(f'SELECT count(*) FROM public."{tbl}"')).scalar()
                print(f"{tbl}={cnt}")
            else:
                print(f"{tbl}=MISSING")

    return 0 if not missing else 2


if __name__ == "__main__":
    raise SystemExit(main())
