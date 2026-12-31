# Beyond Binary 2.0 — Performance Benchmark Report (Phase 6)

## 1. Production Bundle Measurements (`npm run build` / Vite 6.4.6)
- **Main Entry JS (`index-*.js`)**: `111.99 kB` (`33.35 kB` gzipped) — Three.js, Recharts, Motion, GSAP, and Supabase/Neon Auth are all split into separate lazy/vendor chunks.
- **Lazy Route Chunks**:
  - `GamesPage`: `15.06 kB` (`4.33 kB` gzipped)
  - `VerifyPage`: `7.88 kB` (`2.87 kB` gzipped)
  - `PrivacyPage`: `8.30 kB` (`2.91 kB` gzipped)
  - `PlacementPage`: `9.25 kB` (`2.67 kB` gzipped)
  - `PassportPage`: `15.20 kB` (`4.47 kB` gzipped)
  - `AssessmentPage`: `28.59 kB` (`8.12 kB` gzipped)
  - `RecruiterPage`: `28.68 kB` (`6.70 kB` gzipped)
- **Heavy Vendor Chunks (Loaded Only on Relevant Routes)**: `three-core` (`752.68 kB` / `192.93 kB` gzipped), `r3f-vendor` (`436.92 kB`), `charts-vendor` (`396.07 kB`), `auth-vendor` (`384.12 kB`).

## 2. Backend Algorithm & API Latencies (`backend/scripts/benchmark_v2.py`, `n=20`, Isolated SQLite)
- `build_proof_graph (DAG + DFS + Topo + Freshness)`: `median=4.301ms`, `p95=5.036ms`
- `simulate_career_readiness (8 roles + Greedy Scheduler)`: `median=2.733ms`, `p95=4.216ms`
- `prioritize_freshness_queue (Min-Heap)`: `median=0.009ms`, `p95=0.016ms`
- `retrieve_chunks (TF-IDF Lexical RAG Top-5)`: `median=13.417ms`, `p95=14.586ms`
- `build_and_verify_portable_bundle (SHA-256 + Ed25519)`: `median=5.639ms`, `p95=6.568ms`
- `games_engine (Min-Heap Prioritization + Static Eval)`: `median=0.007ms`, `p95=0.013ms`

## 3. Limitations & Honesty Notes
- Lighthouse/CrUX field scores are not fabricated; production bundle sizes and `benchmark_v2.py` latencies above are directly measured in this environment.
- Comparative HireUp runtime metrics are omitted because equivalent live production HireUp instrumentation is not available.
