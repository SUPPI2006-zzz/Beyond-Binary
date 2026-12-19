# Architecture

The Flask app factory creates a SQLAlchemy engine, initializes missing tables and configures request limiting. The catalog blueprint selects explicit public fields and restricts learner reads to synthetic profiles. Local SQLite enforces foreign keys on every connection. Each import commits all data and its source digest together. The seed checks the two learner representations and rejects changed inputs after a successful import. Use reviewed migrations under database/migrations for later schema changes; create_all initializes missing tables only.

## Database inventory

| Responsibility | Tables |
|---|---|
| Identity and profiles | users, user_roles, learner_profiles, recruiter_profiles |
| Catalog and recruiting | skills, skill_prerequisites, job_roles, job_requirements, organizations, job_postings, posting_requirements, learner_preferences, job_applications, recruiter_shortlists, recruiter_queries |
| Claims and resume compatibility | claimed_skills, resume_analyses, resume_skills, resume_role_matches, ats_scores |
| Organizer assessment material | assessment_questions, historical_attempts, descriptive_prompts, sample_answers, dataset_guides |
| New practical work | assessment_sessions, assessment_assignments, assessment_attempts, assessment_feedback, demonstrated_evidence, skill_progression, learner_skill_profiles, integrity_flags |
| Guidance and credentials | learning_resources, learning_roadmaps, roadmap_progress, readiness_history, digital_credentials, credential_verification, issuer_public_keys |
| Retrieval and conversations | rag_documents, rag_chunks, chat_sessions, chat_messages |
| Audit and import state | fairness_probes, fairness_results, dataset_imports |

Opaque string primary keys retain organizer identifiers. Foreign keys index parent lookups. Composite uniqueness protects links such as role requirements, prerequisites and claims. Evidence identifies a specific assessment attempt and skill. Progress references that evidence. The signed credential stores its issued payload and signature separately from verification metadata. Mock historical attempts stay in a dedicated table.

## Future RAG data flow

1. An admin selects a catalog source by type and ID. The ingestion service reads only public taxonomy fields, role requirements or explicitly fictional resource descriptions. Never ingest directories, raw profiles, private credentials, secrets, passwords, assessment keys, scoring guides or reference answers.
2. Normalize text, split on document boundaries and headings, and persist stable chunks with parent source, language, version and ordinal. Generate server-side embeddings and rebuild the searchable index when the content or embedding version changes.
3. Retrieve candidate chunks using vector similarity, optionally combined with keyword matching. Filter by allowed source and language before assembling context. Keep private learner context outside the shared index. Resolve consent, user identity and session ownership per request.
4. Assemble instructions, the user's question, authorized context and retrieved source excerpts separately. Treat retrieved text as data. A server-side LLM returns a grounded response with chunk IDs. Validate citations against retrieved IDs and report insufficient support when evidence is missing.
5. Persist messages and citations in the owner's chat session. The frontend renders source titles, fictional-resource labels and history. No provider or embedding call runs in this milestone.

## Runtime boundaries

The Flask development server binds to loopback. Public deployment requires a production WSGI host, a shared limiter store for multiple workers, production origins, authenticated private routes and a configured cloud database. Frontend and API deploy independently. Assessment assets, raw data and database files must stay outside the frontend build and static hosting roots.
