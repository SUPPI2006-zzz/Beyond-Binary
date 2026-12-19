"""Reproducible RAG retrieval evaluation & latency benchmark."""
from __future__ import annotations

import time
from typing import Any

from sqlalchemy.engine import Connection

from backend.services.rag_retrieval import retrieve_chunks

EVAL_QUESTIONS: tuple[dict[str, Any], ...] = (
    {"query": "What are the prerequisites for Backend development?", "expected_refs": {"S28", "J08"}, "lang": "en"},
    {"query": "Python skill prerequisites and category", "expected_refs": {"S01"}, "lang": "en"},
    {"query": "How are digital credentials verified and who is eligible?", "expected_refs": {"POLICY-CREDENTIALS"}, "lang": "en"},
    {"query": "Explain the ATS resume compatibility scoring weights", "expected_refs": {"POLICY-ATS"}, "lang": "en"},
    {"query": "What proficiency levels exist from 0 to 4?", "expected_refs": {"POLICY-LEVELS"}, "lang": "en"},
    {"query": "What skills are required for Junior Software Developer J01?", "expected_refs": {"J01"}, "lang": "en"},
    {"query": "Free official SQLite documentation resource", "expected_refs": {"PUB-S05", "S05"}, "lang": "en"},
    {"query": "ಪೈಥಾನ್ ಕೌಶಲ್ಯ ಮತ್ತು ಡೇಟಾಬೇಸ್ SQL", "expected_refs": {"S01", "S05"}, "lang": "kn"},
)


def run_rag_benchmark(conn: Connection, *, top_k: int = 5) -> dict[str, Any]:
    hits = 0
    recall_sum = 0.0
    latencies_ms: list[float] = []
    mode = "unknown"

    for item in EVAL_QUESTIONS:
        t0 = time.perf_counter()
        res = retrieve_chunks(conn, query=item["query"], top_k=top_k, language_filter=item["lang"])
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        mode = res["retrieval_mode"]
        got_refs = {c["source_ref"] for c in res["chunks"]}
        expected = item["expected_refs"]
        matched = got_refs & expected
        if matched:
            hits += 1
        recall_sum += len(matched) / max(1, len(expected))

    n = len(EVAL_QUESTIONS)
    return {
        "sample_size": n,
        "top_k": top_k,
        "retrieval_mode": mode,
        "hit_at_k_pct": round((hits / n) * 100.0, 2) if n else 0.0,
        "mean_recall_at_k_pct": round((recall_sum / n) * 100.0, 2) if n else 0.0,
        "avg_retrieval_latency_ms": round(sum(latencies_ms) / n, 2) if n else 0.0,
    }
