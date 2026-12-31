# Beyond Binary 2.0 — Testing & Verification Strategy

## 1. Test Pyramid & Frameworks
- **Backend Unit & Integration Tests (`pytest`)**: Isolated per-module temporary SQLite databases initialized via `create_app("sqlite:///...")` + `seed()` + `seed_recruitment()`.
- **Frontend Component & Route Tests (`vitest` + `@testing-library/react` + `jsdom`)**: Verifies rendering, role-guard synchronization, accessibility roles, guardrails, Claim-to-Evidence dashboard, and API interactions with mocked `fetch`.
- **Static Quality & Build Gates**:
  - Frontend ESLint (`npm run lint`) — must report **0 errors**.
  - Production Bundle Build (`npm run build`) — verifies Vite/Rollup tree-shaking, code splitting, and zero broken imports.
- **End-to-End Smoke & Claim Workflow Tests (`playwright`)**: `frontend/e2e/smoke.spec.mjs` + `frontend/e2e/phase1_claims.spec.mjs` against running local Flask (isolated SQLite copy) + Vite dev server, plus Desktop (`1366x860`, `1280x800`), Tablet (`1024x768`, `768x1024`), and Mobile (`390x844`) responsive audits across 12 routes.
- **Measured Performance Benchmarks (`backend/scripts/benchmark_v2.py`)**: Real in-process timing (`n=20` iterations, median & p95 ms) — zero fabricated statistics.

---

## 2. Mandatory Invariant & Guardrail Test Matrix

| Invariant / Security Rule | Test File / Target | Verification Assertion |
|---|---|---|
| Schema & PS3 Seed Counts (26 checks) | `backend/tests/test_foundation.py` | Table parity + exact organizer counts + FK rollback on bad import. |
| Resume Claim ≠ Verified Skill + Duplicate Collapse & Manual Retry | `backend/tests/test_resumes.py`, `test_phase1_claims_hardening.py` | Resume/OCR/GitHub/Portfolio/Cert uploads/corrections stay `resume_claimed`/`pending` (never auto-verified). |
| SSRF, Upload Magic/Executable & Consent Security | `backend/tests/test_phase1_claims_hardening.py` | Private IPs (`127.0.0.1`, `169.254.169.254`), `MZ` payloads, corrupted images, live GitHub fetches without `external_consent_granted`, and prompt-injection patterns rejected/neutralized. |
| Adaptive Hidden Keys, Variants & Static Multi-Lang Eval | `backend/tests/test_assessments.py`, `test_beyond_binary_v2.py`, `test_phase2_assessments_integrity.py` | `answer_key`, `expected_evidence`, and `rubric` never returned to client; `variant_seed` reproducible; deterministic MCQ/MSQ/numerical grading; host code execution blocked (`arbitrary_execution_blocked: True`); Evidence Receipts verify via SHA-256. |
| Reviewer Calibration, Discrepancy & Adjudication RBAC | `backend/tests/test_beyond_binary_v2.py`, `test_phase2_assessments_integrity.py` | Non-admin submissions rejected (`403`); discrepancies detected (`spread >= 2`), inter-rater agreement computed, and adjudications persisted cleanly. |
| Integrity Telemetry Consent & Non-Punitive Rules | `backend/tests/test_beyond_binary_v2.py`, `test_phase2_assessments_integrity.py` | `focus_loss`/`tab_switch` skipped without explicit consent; 90d configurable retention; proficiency scores unaffected. |
| Ed25519 Signature & Tamper Rejection | `backend/tests/test_credentials.py`, `test_beyond_binary_v2.py` | 1-char payload mutation fails `POST /api/verify` and `POST /api/innovations/portable-bundle/verify`. |
| Engagement XP Isolation & Opt-Out | `backend/tests/test_beyond_binary_v2.py`, `test_phase3_learning_interviews.py` | Earning XP/streaks/badges/posts yields zero credential eligibility or skill level change; disabling social features blocks public posting & leaderboard opt-in. |
| 13 Learning Tracks, Virtual Labs & Adaptive Planner | `backend/tests/test_phase3_learning_interviews.py`, `frontend/src/test/phase3_learning_ui.test.jsx`, `frontend/e2e/phase3_learning.spec.mjs` | All 13 `LEARNING_PATHS` covered across 3 levels; static/simulated labs never execute host code (`host_code_executed: False`); draft/reset/retry & spaced revision persist cleanly. |
| **Phase 5 Recruitment & Placement Ecosystem** | `backend/tests/test_phase5_recruitment_placement.py`, `frontend/src/test/phase5_recruitment_ui.test.jsx`, `frontend/e2e/phase5_recruitment.spec.mjs` | Blind API masking (`CAND-Lxxx`), bulk pipeline, audited ranking override, 409 schedule conflict & `.ics` download, private recruiter notes hidden from learners, offer draft->extended->accepted lifecycle, cross-institution `403`, and consent-gated CSV export. |
| Placement Consent Guardrail | `backend/tests/test_beyond_binary_v2.py` | Nominating non-consenting student returns `403 Forbidden`; excluded from cohort records. |
| Production Auth, MFA `aal2`, Cross-Account IDOR & Cross-Org Isolation | `backend/tests/test_auth_admin.py`, `test_onboarding_security.py`, `test_v2_security_rbac.py`, `test_phase1_claims_hardening.py`, `test_phase2_assessments_integrity.py` | Unauthenticated/expired requests blocked (`401`); cross-account learner claims/defences/assessments/schedules/resumes/exports and cross-org recruiter mutations denied (`403`). |
| Frontend Server-Role Sync, Claim Hub & Assessment/Calibration UI | `frontend/src/test/phase0_security.test.jsx`, `phase1_claims_ui.test.jsx`, `phase2_assessments_ui.test.jsx` | LocalStorage role tampering ignored; Claim Hub Priority Queue, Assessment Accessibility/Playground, and Admin Calibration UI render with zero `act(...)` warnings. |

