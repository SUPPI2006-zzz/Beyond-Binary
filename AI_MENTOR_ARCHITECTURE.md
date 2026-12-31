# Beyond Binary 2.0 — AI Career Mentor Architecture (Phase 6.5B)

## 1. Specialist Modes (`backend/services/mentor_planner.py`, `SPECIALIST_MODES`)
The AI Career Mentor supports **10 specialist modes**:
1. `coding` — Coding Mentor
2. `dsa` — DSA Mentor
3. `web_dev` — Web Development Mentor
4. `data_analytics` — Data Analytics Mentor
5. `ai_ml` — AI & ML Mentor
6. `career_advisor` — Career Advisor
7. `project_dev` — Project Development Mentor
8. `communication` — Communication Coach
9. `interview_prep` — Interview Preparation Coach
10. `placement_prep` — Placement Preparation Mentor

## 2. Grounded Context & User-Controlled Memory
- Every mentor response (`POST /api/mentor/chat`) retrieves authorized learner records from `mentor_profiles`, `external_courses` (expiry warnings), `build_proof_graph` (skill blockers), `mentor_memory_notes` (pinned user goals), and Hybrid RAG (`retrieve_chunks`).
- Learners can inspect, pin, export, and delete memory notes (`GET/POST /api/mentor/memory/<learner_id>`, `DELETE /api/mentor/memory/<learner_id>/<note_id>`).
- Strict server-side ownership (`enforce_learner_ownership`) isolates all mentor data per learner.
