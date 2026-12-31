# Beyond Binary 2.0 — Gamified Learning & Experiment Labs Inventory

## 1. Educational Game Arcade (14 Interactive Games — `backend/services/games_engine.py`, `/games`)

> **Strict Evidence Isolation Guarantee**: Educational games award formative practice XP only (`does_not_affect_verified_skills: true`). They never promote verified skill levels, Skill Passport credentials, or recruitment rankings. Arbitrary learner code is never executed on the host (`host_code_executed: false`).

| # | Game ID | Title | Skill | Difficulty | Execution / Evaluation Mode |
|---|---|---|---|---|---|
| 1 | `GAME-DSA-RACE` | Algorithm Arena (DSA Complexity & Structure Matcher) | `S06` | Intermediate | Deterministic simulation |
| 2 | `GAME-GRAPH-EXPLORER` | Graph Explorer | `S06` | Intermediate | Deterministic graph path & cycle check |
| 3 | `GAME-SQL-SPRINT` | SQL Detective | `S05` | Intermediate | Static SQL parameterization & AST check |
| 4 | `GAME-BUG-HUNTER` | Debugging Escape Room | `S01` | Beginner | Static Python AST & edge-case check |
| 5 | `GAME-CYBER-DEFENSE` | Cyber Defence Simulator | `S10` | Advanced | Deterministic security triage |
| 6 | `GAME-LOGIC-CIRCUIT` | Circuit Builder (Logic Gate & Binary Puzzle) | `S01` | Beginner | Deterministic combinational logic |
| 7 | `GAME-FINANCE-DETECTIVE` | Finance Detective | `S18` | Intermediate | Deterministic ledger variance check |
| 8 | `GAME-DATA-QUEST` | Data Quest | `S13` | Beginner | Static Python AST & cleaning check |
| 9 | `GAME-UIUX-ARCHITECT` | UI/UX Architect | `S19` | Beginner | Deterministic WCAG/ARIA audit |
| 10 | `GAME-PM-SIMULATOR` | Project Manager Simulator | `S24` | Intermediate | Deterministic CPM scheduling |
| 11 | `GAME-AI-RAG-LAB` | AI and RAG Laboratory | `S14` | Advanced | Deterministic RAG/injection triage |
| 12 | `GAME-INTERVIEW-ARENA` | Interview Arena | `S20` | Intermediate | Deterministic STAR tradeoff check |
| 13 | `GAME-CAREER-MISSION` | Career Mission Simulator | `S07` | Beginner | Deterministic readiness mission |
| 14 | `GAME-ARCH-TRADEOFF` | Architecture Tradeoff Studio | `S08` | Advanced | Deterministic system design check |

Features: Min-Heap gap prioritization, difficulty filtering (`all`/`beginner`/`intermediate`/`advanced`), reproducible `variant_seed` option rotation, hints, persisted submission history (`GET /api/journey/games/history/<id>`), and retry/reset (`DELETE /api/journey/games/history/<id>`).

---

## 2. Interactive Experiment Laboratories (8 Mathematical Simulations — `backend/services/experiment_labs.py`)

| Lab ID | Title | Domain | Editable Parameters | Computed Outputs |
|---|---|---|---|---|
| `LAB-DIGITAL-LOGIC` | Digital Logic & Half-Adder Circuit Lab | Electronics | `a`, `b`, `cin`, `gate` | Sum, Carry, Cout, gate truth output |
| `LAB-PHYSICS-SPRING` | Physics Damped Spring-Mass Simulator | Physics | `mass_kg`, `spring_k`, `damping_c`, `x0_m` | $\omega_n$, $\zeta$, $T$, regime, 6-step trajectory |
| `LAB-CHEMISTRY-TITRATION` | Safe Virtual Acid-Base Titration Lab | Chemistry | `acid_molarity`, `acid_vol_ml`, `base_molarity`, `base_added_ml` | Equivalence mL, pH, indicator state |
| `LAB-ALGO-VIS` | Interactive Binary Search & Trace Lab | Algorithms | `array_csv`, `target` | Sorted array, found index, probe steps |
| `LAB-DB-QUERY` | Database Index & Query Cost Estimator | Databases | `row_count`, `selectivity_pct`, `has_btree_index` | `INDEX_SCAN`/`SEQ_SCAN`, page reads |
| `LAB-DATA-ANALYSIS` | Statistical Distribution & Outlier Lab | Data Science | `samples_csv` | Mean, median, std-dev, IQR, outliers |
| `LAB-FINANCE-CALC` | Financial NPV & Compound Growth Lab | Finance | `initial_outlay`, `annual_cashflow`, `years`, `discount_rate_pct` | PV sum, NPV, profitability flag |
| `LAB-PM-SCHEDULING` | Critical Path Method (CPM) Scheduling Lab | Project Mgmt | `a_days`, `b_days`, `c_days`, `d_days` | Total days, critical path, branch slack |
