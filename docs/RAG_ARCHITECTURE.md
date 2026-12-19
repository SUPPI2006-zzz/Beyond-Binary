# RAG Pipeline & Multilingual AI Career Assistant (Phase 7)

Beyond Binary Phase 7 implements a production-oriented, read-only Retrieval-Augmented Generation (RAG) career assistant grounded in the platform's public-safe knowledge base and live authorized learner records.

## 1. Pipeline Flow

```text
Catalog & Policies (122 docs)
  -> Normalization & Chunking (450 chars, 60 overlap)
  -> SHA-256 Fingerprinting & Incremental Indexing (rag_documents, rag_chunks)
  -> Optional External Embeddings (Gemini text-embedding-004 / OpenAI text-embedding-3-small)
  -> Hybrid Retrieval (0.6 * cosine_similarity + 0.4 * TF-IDF lexical fallback with Kannada aliases)
  -> Live Authorized Context (rag_context.py: scores, credentials, gaps, roadmaps, jobs)
  -> Prompt-Injection Guardrail & Read-Only Enforcement
  -> Grounded Generation (Live LLM or explicit grounded_retrieval_fallback)
  -> Citation Validation (strips any source_id not actually retrieved)
```

## 2. Knowledge Sources & Exclusions

- **Indexed (122 documents, 122 chunks)**:
  - 32 organizer skills & prerequisites (`S01`–`S32`)
  - 8 organizer job roles & requirements (`J01`–`J08`)
  - 60 fictional organizer learning resources + 6 verified public free resources
  - 12 active fictional demo job postings (`JOB01`–`JOB12`)
  - 4 public policy docs (`POLICY-LEVELS`, `POLICY-ATS`, `POLICY-CREDENTIALS`, `POLICY-FAIRNESS`)
- **Strictly Excluded**: assessment `answer_key`, `sample_answers`, `fairness_probes`, private Ed25519 signing keys, API credentials, raw resumes, private learner answers, and confidential recruiter notes.

## 3. Retrieval & Benchmark Results

- **Algorithm**: Hybrid ranking combining cosine similarity (when semantic embeddings are configured and vector dimensions match) and TF-IDF lexical relevance with bilingual English/Kannada taxonomy alias expansion.
- **Reproducible 8-question benchmark** (`backend/services/rag_benchmark.py`, `top_k=5`, `lexical_tfidf_fallback`):
  - `Hit@5`: `100.0%`
  - `Mean Recall@5`: `100.0%`
  - `Avg retrieval latency`: `9.98 ms`
  - Note: Small curated benchmark (8 queries) measures lexical retrieval on the 122-doc corpus; it does not replace evaluation on a large production dataset.

## 4. Provider Configuration & Phase 3 Live Evaluation Status

Configure via environment variables (see `backend/.env.example`):
- `GEMINI_API_KEY` (default models: `gemini-2.0-flash`, `text-embedding-004`)
- `OPENAI_API_KEY` (default models: `gpt-4o-mini`, `text-embedding-3-small`)

Rebuild the index for any fresh deployment with:
```powershell
.venv\Scripts\python.exe -m backend.scripts.reindex_rag
```

**Current environment status**: No external `GEMINI_API_KEY` or `OPENAI_API_KEY` is configured. Live LLM generation, semantic embeddings, and live Phase 3 descriptive assessment evaluation (benchmarking against the 22 sample answers vs. fallback `MAE 1.227`) remain **pending API key configuration**.

## 5. Security & Prompt-Injection Protection

- User messages and retrieved documents are treated as untrusted data.
- Malicious requests attempting to reveal answer keys, system prompts, private keys, or other learners' data — or to modify proficiency/issue credentials — trigger an immediate `safety_refusal`.
- The assistant is strictly **read-only**; all state changes require explicit user actions through validated application endpoints.
