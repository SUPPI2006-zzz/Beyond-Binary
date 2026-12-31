"""Idempotent, dialect-aware database migration runner (SQLite & PostgreSQL)."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.engine import Engine

from backend.models.schema import metadata

MIGRATIONS: list[tuple[str, list[str]]] = [
    (
        "0001_initial_schema_baseline",
        [],
    ),
    (
        "0002_verify_mentor_and_rag_columns",
        [],
    ),
]


def apply_migrations(engine: Engine) -> list[str]:
    """Ensure all metadata tables exist and apply any pending versioned migrations idempotently."""
    metadata.create_all(engine)
    applied_now: list[str] = []
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "version VARCHAR(120) PRIMARY KEY, "
                "applied_at VARCHAR(64) NOT NULL)"
            )
        )
        existing = {
            row[0]
            for row in conn.execute(text("SELECT version FROM schema_migrations")).fetchall()
        }
        for version, statements in MIGRATIONS:
            if version in existing:
                continue
            for stmt in statements:
                conn.execute(text(stmt))
            conn.execute(
                text("INSERT INTO schema_migrations (version, applied_at) VALUES (:v, :ts)"),
                {"v": version, "ts": datetime.now(timezone.utc).isoformat()},
            )
            applied_now.append(version)
    return applied_now
