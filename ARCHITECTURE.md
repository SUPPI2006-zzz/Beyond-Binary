# Beyond Binary 2.0 — System Architecture

## 1. High-Level Architecture
Beyond Binary 2.0 is a modular, privacy-first, evidence-backed skill verification and recruitment platform built with:
- **Backend**: Flask 3.1 application factory ([backend/app.py](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/backend/app.py)) with 17 registered blueprints, `Flask-Limiter` per-blueprint rate limiting, strict security headers, server-side RBAC/ownership middleware ([backend/middleware/auth.py](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/backend/middleware/auth.py)), and portable SQLAlchemy Core persistence ([backend/models/schema.py](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/backend/models/schema.py)).
- **Database**: 80 relational tables portable across SQLite (development/testing) and Neon PostgreSQL (production, failing closed when `DATABASE_URL` is absent in production).
- **Frontend**: React 19 + Vite 6 + Tailwind CSS 4 SPA ([frontend/src/App.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/App.jsx)) using the **Arctic Intelligence** token palette ([tokens.css](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/styles/tokens.css)), Light/Dark themes, 3 motion modes (`immersive`, `balanced`, `lite`), Low-Bandwidth mode, PWA manifest + Service Worker, dynamic code splitting for WebGL/3D routes, and Interactive Skill Games Studio ([GamesPage.jsx](file:///e:/PROJECTS/HACKATHONS/IIIT%20HACKATHON/frontend/src/pages/GamesPage.jsx)).

---

## 2. End-to-End Claim-to-Evidence-to-Employment Data Flow

```text
[1. Claims & Artifacts (Hardened in Phase 1)]
  Resume (PDF/DOCX/TXT/Image OCR + Manual Correction)
  + SSRF-Safe Consent-Gated GitHub Manifest/API + Multi-Project Portfolio
  + Certificate Upload/Metadata (Expiry & Duplicate Checked; Never Auto-Verified)
  + Evidence-Anchored Multilingual AI Project Defence (Follow-up & History)
        │ (marked resume_claimed / artifact_corroborated — NEVER auto-verified)
        ▼
[2. Practical Evaluation & Interviews]
  Adaptive Assessments (EN/KN, Role Sim, Coding AST) + Multilingual Interviews (EN/KN/HI)
  + Accessibility Accommodations (Time Multiplier, Dyslexia, Screen-Reader)
        │ (rubric-evaluated; integrity flags & human reviews separated from AI reports)
        ▼
[3. Immutable Evidence & Proof Graph]
  SHA-256 Evidence Receipts (RCP-*) + SkillKnowledgeGraph DAG (DFS + Kahn Topo Sort)
  + Proof Freshness Engine (Half-Life Decay + Min-Heap Priority Queue)
        │ (confirmed >= 2 assessments, conf >= 0.65, no unresolved flags)
        ▼
[4. Cryptographic Credentials & Portable Proof]
  Ed25519 Signed Digital Skill Passports (CRED-*) + QR Verification + Portable Proof Bundle
        │
        ├──▶ [5a. Blind-Safe Recruitment] Inverted Index + Weighted Compatibility + Pools + Pipeline + Offers
        ├──▶ [5b. Consent-Gated Placement] Cohort Heatmap + Campus Drives + Nominations
        └──▶ [5c. Binary Evidence Copilot] Hybrid RAG (TF-IDF + Cosine) over Public Docs & Phase 1+ Context
```

---

## 3. Data Structures & Algorithms Inventory (Phases 0–5 Verified Locations & Complexities)

| Algorithm / Data Structure | Code Location(s) | Functional Use Case | Time / Space Complexity |
|---|---|---|---|
| **Hash Maps & Sets** | `backend/algorithms/skill_extractor.py`, `backend/services/claim_verifier.py` | $O(1)$ taxonomy synonym/alias normalization, duplicate resume skill collapse, and duplicate learner certificate detection (`seen_by_cred`, `seen_by_digest`) | $O(1)$ avg lookup per term/artifact |
| **Directed Graph + Adjacency Lists** | `backend/algorithms/knowledge_graph.py`, `proof_graph.py`, `claim_verifier.py` | Prerequisite DAG modeling & unified `RESUME / ART -> SKILL -> RCP / CRED -> ROLE` provenance chains | $O(V + E)$ construction |
| **DFS Traversal, BFS Neighborhood & Cycle Detection** | `backend/algorithms/knowledge_graph.py`, `proof_graph.py` (`_dfs_provenance_chain`, `_bfs_neighborhood`), `claim_verifier.py` | 3-color cycle detection on prerequisites, iterative DFS provenance tracing & BFS 2-hop node neighborhood inspection in Proof Graph 2.0 | $O(V + E)$ traversal |
| **Kahn's Topological Sort (Min-Heap)** | `backend/algorithms/knowledge_graph.py`, `adaptive_engine.py` (`compute_topological_skill_order`), `proof_graph.py`, `readiness_simulator.py` | Deterministic prerequisite-first assessment sequencing & unlock order | $O((V + E)\log V)$ |
| **Priority Queue (Min-Heap `heapq`)** | `backend/algorithms/adaptive_engine.py`, `proof_freshness.py`, `claim_verifier.py`, `routes/journey.py`, `services/learning_catalog.py` | Personalized next-question selection, outstanding verification/freshness queues & adaptive weekly planner task prioritization | $O(\log n)$ push/pop |
| **Inverted Index** | `backend/algorithms/candidate_search.py`, `claim_verifier.py`, `adaptive_engine.py` (`build_question_inverted_index`), `learning_catalog.py` (`LearningResourceIndex`) | O(1) lookup by `skill_id`, `artifact_type`, `domain`, and keyword tokens across artifacts, challenges & all 13 learning tracks | $O(1)$ bucket retrieval |
| **TF-IDF & Cosine Similarity** | `backend/services/rag_retrieval.py`, `claim_verifier.py`, `adaptive_engine.py` (`search_questions_tfidf`), `learning_catalog.py` (`LearningResourceIndex.search`) | Hybrid document/evidence retrieval & ranking artifacts/challenges/learning modules against roles & topic queries | $O(n \cdot m)$ |
| **Weighted Scoring Models** | `backend/algorithms/ats_engine.py`, `claim_verifier.py`, `ai_evaluator.py`, `job_matching.py` | Transparent multi-factor rubric scoring (`correctness` / `problem_solving` / `explanation`), 5-dimension interview rubrics & GitHub evidence weights | $O(k)$ |
| **Binary Search & Greedy Scheduling** | `backend/algorithms/adaptive_engine.py` (`select_by_binary_search`, `build_assessment_schedule`), `learning_catalog.py` (`select_difficulty_tier`, `build_adaptive_weekly_planner`), `roadmap_optimizer.py` | Difficulty tier matching ($O(\log n)$) & prerequisite-aware time-budget assessment/roadmap/weekly-planner scheduling ($O(n \log n)$ heuristic) | $O(\log n)$ / $O(n \log n)$ |
| **SHA-256 Digests, Ed25519 & Static AST/Lexical** | `backend/services/credential_service.py`, `evidence_receipts.py`, `backend/algorithms/coding_analyzer.py` | Immutable credential/receipt integrity & safe Python/SQL/JS/C/C++/Java inspection without execution | $O(n)$ digest / $O(\text{nodes})$ |

---

## 4. Security & Privacy Boundaries (Enforced in Phases 0 & 1)
1. **Fail-Closed Auth & Server-Managed RBAC**: `authenticate_request` validates JWT signatures and loads `role`, `learner_id`, `recruiter_id`, `org_id`, and `officer_id` from server-side tables; `localStorage` and `user_metadata` roles are never trusted (`SEC-01`–`SEC-03`).
2. **SSRF, External Consent & Upload Hardening (Phase 1)**:
   - `validate_safe_external_url` blocks non-HTTP(S) schemes, userinfo credentials, `localhost`, `.local`/`.internal`, loopback, RFC1918 private, and cloud-metadata IPs (`169.254.169.254`), with bounded `256 KB` fetches restricted to `api.github.com`.
   - Live GitHub API queries fail closed (`403`) unless `external_consent_granted=true`.
   - Document/image uploads validate size (`5 MB`), extensions, executable signatures (`MZ`, `ELF`, `<?php`, `<script`, shebang), image magic bytes, and neutralize prompt-injection directives (`sanitize_untrusted_text`) without executing uploaded artifacts or repository code.
3. **Claims Never Equal Verified Competence**: Self-reported resumes, uploaded/extracted certificates, GitHub popularity/commits alone, and `learner_engagement` (XP/streaks/posts) never promote a learner's verified proficiency level or Ed25519 credential eligibility.
4. **AI vs Human Review Separation**: AI-generated Project Defence reports (`ai_generated: true`) store human reviewer annotations (`human_review`) separately under `require_admin_or_issuer_token()`.


## Phase 6.5D Architecture Freeze
- Added `backend/models/migrations.py` (`apply_migrations` + `schema_migrations` table) for idempotent SQLite/PostgreSQL schema versioning.
- Functional API contracts, DSA modules, RAG retrieval, and 3D Solar System are frozen ahead of Phase 7 UI/UX transformation.


## Phase 7.5 UI & Motion Architecture
- Added `CommandPalette.jsx` (`Ctrl+K`), `ArcticMicrointeractions.jsx`, `DsaTraceVisualizer.jsx`, and `LabInstrumentPanel.jsx` while preserving all backend APIs, DSA modules, and the homepage 3D Solar System.
