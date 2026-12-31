# Beyond Binary 2.0 — External Integration Checklist (Phase 8 Readiness)

All external dependencies have deterministic local fallbacks that are clearly labeled in API responses and UI. No secrets or private keys are committed to the repository.

| # | Dependency | Current Status | Required Software / Credentials | Configuration & Verification | Known Limitations |
|---|---|---|---|---|---|
| 1 | **Gemini & OpenAI LLMs** | Fallback (`deterministic_grounded`) | `GEMINI_API_KEY` or `OPENAI_API_KEY`, `AI_PROVIDER` | Set env var; verify `GET /api/chat/status` reports `configured: true` | Offline mode uses grounded templates instead of generative synthesis |
| 2 | **Embedding Providers** | Fallback (`lexical_tfidf_fallback`) | `GEMINI_EMBEDDING_MODEL` / `OPENAI_EMBEDDING_MODEL` + API key | Set env var; run `backend/scripts/ingest_rag.py` and check `retrieval_mode` | Dense vector cosine skipped when API key is unset |
| 3 | **Neon PostgreSQL** | Compatible (`DATABASE_URL` SQLAlchemy) | `DATABASE_URL=postgresql://...`, `psycopg2-binary` | Run `backend/scripts/setup_neon.py` and `apply_migrations(engine)` | Local tests run on isolated SQLite files |
| 4 | **Tesseract OCR** | Capability-detected (`GET /api/resumes/ocr-capabilities`) | `tesseract` binary + `pytesseract` / `pdf2image` | Install Tesseract on host PATH; upload scanned image resume | Scanned image OCR degrades gracefully with manual edit/retry when binary is absent |
| 5 | **GitHub OAuth & Live API** | Local manifest + SSRF-safe URL check | `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, optional `GITHUB_TOKEN` | Configure OAuth callback & token; verify `/api/claims/verify/github` | Private repos & live contributor graphs require authorized token |
| 6 | **External Certificate Verification** | Ed25519 + human review queue | Third-party issuer APIs (Credly / Coursera / AWS) | Configure issuer webhook/API adapter; verify status transitions | Unverified external links remain `pending` / `unverifiable` until reviewed |
| 7 | **Isolated Code Execution** | Static AST/SQL analysis (`static_analysis`) | Ephemeral Docker / Firecracker runner (`SANDBOX_RUNNER_URL`) | Provision isolated container runner with CPU/mem/net limits; never run on host | Live stdout/stderr execution disabled until sandbox runner is attached |
| 8 | **Email & Push Notifications** | In-app notifications + HMAC webhook preview/logs | `SMTP_HOST`/`SMTP_USER`/`SMTP_PASS`, `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY` | Configure SMTP/VAPID env vars; test `POST /api/recruiters/<id>/webhooks/test` | Local mode logs signed payloads without external network delivery |
| 9 | **Android SDK** | TWA project config prepared | Android SDK Platform 34+, `sdkmanager` | Install Android SDK; open `android-twa/` wrapper | Not built into APK inside web sandbox |
| 10 | **JDK** | Required for TWA Gradle build | OpenJDK 17+ (`JAVA_HOME`) | Install JDK 17 and verify `java -version` | Required only for Android APK packaging |
| 11 | **Android Signing** | Config template only | Release `.jks` keystore + Play Console credentials | Generate upload keystore (`keytool`) outside repo; sign release AAB/APK | Never commit `.jks` or keystore passwords |
