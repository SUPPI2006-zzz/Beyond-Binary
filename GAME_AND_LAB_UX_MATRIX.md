# Beyond Binary 2.0 — Phase 7.5 Game and Lab UX Matrix

## 1. Educational Game Arcade (14 Games on `/games`)
All 14 games award isolated **practice XP only** (never verified credentials) and now include `AnimatedProgressRing` round tracking, animated hint toggles, variant seed replay, and the interactive `DsaTraceVisualizer` (Bubble Sort, Binary Search, Graph BFS, Dynamic Programming with Play/Pause, Step Forward/Back, Restart, 0.5x/1x/2x speed, and Big-O complexity).

- **Games Covered**: Algorithm Arena, Graph Explorer, SQL Detective, Debugging Escape Room, Cyber Defence Simulator, Circuit Builder, Finance Detective, Data Quest, UI/UX Architect, Project Manager Simulator, AI & RAG Laboratory, Interview Arena, Career Mission Simulator, System Design Tradeoff Studio.

## 2. Experiment Laboratories (8 Labs on `/games`)
All 8 mathematical simulation laboratories (`Digital Logic & Circuit`, `Physics & Spring`, `Virtual Chemistry`, `Algorithm Complexity`, `SQL Query Planner`, `Data Cleaning & Stats`, `Financial Reconciliation`, `Project Scheduling`) connect to `LabInstrumentPanel` for live SVG waveform/parameter readouts driven by `labParams` and backend `labOutput` calculations, explicitly labeled as **Mathematical Simulation (Non-Physical)**.

## Phase 7.5B Gap Closure Update
- Expanded `DsaTraceVisualizer.jsx` to **16 algorithms & data structures** (Bubble, Selection, Insertion, Merge, Quick Sort, Binary Search, Arrays/Linked Lists, Stacks/Queues, Trees/BST, Heaps/PQ, Hash Tables, BFS, DFS, Recursion/Backtracking, Greedy, DP).
- Added `GameVisualStage.jsx` and upgraded `LabInstrumentPanel.jsx` with subject-specific SVG/DOM instruments across all 14 games and 8 laboratories.
