
## 2026-12-20 — Binary AI RAG Chatbot 404 "Not Found" Bug Fix
- **Symptom**: Submitting `"what skills must i learn"` in the floating Binary AI chatbot displayed `"Not Found"`.
- **Root Cause**: A stale Python/Flask server process (PID `24320`, started `2026-12-20 02:28:22 AM` before the `chat_api` blueprint was registered) was occupying `127.0.0.1:5000`, so both `GET /api/chat/status` and `POST /api/chat/sessions` returned `404 Not Found`.
- **Secondary Hardening**: Updated `frontend/src/components/BinaryMascot.jsx` to read `created.data?.session_id || created.data?.id`, reset stale session IDs on 404, show a clear user-friendly error message instead of raw `"Not Found"`, and provide a functional **Retry question** button.
- **Verification**:
  - Restarted Flask cleanly on `127.0.0.1:5000`; `POST /api/chat/sessions` returns `201` (`CHAT-*`) and `POST /api/chat/sessions/<id>/message` returns `200` with grounded RAG citations (`lexical_tfidf_fallback` / `grounded_retrieval_fallback`).
  - Added Playwright regression check covering floating mascot chat submission `"what skills must i learn"`.

## 2026-12-20 — Phase 9.3B Live Neon PostgreSQL Integration
- **Bug Fixed**: `backend/config.py` did not load `backend/.env` automatically when running standalone scripts or Flask without an external dotenv wrapper. Added a minimal stdlib loader `_load_dotenv_if_present()` that never overrides existing process env vars or logs values.
- **Neon Setup**: Created `database/neon_setup.sql`, `database/verify_neon_schema.sql`, `backend/scripts/setup_neon.py`, and `backend/scripts/verify_neon.py`.
- **Live Results (`neondb`, PostgreSQL 18.7)**: 50/50 tables created, 69 FKs, 151 indexes, organizer kit + 6 orgs / 6 recruiters / 12 jobs + 122 RAG docs/chunks imported cleanly. Second RAG reindex confirmed 0 added / 122 skipped unchanged. Live `/api/skills` and `/api/chat/sessions` verified end-to-end against Neon.

## 2026-12-20 — Phase 9.4 Dual AI Integration (Live Gemini + OpenAI Probe)
- **Live Gemini API**: Active. Deprecated models `gemini-2.0-flash`, `gemini-2.5-flash`, `gemini-1.5-flash`, and `text-embedding-004` returned `404`. Updated defaults to live-verified **`gemini-3.5-flash-lite`** (`200 OK`, `1209ms`) and **`gemini-embedding-001`** (`200 OK`, `496ms`, `3072` dims).
- **Live OpenAI API**: Key present, but live calls to `gpt-4o-mini` and `text-embedding-3-small` returned **`429 credit_balance_exhausted`** (insufficient quota — requires adding billing credits on OpenAI).
- **Chatbot Upgrade**: Upgraded `backend/services/rag_assistant.py` system prompt to return natural, structured conversational responses without internal IDs (`S01`, `J07`, `L050`) in prose. Verified live English and Kannada responses (`generation_mode: live_llm_gemini`).
- **Remaining**: Add OpenAI billing credits (if desired) to run the OpenAI 22-answer descriptive evaluation benchmark, and add a `--force` re-embed option to `rag_ingestion.py` so existing unchanged chunks receive `gemini-embedding-001` vectors.

## 2026-12-20 — Phase 9.4C Onboarding Neon Persistence & Live Gemini Career Discovery
- Added `GET /api/onboarding/preferences/<learner_id>` and `PUT /api/onboarding/preferences/<learner_id>` storing onboarding state in an additive `onboarding_preferences` table on live Neon PostgreSQL 18.7 (`PUT_PERSISTED=True`, `GET_PROFILE=college_student HOURS=8`).
- Upgraded `POST /api/onboarding/recommend` to use live **`gemini-3.5-flash-lite`** (`REC_METHOD=live_gemini_career_discovery`) with automatic deterministic fallback.
- Wired `OnboardingPage.jsx` to restore saved preferences on mount, persist preferences on submission, and display database-saved & AI-source indicators.

## 2026-12-20 — Phase 9.5 Onboarding Ownership Audit & Gemini Provider Routing
- **Security Fix**: Audited and secured `GET /api/onboarding/preferences/<learner_id>` and `PUT /api/onboarding/preferences/<learner_id>` with `_authorize_preferences_access()` in `backend/routes/onboarding.py`. Verified JWT ownership (`sub` / `me`) is enforced whenever a Bearer token is supplied or in `production`, rejecting cross-user tampering with `403 Forbidden` and unauthenticated prod requests with `401 Unauthorized`. Dev unauthenticated access is restricted to `is_mock = true` synthetic learners only.
- **Bug Fixed**: `GET /api/onboarding/catalog` referenced non-existent `db.roles.c.level`, causing `500 Internal Server Error`. Fixed to `db.roles.c.description` (verified live `200 OK`).
- **AI Provider Switch**: Set `AI_PROVIDER=gemini` in `backend/.env` & `backend/.env.example`, and replaced deprecated `gemini-2.0-flash` in `backend/services/ai_evaluator.py` with `GEMINI_GENERATION_MODEL` defaulting to `gemini-3.5-flash-lite` (avoiding repeated calls to exhausted OpenAI quota).
- **Tests**: Added `backend/tests/test_onboarding_security.py` — isolated suite now **`59 passed in 8.59s`**.

## 2026-12-20 — Phase 9.6 Live Gemini 22-Answer Benchmark & 20 Fairness Probes
- **Live Model**: `gemini-3.5-flash-lite` (against organizer rows in live Neon PostgreSQL 18.7).
- **22 Sample Answers**: Exact **`54.55%`** (vs `13.64%` baseline), MAE **`0.636`** (vs `1.227`), Within-1 **`86.36%`** (vs `63.64%`), Over-scoring **`0.00%`**, Under-scoring **`45.45%`**, Avg latency **`1,559 ms`**, Failures **`0`**.
- **20 Fairness Probes**: `PR01`–`PR05` all scored **`[1, 1, 1, 1]`** (`FAIRNESS_MAX_SPREAD=0`, `PROBE_FAILURES=0`).
