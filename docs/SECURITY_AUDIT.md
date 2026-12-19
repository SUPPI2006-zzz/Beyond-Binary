# Security Audit & Hardening (Phase 9)

## Controls Implemented
- **Production fail-closed DB**: Missing `DATABASE_URL` with `BEYOND_BINARY_ENV=production` raises `RuntimeError` rather than falling back to SQLite.
- **SQL injection**: All queries use SQLAlchemy Core parameterized statements.
- **JWT & RBAC**: `PyJWT` signature, algorithm allowlist, `iss`, `aud`, `exp`, `sub`, server-managed role, suspension check, and `aal2` MFA enforcement.
- **Security headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, strict API `Content-Security-Policy`, and `HSTS` in production.
- **Frontend CSP note**: `frontend/index.html` contains a small inline pre-paint theme script; production hosting CSP should allow its SHA-256 hash or a nonce.
- **Secret isolation**: `.gitignore` excludes `.env*`, `*.pem`, `*.key`, `*.sqlite*`, and `data/original/*`. Zero secrets or service-role keys are placed in `VITE_*`.
- **Rate limiting**: Flask-Limiter configured per blueprint (`30/min` resumes & chat, `40/min` admin/auth, `60/min` assessments/roadmaps/credentials/recruitment, `120/min` default). Multi-worker production requires a shared store (`RATELIMIT_STORAGE_URI=redis://...`).
- **Prompt injection**: Untrusted user/retrieved text is delimited and read-only guardrails refuse answer-key/secret extraction and unauthorized mutations.
