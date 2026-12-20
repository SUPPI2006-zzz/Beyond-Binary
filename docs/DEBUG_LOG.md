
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
