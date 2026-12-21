# Beyond Binary - Skill Assessment & Digital Credentials Platform
URL:http://beyond-binary-six.vercel.app/assistant

✅ **Status**: READY FOR DEPLOYMENT

## Quick Start

### Local Development

```powershell
# Start both backend and frontend
.\start-local.ps1
```

Or manually:

```powershell
# Backend (Terminal 1)
.venv\Scripts\python.exe -m flask --app backend.app:create_app() run --port=5000

# Frontend (Terminal 2)
cd frontend
npm run dev
```

### Test Verification

Visit: http://localhost:5173/verify/CRED-83572d87e1127850

---

## Beyond Binary

CodeBharat 2026, team CB26-038. The first implementation milestone provides a Flask catalog, a portable relational schema and a transactional import of the official fictional PS3 dataset.

## Local setup

Run from the repository root with Python 3.11+ and the organizer-provided ps3_mock_kit.zip. The archive contains private assessment material and is distributed separately to teammates. On Windows PowerShell:

~~~powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
.venv/Scripts/python -m backend.scripts.seed --archive "C:/path/to/ps3_mock_kit.zip"
.venv/Scripts/python -m pytest -q backend/tests
.venv/Scripts/python -m flask --app backend.app:create_app run
~~~

On Unix use .venv/bin/python in place of .venv/Scripts/python. Check http://127.0.0.1:5000/api/health. Repeating the seed against identical inputs is safe. Schema creation also works without the kit; catalog lists will then be empty. Integration tests require the extracted kit.

Local data lives in database/beyond_binary.sqlite3. Configure the process environment using backend/.env.example as a reference. Only when connecting to Supabase PostgreSQL, install psycopg[binary] and set DATABASE_URL to the provider connection URL with TLS required. Keep credentials outside Git.

## Handoff

- [Application architecture and database inventory](docs/ARCHITECTURE.md)
- [Implemented and proposed REST contracts](docs/API_CONTRACT.md)
- [Resume intelligence, ATS scoring & fairness](docs/RESUME_INTELLIGENCE.md)
- [Adaptive multilingual AI assessment engine](docs/ASSESSMENT_ENGINE.md)
- [Skill gap analysis, career matching & roadmaps](docs/SKILL_GAP_AND_ROADMAP.md)
- [Digital skill passport & Ed25519 credentials](docs/DIGITAL_CREDENTIALS.md)
- [Recruitment intelligence, job matching & skill demand](docs/RECRUITMENT_INTELLIGENCE.md)
- [RAG pipeline & multilingual career assistant](docs/RAG_ARCHITECTURE.md)
- [Supabase PostgreSQL setup](docs/SUPABASE_SETUP.md)
- [Authentication, RBAC & MFA](docs/AUTHENTICATION.md)
- [CEO Control Panel & audit logs](docs/ADMIN_DASHBOARD.md)
- [Security audit & hardening](docs/SECURITY_AUDIT.md)
- [Final verification & readiness gate](docs/FINAL_VERIFICATION.md)
- [Scope, source reconciliation and import counts](docs/PROJECT_SCOPE.md)

The frontend directory reserves the requested layout for React and Vite. Frontend dependencies, model providers, credential signing and deployment belong to subsequent implementation milestones.

Team development disclosure: Codex assisted with the foundation schema, import, API, tests and documentation. Runtime dependencies are Flask, SQLAlchemy, Flask-Limiter, pypdf, python-docx, cryptography, qrcode and pillow. Tests use pytest. The source data is the CodeBharat PS3 synthetic mock kit.
