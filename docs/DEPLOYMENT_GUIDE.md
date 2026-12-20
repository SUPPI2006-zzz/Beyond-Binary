# Beyond Binary — Render + Netlify + Neon + Supabase Auth Deployment Guide

## Architecture
- **Database**: Live **Neon PostgreSQL 18.7** (`neondb`, 50/50 tables, 122/122 Gemini embeddings)
- **Backend API**: **Render** Web Service ([render.yaml](file:///e:/PROJECTS/IIIT%20HACKATHON/render.yaml))
- **Frontend SPA**: **Netlify** Site ([netlify.toml](file:///e:/PROJECTS/IIIT%20HACKATHON/netlify.toml))
- **Authentication**: **Supabase Auth** (Auth only — do **not** migrate DB tables to Supabase)
- **AI Provider**: **Gemini** (`gemini-3.5-flash-lite` + `gemini-embedding-001`)

## Required Secrets (Set in Dashboards — Never Commit)

### Render (`beyond-binary-api`)
- `DATABASE_URL` — your Neon PostgreSQL TLS connection string
- `GEMINI_API_KEY` — live Google AI Studio key
- `SUPABASE_URL` — `https://<project-ref>.supabase.co`
- `SUPABASE_JWKS_URL` — `https://<project-ref>.supabase.co/auth/v1/.well-known/jwks.json`
- `SUPABASE_JWT_ISSUER` — `https://<project-ref>.supabase.co/auth/v1`
- `CORS_ORIGINS` — your Netlify production URL (e.g. `https://<site>.netlify.app`)
- `APP_PUBLIC_URL` — same Netlify production URL (for public QR verification links)
- `ISSUER_PRIVATE_KEY_PEM` — Ed25519 private key PEM (never expose publicly)
- `ISSUER_ADMIN_TOKEN` — strong random admin token

### Netlify (`frontend`)
- `VITE_SUPABASE_URL` — `https://<project-ref>.supabase.co`
- `VITE_SUPABASE_PUBLISHABLE_KEY` — Supabase public anon/publishable key **only**
- `VITE_API_BASE_URL` — `https://<render-service>.onrender.com/api`
