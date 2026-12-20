"""Configurable embedding provider, cosine similarity, TF-IDF lexical scoring, and hybrid retrieval."""
from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.engine import Connection

from backend.algorithms.skill_extractor import SKILL_ALIASES
from backend.models import schema as db

_TOKEN_RE = re.compile(r"[a-z0-9_+#]+|[\u0C80-\u0CFF]+")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how", "i",
    "in", "is", "it", "my", "of", "on", "or", "should", "the", "to", "what",
    "which", "why", "with", "do", "did", "am", "can", "me", "this", "that",
}


class EmbeddingProvider:
    """Configurable external embedding client (Gemini or OpenAI) reading env credentials only."""

    def __init__(self, timeout_seconds: float = 10.0):
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def status() -> dict[str, Any]:
        pref = os.environ.get("AI_PROVIDER", "auto").strip().lower()
        gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
        openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if pref in {"auto", "gemini"} and gemini_key:
            return {
                "configured": True,
                "provider": "gemini",
                "embedding_model": os.environ.get("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
            }
        if pref in {"auto", "openai"} and openai_key:
            return {
                "configured": True,
                "provider": "openai",
                "embedding_model": os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
            }
        return {"configured": False, "provider": None, "embedding_model": None}

    def embed_text(self, text: str) -> tuple[list[float], str] | None:
        info = self.status()
        if not info["configured"]:
            return None
        provider = info["provider"]
        model = info["embedding_model"]
        try:
            if provider == "gemini":
                api_key = os.environ["GEMINI_API_KEY"].strip()
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent?key={api_key}"
                body = json.dumps({"content": {"parts": [{"text": text[:4000]}]}}).encode("utf-8")
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
                with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                    parsed = json.loads(resp.read().decode("utf-8"))
                    vec = [float(x) for x in parsed["embedding"]["values"]]
                    return vec, model

            api_key = os.environ["OPENAI_API_KEY"].strip()
            url = "https://api.openai.com/v1/embeddings"
            body = json.dumps({"model": model, "input": text[:4000]}).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                parsed = json.loads(resp.read().decode("utf-8"))
                vec = [float(x) for x in parsed["data"][0]["embedding"]]
                return vec, model
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError):
            return None


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-dimension vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def tokenize_with_aliases(text: str) -> list[str]:
    """Tokenize English/Kannada query text and expand bilingual taxonomy aliases."""
    raw_tokens = _TOKEN_RE.findall((text or "").lower())
    tokens = [t for t in raw_tokens if t not in _STOPWORDS and len(t) >= 2]
    expanded = list(tokens)
    lowered = (text or "").lower()
    for sid, groups in SKILL_ALIASES.items():
        all_aliases = list(groups.get("en", ())) + list(groups.get("kn", ()))
        if any(a.lower() in lowered for a in all_aliases):
            expanded.append(sid.lower())
            for en_a in groups.get("en", ())[:1]:
                expanded.extend(_TOKEN_RE.findall(en_a.lower()))
    return expanded


def retrieve_chunks(
    conn: Connection,
    *,
    query: str,
    top_k: int = 5,
    source_types: set[str] | None = None,
    language_filter: str | None = None,
    embedding_provider: EmbeddingProvider | None = None,
    min_score: float = 0.05,
) -> dict[str, Any]:
    """
    Hybrid retrieval combining semantic cosine similarity (when embeddings are available)
    and TF-IDF lexical relevance with bilingual taxonomy alias expansion.
    """
    rows = conn.execute(
        select(
            db.chunks.c.id.label("chunk_id"),
            db.chunks.c.document_id,
            db.chunks.c.body,
            db.chunks.c.embedding,
            db.chunks.c.embedding_model,
            db.chunks.c.vector_dim,
            db.documents.c.title,
            db.documents.c.source_type,
            db.documents.c.source_ref,
            db.documents.c.source_uri,
            db.documents.c.language,
            db.documents.c.metadata_json,
        ).select_from(db.chunks.join(db.documents, db.chunks.c.document_id == db.documents.c.id))
    ).mappings().all()

    filtered = []
    for r in rows:
        if source_types and r["source_type"] not in source_types:
            continue
        if language_filter and r["language"] not in {language_filter, "bilingual", "en"}:
            continue
        filtered.append(dict(r))

    if not filtered:
        return {"retrieval_mode": "empty_index", "chunks": []}

    # TF-IDF lexical scoring
    q_tokens = tokenize_with_aliases(query)
    q_counts = Counter(q_tokens)
    doc_tokens_list = [tokenize_with_aliases(r["title"] + " " + r["source_ref"] + " " + r["body"]) for r in filtered]
    n_docs = len(filtered)
    df: Counter[str] = Counter()
    for dtoks in doc_tokens_list:
        for tok in set(dtoks):
            df[tok] += 1

    lexical_raw: list[float] = []
    for dtoks in doc_tokens_list:
        d_counts = Counter(dtoks)
        denom = max(1, len(dtoks))
        score = 0.0
        for tok, qf in q_counts.items():
            if tok in d_counts:
                idf = math.log((n_docs + 1) / (df[tok] + 1)) + 1.0
                tf = d_counts[tok] / denom
                score += (tf * qf) * idf
        lexical_raw.append(score)

    max_lex = max(lexical_raw) if lexical_raw else 0.0
    lexical_norm = [(s / max_lex) if max_lex > 0 else 0.0 for s in lexical_raw]

    # Semantic cosine similarity when configured & compatible vectors exist
    emb_prov = embedding_provider or EmbeddingProvider()
    q_emb = emb_prov.embed_text(query)
    semantic_scores: list[float] = [0.0] * n_docs
    used_semantic = False
    if q_emb is not None:
        q_vec, q_model = q_emb
        for i, r in enumerate(filtered):
            c_vec = r.get("embedding")
            if c_vec and r.get("embedding_model") == q_model and r.get("vector_dim") == len(q_vec):
                semantic_scores[i] = max(0.0, cosine_similarity(q_vec, c_vec))
                used_semantic = True

    scored_items: list[tuple[float, dict[str, Any]]] = []
    for i, r in enumerate(filtered):
        final_score = (0.6 * semantic_scores[i] + 0.4 * lexical_norm[i]) if used_semantic else lexical_norm[i]
        if final_score >= min_score:
            scored_items.append(
                (
                    round(final_score, 4),
                    {
                        "chunk_id": r["chunk_id"],
                        "document_id": r["document_id"],
                        "source_ref": r["source_ref"],
                        "source_uri": r["source_uri"],
                        "source_type": r["source_type"],
                        "title": r["title"],
                        "language": r["language"],
                        "body": r["body"],
                        "score": round(final_score, 4),
                        "metadata": r["metadata_json"],
                    },
                )
            )

    scored_items.sort(key=lambda x: (-x[0], x[1]["source_ref"], x[1]["chunk_id"]))
    dedup: list[dict[str, Any]] = []
    seen_docs: set[str] = set()
    for _, item in scored_items:
        if item["document_id"] in seen_docs:
            continue
        seen_docs.add(item["document_id"])
        dedup.append(item)
        if len(dedup) >= top_k:
            break

    return {
        "retrieval_mode": "hybrid_semantic_and_lexical" if used_semantic else "lexical_tfidf_fallback",
        "chunks": dedup,
    }
