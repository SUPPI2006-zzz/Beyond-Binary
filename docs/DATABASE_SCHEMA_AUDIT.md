# Beyond Binary — Complete Database Schema Audit (Phase 9.3A)

- **Total SQLAlchemy application tables required**: **50**
- **Tables created in previous `supabase_setup.sql` (migrations 002–009 only)**: **32**
- **Missing Phase 1 base tables restored**: **18**
- **Generated complete PostgreSQL base migration**: [001_initial_schema.sql](file:///e:/PROJECTS/IIIT%20HACKATHON/database/migrations/001_initial_schema.sql)
- **Regenerated unified setup script**: [supabase_setup.sql](file:///e:/PROJECTS/IIIT%20HACKATHON/database/supabase_setup.sql)
- **Read-only verification script**: [verify_supabase_schema.sql](file:///e:/PROJECTS/IIIT%20HACKATHON/database/verify_supabase_schema.sql)

## Tables Restored From Phase 1 Base Schema

`dataset_guides`, `dataset_imports`, `descriptive_prompts`, `fairness_probes`, `job_roles`, `recruiter_queries`, `skills`, `users`, `assessment_questions`, `fairness_results`, `job_requirements`, `learner_profiles`, `learning_resources`, `sample_answers`, `skill_prerequisites`, `user_roles`, `claimed_skills`, `historical_attempts`

## Complete Table Inventory (Dependency Order)

| # | Table | Columns | Primary Key | Foreign Keys | Indexes |
|---:|---|---:|---|---:|---:|
| 1 | `admin_audit_logs` | 8 | `id` | 0 | 1 |
| 2 | `auth_events` | 8 | `id` | 0 | 1 |
| 3 | `dataset_guides` | 3 | `id` | 0 | 0 |
| 4 | `dataset_imports` | 3 | `id` | 0 | 0 |
| 5 | `descriptive_prompts` | 3 | `id` | 0 | 0 |
| 6 | `fairness_probes` | 5 | `id` | 0 | 1 |
| 7 | `issuer_public_keys` | 6 | `id` | 0 | 0 |
| 8 | `job_roles` | 4 | `id` | 0 | 0 |
| 9 | `organizations` | 7 | `id` | 0 | 0 |
| 10 | `rag_documents` | 11 | `id` | 0 | 1 |
| 11 | `recruiter_queries` | 3 | `id` | 0 | 0 |
| 12 | `skills` | 5 | `id` | 0 | 0 |
| 13 | `users` | 4 | `id` | 0 | 0 |
| 14 | `account_statuses` | 10 | `id` | 1 | 1 |
| 15 | `assessment_questions` | 7 | `id` | 1 | 1 |
| 16 | `fairness_results` | 5 | `id` | 1 | 1 |
| 17 | `job_requirements` | 5 | `id` | 2 | 2 |
| 18 | `learner_profiles` | 6 | `id` | 2 | 2 |
| 19 | `learning_resources` | 11 | `id` | 1 | 1 |
| 20 | `rag_chunks` | 10 | `id` | 1 | 1 |
| 21 | `recruiter_profiles` | 7 | `id` | 2 | 2 |
| 22 | `sample_answers` | 6 | `id` | 1 | 1 |
| 23 | `skill_prerequisites` | 4 | `id` | 2 | 2 |
| 24 | `user_roles` | 4 | `id` | 1 | 1 |
| 25 | `assessment_sessions` | 12 | `id` | 3 | 3 |
| 26 | `chat_sessions` | 7 | `id` | 2 | 2 |
| 27 | `claimed_skills` | 4 | `id` | 2 | 2 |
| 28 | `historical_attempts` | 6 | `id` | 2 | 2 |
| 29 | `job_postings` | 17 | `id` | 3 | 3 |
| 30 | `learner_preferences` | 11 | `id` | 1 | 1 |
| 31 | `learner_skill_profiles` | 8 | `id` | 2 | 2 |
| 32 | `learning_roadmaps` | 12 | `id` | 2 | 2 |
| 33 | `readiness_history` | 11 | `id` | 2 | 2 |
| 34 | `resume_analyses` | 13 | `id` | 2 | 3 |
| 35 | `assessment_assignments` | 11 | `id` | 2 | 2 |
| 36 | `ats_scores` | 6 | `id` | 2 | 2 |
| 37 | `chat_messages` | 7 | `id` | 1 | 1 |
| 38 | `job_applications` | 7 | `id` | 2 | 2 |
| 39 | `posting_requirements` | 6 | `id` | 2 | 2 |
| 40 | `recruiter_shortlists` | 6 | `id` | 3 | 3 |
| 41 | `resume_role_matches` | 10 | `id` | 2 | 2 |
| 42 | `resume_skills` | 7 | `id` | 2 | 2 |
| 43 | `roadmap_progress` | 9 | `id` | 3 | 3 |
| 44 | `assessment_attempts` | 9 | `id` | 2 | 2 |
| 45 | `assessment_feedback` | 5 | `id` | 1 | 1 |
| 46 | `demonstrated_evidence` | 8 | `id` | 2 | 2 |
| 47 | `integrity_flags` | 8 | `id` | 2 | 2 |
| 48 | `digital_credentials` | 14 | `id` | 3 | 4 |
| 49 | `skill_progression` | 8 | `id` | 3 | 3 |
| 50 | `credential_verification` | 7 | `id` | 1 | 1 |

## Verification Notes

- Compiled directly from `backend.models.schema.metadata.sorted_tables` using SQLAlchemy's `postgresql.dialect()`.
- No `DROP TABLE`, `TRUNCATE`, secrets, private keys, or restricted organizer answer keys are present.
- Local SQLite tests pass; live PostgreSQL/Supabase execution remains pending user dashboard credentials.
