# Beyond Binary 2.0 — Progressive Web App, Offline Sync, Low-Bandwidth & Android Distribution

## 1. Progressive Web App (PWA)
- **Manifest**: [manifest.webmanifest](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/public/manifest.webmanifest) configures standalone display, Arctic Intelligence theme color (`#4F46E5`), background (`#0F172A`), and maskable SVG icon ([icon.svg](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/public/icons/icon.svg)).
- **Service Worker**: [sw.js](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/public/sw.js) (registered in production via [main.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/main.jsx)) caches the application shell and static `/api/skills` + `/api/roles` catalog responses with stale-network fallback.

## 2. Low-Bandwidth Mode & Offline-Aware Operations
- **Context**: [LowBandwidthContext.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/context/LowBandwidthContext.jsx) persists `bb_low_bandwidth`, `bb_dyslexia_mode`, and `bb_high_contrast` in `localStorage` and monitors browser `online`/`offline` events.
- **Low-Bandwidth Toggle**: Available directly in the top header (`Std Net` / `Lite Net`) and on `/privacy`. When active, [GlobalAnimatedBackground.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/components/GlobalAnimatedBackground.jsx) skips the continuous Canvas loop and [tokens.css](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/styles/tokens.css) suppresses heavy visuals and animations.
- **Offline Draft Queue**: When offline, [AssessmentPage.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/pages/AssessmentPage.jsx) queues assessment drafts into `bb_offline_queue_v2` via `enqueueOfflineAction` and displays the queued count in the `AppShell` header.

## 3. Optional Android Distribution (TWA)
- A Trusted Web Activity (TWA) asset links template is provided at [assetlinks.json](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/public/.well-known/assetlinks.json).
- To package as an Android App Bundle (`.aab`) via Bubblewrap:
  1. Deploy the production HTTPS frontend (with `/manifest.webmanifest` and `/.well-known/assetlinks.json`).
  2. Replace `package_name` and `sha256_cert_fingerprints` in `assetlinks.json` with your Play App Signing key fingerprint.
  3. Run `npx @bubblewrap/cli init --manifest https://<your-domain>/manifest.webmanifest` and `npx @bubblewrap/cli build`.
