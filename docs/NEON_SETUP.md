# Beyond Binary — Live Neon PostgreSQL Setup (Phase 9.3B)

- **Database**: `neondb` (Neon Project `late-paper-50571608`, Branch `production` / `br-steep-bar-bix5e2s6`, Region Singapore)
- **PostgreSQL Version**: `PostgreSQL 18.7 (aarch64-unknown-linux-gnu)`
- **Schema Completeness**: **50 / 50** SQLAlchemy application tables (`0` missing), **69** foreign keys, **151** indexes
- **Connection Loader**: `backend/config.py` safely loads `backend/.env` (`DATABASE_URL`) via stdlib without overwriting process env vars or logging secrets; converts `postgres://` / `postgresql://` to `postgresql+psycopg://`.

## Scripts & SQL Files

- [neon_setup.sql](file:///e:/PROJECTS/IIIT%20HACKATHON/database/neon_setup.sql) — complete 50-table Neon PostgreSQL DDL (zero Supabase-only `auth.users` / `anon` / `authenticated` statements)
- [verify_neon_schema.sql](file:///e:/PROJECTS/IIIT%20HACKATHON/database/verify_neon_schema.sql) — read-only Neon SQL Editor verification script
- [setup_neon.py](file:///e:/PROJECTS/IIIT%20HACKATHON/backend/scripts/setup_neon.py) — idempotent transactional schema initializer (refuses SQLite fallback)
- [verify_neon.py](file:///e:/PROJECTS/IIIT%20HACKATHON/backend/scripts/verify_neon.py) — read-only live row count, FK, and index verifier

## Commands

```powershell
# 1. Initialize schema (idempotent, never drops data)
.venv\Scripts\python.exe backend/scripts/setup_neon.py

# 2. Seed organizer kit & fictional recruitment data (idempotent)
.venv\Scripts\python.exe -m backend.scripts.seed
.venv\Scripts\python.exe -m backend.scripts.seed_recruitment

# 3. Rebuild RAG document & chunk index (idempotent)
.venv\Scripts\python.exe -m backend.scripts.reindex_rag

# 4. Read-only live verification
.venv\Scripts\python.exe backend/scripts/verify_neon.py
```

## Verified Live Row Counts (`neondb`)

| Table | Rows |
|---|---:|
| `skills` | 32 |
| `skill_prerequisites` | 19 |
| `job_roles` | 8 |
| `job_requirements` | 44 |
| `learner_profiles` | 120 |
| `historical_attempts` | 1,680 |
| `assessment_questions` | 40 |
| `descriptive_prompts` | 3 |
| `sample_answers` | 22 |
| `learning_resources` | 60 |
| `recruiter_queries` | 6 |
| `fairness_probes` | 20 |
| `organizations` | 6 |
| `recruiter_profiles` | 6 |
| `job_postings` | 12 |
| `rag_documents` | 122 |
| `rag_chunks` | 122 |
| `digital_credentials` | 0 |

## Remaining External Work

- Configure final production auth provider keys & email confirmation / SMTP (Supabase Auth code remains preserved in place).
- Configure `GEMINI_API_KEY` or `OPENAI_API_KEY` to enable live AI generation and semantic embeddings (currently running honestly on `grounded_retrieval_fallback` / `lexical_tfidf_fallback`).
