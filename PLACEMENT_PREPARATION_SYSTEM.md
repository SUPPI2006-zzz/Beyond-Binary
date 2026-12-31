# Beyond Binary 2.0 — Placement Preparation System (Phase 6.5B)

## 1. Generalized Learner Profile & Academic Calendar
- Stored in `mentor_profiles` and `academic_events` (`exam`, `internal_assessment`, `assignment`, `holiday`).
- Zero hardcoded personal information: every learner configures their own institution, branch, semester, daily hours, deadlines, and unavailable dates via `MentorPage.jsx` (`/mentor`).

## 2. Custom External Course Tracker & Expiry Optimizer
- Stored in `external_courses` with manual editing and safe CSV lecture import (`parse_lectures_csv`) — never scraping paid platforms.
- `compute_course_expiry_metrics` & `optimize_course_priorities` compute days remaining, remaining workload hours, required daily hours, and feasibility (`feasible`, `urgent_tight`, `infeasible_overload`, `expired`).

## 3. Independent Coding Tracker, Project Studio & Progress Reviews
- `coding_practice_logs` strictly separates `independent` solves from `with_hints`, `ai_assisted`, `viewed_solution`, and `tutorial` completions.
- `project_studio_items` tracks multi-project milestones, GitHub URLs, and testing/security/README checklists.
- `generate_progress_reviews` computes Daily, Weekly, and Monthly Placement Readiness reviews strictly from persisted DB records.