---

## 3. Verified Results Through Phase 5.5B (Measured After Final Edits)
- **Backend (`pytest backend/tests -v -rs`)**: **99 passed, 0 failed, 0 skipped**, including `test_phase5_5b_closure.py` (`3`), `test_phase5_5_expansion.py` (`2`), `test_phase5_recruitment_placement.py` (`4`), `test_phase4_innovations.py` (`7`), `test_phase3_learning_interviews.py` (`6`), `test_phase2_assessments_integrity.py` (`4`), `test_phase1_claims_hardening.py` (`5`), `test_v2_security_rbac.py` (`3`), and all 9 existing suites (`65`).
- **Frontend ESLint (`npm run lint`)**: **0 errors, 0 warnings**.
- **Frontend Vitest (`npm test`)**: **11 test files passed (11), 31 passed, 0 failed, 0 skipped**, **0 React `act(...)` warnings** (`foundation` 5, `stage8b` 2, `v2_pages` 5, `phase0_security` 2, `phase1_claims_ui` 2, `phase2_assessments_ui` 2, `phase3_learning_ui` 3, `phase4_innovations_ui` 3, `phase5_recruitment_ui` 3, `phase5_5_expansion_ui` 2, `phase5_5b_closure_ui` 2).
- **Frontend Production Build (`npm run build`)**: **Succeeded** (`20.88s`; `GamesPage` `15.06 kB`, `VerifyPage` `7.88 kB`, `PrivacyPage` `8.30 kB`, `RecruiterPage` `28.68 kB`, `LearnerPage` `26.70 kB`, `PlacementPage` `9.25 kB`, `index` `111.99 kB` / `33.35 kB` gzipped).
- **Playwright E2E (`npx playwright test --timeout=60000 --workers=1`)**: **7 passed, 0 failed, 0 skipped** (`1.4m`), covering `smoke.spec.mjs`, `phase1_claims.spec.mjs`, `phase2_assessments.spec.mjs`, `phase3_learning.spec.mjs`, `phase4_innovations.spec.mjs`, `phase5_recruitment.spec.mjs`, and `phase5_5_expansion.spec.mjs`.
- **Competitive Benchmarks (`backend/scripts/benchmark_v2.py`, `n=20`)**:
  - `build_proof_graph (DAG + DFS + Topo + Freshness)`: `median=4.301ms`, `p95=5.036ms`
  - `simulate_career_readiness (8 roles + Greedy Scheduler)`: `median=2.733ms`, `p95=4.216ms`
  - `prioritize_freshness_queue (Min-Heap)`: `median=0.009ms`, `p95=0.016ms`
  - `retrieve_chunks (TF-IDF Lexical RAG Top-5)`: `median=13.417ms`, `p95=14.586ms`
  - `build_and_verify_portable_bundle (SHA-256 + Ed25519)`: `median=5.639ms`, `p95=6.568ms`
  - `games_engine (Min-Heap Prioritization + Static Eval)`: `median=0.007ms`, `p95=0.013ms`
- **Responsive Viewport Verification (`1366px`, `1280px`, `1024px`, `768px`, `390px`)**: **0 horizontal overflow (`overflowX: 0`)** across desktop, tablet, and mobile viewports, Dark & Light modes, with `#skill-universe` untouched across Phases 0–5.5.

---

## 4. CI/CD Gate Policy (`.github/workflows/deploy.yml`)
Every push and pull request to `main` runs without error-swallowing (`|| echo` removed):
1. `python -m pytest backend/tests/ -v`
2. `npm run lint`
3. `npm test`
4. `npm run build`
