# Beyond Binary 2.0 — PWA & Offline Architecture Guide

## 1. Progressive Web App (`frontend/public/`)
- **Manifest**: `frontend/public/manifest.webmanifest` (`display: "standalone"`, `display_override`, adaptive `icon.svg` + `icon-maskable.svg`, 4 app shortcuts `/journey`, `/assessment`, `/games`, `/passport`).
- **Service Worker**: `frontend/public/sw.js` (`beyond-binary-v6-shell`) with `SKIP_WAITING` update lifecycle, `/offline.html` navigation fallback, and strict API caching allowlist (`/api/skills`, `/api/roles`, `/api/journey/modules`, `/api/journey/games`, `/api/journey/experiments`, `/api/issuer/public-keys`).
- **Confidential Endpoints Never Cached**: `/api/assessments`, `/api/auth`, `/api/admin`, `/api/privacy`, `/api/recruiters`, `/api/placement`.

## 2. Supported vs. Unsupported Offline Operations
- **Supported Offline**: Reading saved lesson notes/worked examples (`OfflineLearningPanel`), drafting notes, queuing ordinary learning/practice submissions in `offlineStore.js` (IndexedDB + localStorage fallback) with `X-Idempotency-Key`, automatic replay on `online` with exponential backoff (`1s`..`30s`), conflict detection (`409`/`403`), account-scoped queue isolation (`accountId`), and browser-side WebCrypto Ed25519 signature verification (`ed25519Verify.js`, with explicit offline revocation caveat).
- **Blocked Offline (Security Guardrail)**: Credential revocation (`/revoke`), hiring offers (`/offer`), pipeline transitions (`/pipeline`), privacy deletion (`/delete-request`), sharing/consent changes (`/sharing`, `/consent`), adjudications (`/adjudicate`), and identity disclosure (`/disclose-identity`).

## 3. Experience Bandwidth Modes (`LowBandwidthContext.jsx`)
- **Full Mode**: All canvas ribbons, Skill Universe 3D, and charts.
- **Balanced Mode**: Reduced animation demand, auto-selected on `3g` connections.
- **Lite Mode**: Minimal background effects, zero continuous canvas loop, auto-selected on `saveData` or `2g`/`slow-2g` connections.
