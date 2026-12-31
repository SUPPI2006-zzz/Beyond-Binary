# Beyond Binary 2.0 — Study Planner & Revision Algorithms (`backend/services/mentor_planner.py`)

| Algorithm / Structure | Location | Purpose | Time Complexity |
|---|---|---|---|
| **Min-Heap Priority Queue (`heapq`)** | `optimize_course_priorities` | Ranks courses by `(days_remaining, -remaining_hours)` so expiring courses are scheduled first | $O(C \log C)$ |
| **Kahn Topological Sort** | `compute_topological_skill_order` + `generate_exam_aware_plan` | Orders Proof Graph skill blockers in prerequisite-safe sequence | $O((V + E) \log V)$ |
| **Exam-Aware Capacity & Greedy Block Scheduler** | `generate_exam_aware_plan` | Allocates rest/unavailable days (`0h`), exam light-revision (`<= 1.0h`), and standard prep blocks while checking `total_available_hours >= total_required_hours` | $O(D + B \log B)$ |
| **Greedy Missed-Task Rescheduler** | `reschedule_missed_tasks` | Redistributes missed tasks across upcoming standard days without doubling daily hours, deferring excess low-priority items | $O(D \cdot T)$ |
| **Min-Heap Spaced Revision Queue** | `build_spaced_revision_queue` | Prioritizes stale/aging skills (`Proof Freshness`) and `ai_assisted`/`viewed_solution` coding logs | $O((S + L) \log (S + L))$ |
| **Hybrid RAG TF-IDF + Cosine Retrieval** | `generate_mentor_reply` (`retrieve_chunks`) | Retrieves top-k grounded learning chunks for specialist mentor replies | $O(N \cdot M)$ |
