# Beyond Binary — Vercel + Neon + Supabase Auth Deployment Guide

## Architecture
- **Database**: Live **Neon PostgreSQL 18.7** (`neondb`, 50/50 tables, 122/122 Gemini embeddings)
- **Hosting**: Import the repository root into Vercel. [vercel.json](../vercel.json) routes /api requests to Flask and serves the Vite frontend.
- **Authentication**: **Supabase Auth** (Auth only — do **not** migrate DB tables to Supabase)
- **AI Provider**: **Gemini** (`gemini-3.5-flash-lite` + `gemini-embedding-001`)

## Required Secrets (Set in Dashboards — Never Commit)

### Vercel backend environment
- `DATABASE_URL` — your Neon PostgreSQL TLS connection string
- `GEMINI_API_KEY` — live Google AI Studio key
- `SUPABASE_URL` — `https://<project-ref>.supabase.co`
- `SUPABASE_JWKS_URL` — `https://<project-ref>.supabase.co/auth/v1/.well-known/jwks.json`
- `SUPABASE_JWT_ISSUER` — `https://<project-ref>.supabase.co/auth/v1`
- `CORS_ORIGINS` — your frontend origin for cross-origin requests
- `APP_PUBLIC_URL` — your public frontend URL (for public QR verification links)
- `ISSUER_PRIVATE_KEY_PEM` — Ed25519 private key PEM (never expose publicly)
- `ISSUER_ADMIN_TOKEN` — strong random admin token

### Vercel frontend environment
- `VITE_SUPABASE_URL` — `https://<project-ref>.supabase.co`
- `VITE_SUPABASE_PUBLISHABLE_KEY` — Supabase public anon/publishable key **only**
- `VITE_API_BASE_URL` — leave empty for same-origin requests
