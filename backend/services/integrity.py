"""Proportionate assessment integrity checks (non-invasive, separate from proficiency)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def is_session_expired(expires_at: Any, now: datetime | None = None) -> bool:
    """Return True if the session expiration timestamp is in the past."""
    current = now or datetime.now(timezone.utc)
    if isinstance(expires_at, str):
        parsed = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
    else:
        parsed = expires_at
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return current > parsed


def normalize_tokens(text: str) -> set[str]:
    return {t for t in text.lower().split() if len(t) > 2}


def check_sample_similarity(answer_text: str, sample_texts: list[str], threshold: float = 0.88) -> dict[str, Any] | None:
    """
    Flag high token overlap with stored sample answers for human review.
    Never auto-penalizes proficiency scores.
    """
    ans_tokens = normalize_tokens(answer_text)
    if len(ans_tokens) < 6:
        return None
    best = 0.0
    for sample in sample_texts:
        s_tokens = normalize_tokens(sample)
        if not s_tokens:
            continue
        jaccard = len(ans_tokens & s_tokens) / len(ans_tokens | s_tokens)
        if jaccard > best:
            best = jaccard
    if best >= threshold:
        return {
            "flag_type": "high_similarity_to_reference_sample",
            "severity": "review",
            "details": {
                "jaccard_similarity": round(best, 3),
                "note": "Flagged for optional human review; proficiency score unaffected.",
            },
        }
    return None
