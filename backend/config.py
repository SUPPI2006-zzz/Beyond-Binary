from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "data/original/ps3_mock_kit"


def database_url():
    url = os.environ.get("DATABASE_URL") or f"sqlite:///{ROOT / 'database/beyond_binary.sqlite3'}"
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url
