# Beyond Binary 2.0 — Benchmark & Fairness Evaluation Methodology

## 1. Performance Benchmarks (`backend/scripts/benchmark_v2.py`)
- **Environment**: Isolated per-run temporary SQLite database seeded identically via `seed()`, `seed_recruitment()`, and `seed_v2_demo()`.
- **Sample Size**: `n = 20` timed iterations per algorithm/service after initialization.
- **Metrics Reported**: Exact measured `median` and `p95` wall-clock latency in milliseconds (`time.perf_counter()`).
- **Measured Results (Phase 5.5/5.5B)**:
  - `build_proof_graph (DAG + DFS + Topo + Freshness)`: `median=4.301ms`, `p95=5.036ms`
  - `simulate_career_readiness (8 roles + Greedy Scheduler)`: `median=2.733ms`, `p95=4.216ms`
  - `prioritize_freshness_queue (Min-Heap)`: `median=0.009ms`, `p95=0.016ms`
  - `retrieve_chunks (TF-IDF Lexical RAG Top-5)`: `median=13.417ms`, `p95=14.586ms`
  - `build_and_verify_portable_bundle (SHA-256 + Ed25519)`: `median=5.639ms`, `p95=6.568ms`
  - `games_engine (Min-Heap Prioritization + Static Eval)`: `median=0.007ms`, `p95=0.013ms`

## 2. Fairness Evaluation Lab (`backend/services/fairness_eval_lab.py`, `GET /api/innovations/fairness-eval-lab`)
- **Datasets**: Synthetic fictional probes (never production learner records).
- **Dimensions Evaluated**:
  1. Resume extraction precision & recall (`extract_skills_from_text`).
  2. Equivalent-answer scoring across English (`en`), Kannada (`kn`), and Hindi (`hi`).
  3. Multilingual score spread check (`max - min`).
  4. Rasch 1PL IRT ability convergence (`update_rasch_irt`).
  5. Accessibility accommodation equivalence (`0.0` penalty for extended-time/screen-reader modes).
  6. Human-AI reviewer calibration agreement baseline.
  7. RAG grounding citation enforcement.
  8. Strict exclusion of `xp`, streaks, and community posts from recruitment matching.
- **Limitations**: Evaluates deterministic fallback and in-process algorithms; live external LLM variance and external HireUp benchmarks are not claimed without identical comparative test harnesses.


## Phase 6.5C Measured Micro-Benchmarks (`backend/scripts/benchmark_v2.py`, n=20)
- `build_proof_graph` (DAG + DFS + Topo + Freshness): median `4.225ms`, p95 `9.71ms`
- `simulate_career_readiness` (8 roles + Greedy Scheduler): median `2.775ms`, p95 `3.435ms`
- `prioritize_freshness_queue` (Min-Heap): median `0.009ms`, p95 `0.018ms`
- `retrieve_chunks` (TF-IDF Lexical RAG Top-5): median `13.63ms`, p95 `14.777ms`
- `build_and_verify_portable_bundle` (SHA-256 + Ed25519): median `6.374ms`, p95 `7.313ms`
- `games_engine` (Min-Heap Prioritization + Static Eval): median `0.018ms`, p95 `0.026ms`


## Phase 6.5D Baseline Benchmark Note
- `backend/scripts/benchmark_v2.py` (n=20) re-verified cleanly alongside final regression suites; see `FINAL_INTERNAL_READINESS_REPORT.md` for production bundle baselines.
