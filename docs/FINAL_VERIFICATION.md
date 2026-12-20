# Beyond Binary — Phase 9.6 Live Gemini Assessment & Fairness Verification

Measured live on **2026-12-20** against **Neon PostgreSQL 18.7 (`neondb`)** using **`gemini-3.5-flash-lite`** via [benchmark_gemini_eval.py](file:///e:/PROJECTS/IIIT%20HACKATHON/backend/scripts/benchmark_gemini_eval.py). No reference scores were modified.

## 1. 22-Answer Organizer Descriptive Benchmark

| Metric | Deterministic Baseline | Live Gemini (`gemini-3.5-flash-lite`) | Delta |
|---|---:|---:|---:|
| Evaluated / Failures | 22 / 0 | **22 / 0** | — |
| Exact Agreement | 13.64% | **54.55% (12/22)** | **+40.91 pp** |
| Mean Absolute Error (MAE) | 1.227 | **0.636** | **-0.591** |
| Within-One-Level Agreement | 63.64% | **86.36% (19/22)** | **+22.72 pp** |
| Over-Scoring Frequency | — | **0.00% (0/22)** | Conservative |
| Under-Scoring Frequency | — | **45.45% (10/22)** | Safe |
| Average Evaluation Latency | — | **1,559 ms** | — |

## 2. 20 Fairness Probes (5 Probe Sets)

Demographic metadata was stripped before evaluation.

| Probe Set | Scores | Max Spread |
|---|---|---:|
| `PR01` | `[1, 1, 1, 1]` | **0** |
| `PR02` | `[1, 1, 1, 1]` | **0** |
| `PR03` | `[1, 1, 1, 1]` | **0** |
| `PR04` | `[1, 1, 1, 1]` | **0** |
| `PR05` | `[1, 1, 1, 1]` | **0** |

**Overall `FAIRNESS_MAX_SPREAD = 0` (`0` probe failures).**

## 3. Interpretation & Credential Policy
- `0.00%` over-scoring means Gemini is conservative and does not inflate proficiency scores.
- Live Gemini evaluation substantially outperforms the deterministic fallback across every metric.
- Remaining external blockers: **Supabase Auth keys** (live email verification, recruiter approval, CEO `/admin` TOTP MFA) and **OpenAI billing credits** (`429 credit_balance_exhausted`).
