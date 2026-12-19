# Supabase PostgreSQL Setup (Phase 9)

Beyond Binary supports local SQLite for development/testing and **Supabase PostgreSQL** for production. Production **fails closed** (`RuntimeError`) if `DATABASE_URL` is absent.

## 1. Create a Separate Supabase Project
Do not reuse another project's database. Create a new project named `beyond-binary-cb26`.

## 2. Apply Migrations (in order)
Run the portable SQL files under `database/migrations/` in the Supabase SQL Editor or via `psql`:
1. `002_phase2_resume_intelligence.sql`
2. `003_phase3_assessments.sql`
3. `004_phase4_skill_gap_and_roadmap.sql`
4. `005_phase5_digital_credentials.sql`
5. `006_phase6_recruitment.sql`
6. `007_phase7_rag_and_chat.sql`
7. `008_phase9_auth_audit_admin.sql` (includes RLS enablement & least-privilege `REVOKE ALL` statements for `anon`/`authenticated`).

## 3. Seed & Index
```powershell
set DATABASE_URL=postgresql://postgres.<ref>:<password>@<host>:6543/postgres?sslmode=require
.venv\Scripts\python.exe -m backend.scripts.seed --archive "C:/path/to/ps3_mock_kit.zip"
.venv\Scripts\python.exe -m backend.scripts.seed_recruitment
.venv\Scripts\python.exe -m backend.scripts.reindex_rag
```

## 4. Permission Architecture
- Business tables are accessed exclusively through Flask + SQLAlchemy using a restricted runtime DB role.
- Supabase Data API access is revoked on `account_statuses`, `auth_events`, and `admin_audit_logs`, with Row Level Security enabled.
- Never place `DATABASE_URL`, service-role keys, AI API keys, or Ed25519 private keys in frontend `VITE_*` variables.

## 5. Current Environment Status
Live Supabase project credentials are **not yet configured** in this environment; migration/seed verification against live PostgreSQL remains pending external credentials.
