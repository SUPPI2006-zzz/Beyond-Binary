"""Opaque HMAC-SHA256 blind recruitment identifier helpers (never embeds learner_id)."""
from __future__ import annotations

import hashlib
import hmac
import os
from sqlalchemy import select
from backend.models import schema as db


def _secret() -> bytes:
    return os.environ.get("BLIND_ALIAS_SECRET", "beyond-binary-blind-alias-key").encode("utf-8")


def opaque_blind_id(learner_id: str) -> str:
    digest = hmac.new(_secret(), str(learner_id).encode("utf-8"), hashlib.sha256).hexdigest()[:8].upper()
    return f"BLIND-{digest}"


def resolve_candidate_identifier(conn, raw_id: str) -> str:
    val = str(raw_id or "").strip()
    if val.startswith("BLIND-"):
        for lid in conn.scalars(select(db.learners.c.id)):
            if opaque_blind_id(lid) == val:
                return lid
    return val.replace("CAND-", "")
