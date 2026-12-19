# Skill Gap Analysis, Career Matching & Personalized Learning Roadmap (Phase 4)

Beyond Binary Phase 4 connects demonstrated assessment evidence, resume claims, and the organizer's 32-skill prerequisite taxonomy to produce explainable readiness estimates and prerequisite-safe weekly learning roadmaps.

## 1. Skill-Gap & Readiness Formulas

- **Skill Gap**: `skill_gap = max(0, required_level - confirmed_level)`
- **Per-Skill Coverage**: `coverage = min(confirmed_level / required_level, 1.0)` (for `required_level > 0`)
- **Beyond Binary Readiness Estimate (0–100)**:
  $$\text{Readiness} = \frac{\sum_{i} w_i \cdot \text{coverage}_i}{\sum_{i} w_i} \times 100$$
  where $w_i = 1.0$ by default (equal weights) or configurable via `skill_weights`.
- **Confirmed vs. Provisional Readiness**:
  - `confirmed_readiness` counts **only** evaluated assessment evidence (`review_status = "evaluated"`).
  - `provisional_readiness` includes limited-confidence fallback evaluations (`limited_confidence_fallback` / `pending_ai_review_fallback`).
  - Resume claims (`resume_claimed`) and completed learning activities **never** increase `confirmed_readiness`.
  - Readiness is separate from ATS resume compatibility and is not a hiring guarantee.

## 2. Skill Knowledge Graph & Topological Sorting

Built in `backend/algorithms/knowledge_graph.py` from `skill_prerequisites`:
- **Adjacency lists (`adj` & `rev_adj`)**: O(1) lookup of direct prerequisites and unlocked dependents.
- **Cycle Detection**: 3-color DFS raises `PrerequisiteCycleError` on cyclic prerequisite data.
- **Transitive Prerequisites**: DFS + `set` deduplication finds all indirect dependencies (e.g., `S28 Backend` → `S01 Python`, `S05 SQL`, `S08 APIs`, `S02 JavaScript`).
- **Kahn's Topological Sort**: Min-heap (`heapq`) over the induced subgraph guarantees every prerequisite appears before its dependents with zero duplicates.

## 3. Roadmap Optimization & Complexity

Implemented in `backend/algorithms/roadmap_optimizer.py`:
- **Priority Queue (`heapq`)**: Orders eligible skills (all prerequisites scheduled/satisfied) by `(-dependents_unlocked, -importance, -gap, estimated_minutes, skill_id)`.
- **Greedy Weekly Bin-Packing**: Packs tasks into `weekly_hours * 60` minute budgets, never scheduling a dependent skill earlier than its prerequisite's completion week, and splitting larger tasks across weeks when needed.
- **Heuristic Disclosure**: This greedy scheduler is a fast, deterministic heuristic and is not claimed to be a mathematically proven global optimum.
- **Complexity**: Time $O((V + E)\log V + T \cdot W)$, Space $O(V + E + T)$, where $V$ is skills, $E$ is prerequisite edges, $T$ is tasks, and $W$ is weeks.

## 4. Free Learning Resource Recommendation

- Indexes all **60 organizer `learning_resources`** (explicitly labeled `is_fictional_demo: true`, no external URLs) alongside curated **verified public free resources** (Python Docs, MDN, Pro Git, SQLite, pytest).
- Ranks by preferred language (`en`/`kn` with explicit fallback notice—never fabricating Kannada resources), low-data usage (`data_use == "low"` for patchy connectivity or basic smartphones), target level, and duration.
- When no resource exists for a skill, reports `resource_gap: true` and provides a self-contained practice exercise.

## 5. Worked Fictional Learner Example (`L030` targeting `J01`)

1. `L030` uploads a resume claiming `S01` (Python), `S04` (Git), `S05` (SQL).
2. Initial gap analysis for `J01` (`Junior Software Developer`): `confirmed_readiness = 0.0`, `provisional_readiness = 0.0`, ordered sequence `['S01', 'S04', 'S05', 'S06', 'S07', 'S18', 'S32']` (`S01` precedes `S06` and `S07`).
3. At `4 hours/week` (`240 mins/week`), the optimizer generates a **5-week** roadmap (`W1_S01_P1` in Week 1, `240 mins`).
4. Marking `W1_S01_P1` completed leaves `demonstrated_skills` at `0` (learning activity alone does not grant proficiency).
5. After submitting an `S01` assessment (fallback evaluation) and recalculating, `provisional_readiness` rises to `14.29` while `confirmed_readiness` stays `0.0` until confirmed.

## 6. Fairness Safeguards & Limitations

- **Fairness**: Gap analysis, readiness, role matching, and roadmaps ignore gender, college tier, marks, name, and location.
- **Limitations**: Organizer learning resources are fictional demo records; real external links are currently curated for core technical skills only (`S01`–`S05`, `S09`).
