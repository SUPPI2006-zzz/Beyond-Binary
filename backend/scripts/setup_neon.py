"""Initialize the Neon PostgreSQL database safely and idempotently.

- Loads DATABASE_URL from backend/.env via backend.config (never prints secrets).
- Refuses to silently fall back to SQLite.
- Never runs DROP TABLE or TRUNCATE.
- Uses SQLAlchemy metadata.create_all() inside a transaction to ensure all 50
  tables, constraints, foreign keys, and indexes exist in dependency order.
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
        print("ERROR: DATABASE_URL is not configured for PostgreSQL (refusing SQLite fallback).", file=sys.stderr)
        return 1

    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as conn:
        pg_version = conn.execute(text("SELECT version()")).scalar()
        current_db = conn.execute(text("SELECT current_database()")).scalar()
        existing_before = {
            r[0]
            for r in conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).fetchall()
        }

    print(f"CONNECTED_DATABASE={current_db}")
    print(f"POSTGRES_VERSION={pg_version}")
    print(f"EXISTING_TABLES_BEFORE={len(existing_before)}")

    expected = [t.name for t in db.metadata.sorted_tables]
    with engine.begin() as conn:
        db.metadata.create_all(conn)

    with engine.connect() as conn:
        existing_after = {
            r[0]
            for r in conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).fetchall()
        }

    missing = [name for name in expected if name not in existing_after]
    print(f"EXPECTED_TABLES={len(expected)}")
    print(f"EXISTING_TABLES_AFTER={len(existing_after)}")
    print(f"MISSING_TABLES={len(missing)}")
    if missing:
        print("MISSING_LIST=" + ", ".join(missing))
        return 2

    print("NEON_SCHEMA_INIT=OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
