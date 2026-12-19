from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "data/original/ps3_mock_kit"


def is_production() -> bool:
    return os.environ.get("BEYOND_BINARY_ENV", "development").strip().lower() == "production"


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        if is_production():
            raise RuntimeError(
                "DATABASE_URL must be configured in production (PostgreSQL/Supabase). "
                "Refusing to fall back to local SQLite."
            )
        return f"sqlite:///{ROOT / 'database/beyond_binary.sqlite3'}"
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url
