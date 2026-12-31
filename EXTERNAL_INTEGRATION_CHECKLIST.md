# Beyond Binary 2.0 — External Integration Checklist (Phase 8 Readiness)

This document lists every capability that relies on external infrastructure, API keys, or third-party services outside the self-contained local sandbox. All local fallbacks are fully functional, deterministic, and clearly labeled in both API responses and UI.

| Capability | Current Local Behavior | External Requirement for Live Mode | Target Phase |
|---|---|---|---|
| **Isolated Multi-Language Code Execution** (Python, C, C++, Java, JS, SQL) | Deterministic static AST/syntax/complexity/SQL analysis (`execution_mode: "static_analysis"`) — never executes untrusted code on the host | Ephemeral Docker/Firecracker sandbox runner with CPU, memory, timeout, and network isolation (`SANDBOX_RUNNER_URL`) | Phase 8 |
| **Live LLM & Semantic Embeddings** | Deterministic TF-IDF + cosine + RRF lexical/structural fallback (`retrieval_mode: "lexical_tfidf_fallback"`, `generation_mode: "deterministic_grounded"`) | `GEMINI_API_KEY` or `OPENAI_API_KEY` in environment (never committed) | Phase 8 |
| **GitHub OAuth & Live Repo API** | Local repository manifest parser + GitHub URL validator + SSRF guard | `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, optional `GITHUB_TOKEN` | Phase 8 |
| **External Certificate Issuer Verification** | Ed25519 signature verification + duplicate/expiry/revocation checks + human reviewer queue | Third-party issuer verification APIs (Credly / Coursera / AWS) | Phase 8 |
| **Push Notifications & External Webhooks** | In-app notification center + HMAC-SHA256 signed webhook preview + persisted delivery/retry logs | Live VAPID keys (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`), SMTP/Slack webhook endpoints | Phase 8 |
| **Android APK Signing & Play Store Release** | Trusted Web Activity (TWA) project config + manifest + offline fallback | Android SDK / JDK keystore signing & Play Console release | Phase 8 |
