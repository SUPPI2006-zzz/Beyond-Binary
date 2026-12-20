from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "data/original/ps3_mock_kit"


def _load_dotenv_if_present() -> None:
    """Minimal stdlib loader for backend/.env so DATABASE_URL works without extra deps.
    Never overwrites existing process environment variables and never logs values.
    """
    env_path = ROOT / "backend" / ".env"
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ and val:
            os.environ[key] = val


_load_dotenv_if_present()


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
