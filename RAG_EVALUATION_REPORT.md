# Beyond Binary 2.0 — RAG Evaluation Report (Phase 6.5A / 6.5C)

## 1. Architecture Summary
The hybrid RAG pipeline in `backend/services/rag_retrieval.py` and `backend/routes/chat.py` implements:
- **Query Rewriting** (`rewrite_query`): Expands common technical abbreviations (`db`, `dsa`, `ml`, `ai`, `rag`, `oop`, `js`, `ts`, `py`, `k8s`) to improve lexical and semantic recall.
- **Dual-Signal Retrieval & Reciprocal Rank Fusion** (`reciprocal_rank_fusion`, `k=60`): Combines TF-IDF lexical similarity with vector cosine similarity when `GEMINI_API_KEY` or `OPENAI_API_KEY` embeddings are configured, and falls back deterministically to TF-IDF + reranking when offline.
- **Deterministic Reranker**: Boosts exact phrase matches, domain-aligned chunks, and skill-tag matches.
- **Private Document Isolation**: Private learner documents (`source_type="private:<learner_id>"`, `metadata_json.owner_id`) are filtered server-side by `owner_learner_id` so cross-learner retrieval never leaks private notes.
- **Streaming & Observability**: `POST /api/chat/sessions/<id>/stream` provides Server-Sent Events (SSE), and `GET /api/chat/sessions/<id>/summary` reports message count, estimated token usage, estimated cost, and topic summary.

## 2. Measured Verification Results (Phase 6.5C)
- **Private Document Isolation**: Verified in `backend/tests/test_phase6_5c_hardening.py` (`L050` retrieves `PDOC-*` on `"Raft leader election quorum"`, while `L001` receives zero hits for `L050`'s private doc, and deletion immediately removes it from retrieval).
- **Query Expansion & RRF**: Verified deterministically in `test_rag_rewrite_rrf_private_docs_isolation_summary_and_stream`.
- **SSE Streaming & Token Usage**: Verified `text/event-stream` chunked output and non-zero token/cost summary.
- **Limitation**: When `GEMINI_API_KEY` and `OPENAI_API_KEY` are unset, `retrieval_mode` reports `lexical_tfidf_fallback` rather than fabricating dense vector embeddings.
