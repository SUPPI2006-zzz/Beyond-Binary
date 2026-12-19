-- Phase 2: Resume Intelligence, ATS Analysis & Skill Extraction
-- Migration from Phase 1 empty placeholder tables to Phase 2 schema.
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS resume_role_matches;
DROP TABLE IF EXISTS ats_scores;
DROP TABLE IF EXISTS resume_skills;
DROP TABLE IF EXISTS resume_analyses;

CREATE TABLE resume_analyses (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    document_fingerprint VARCHAR(64) NOT NULL,
    source_type TEXT NOT NULL,
    language TEXT NOT NULL,
    target_role_id VARCHAR REFERENCES job_roles(id),
    parser_version TEXT NOT NULL,
    algorithm_version TEXT NOT NULL,
    overall_score FLOAT CHECK (overall_score IS NULL OR (overall_score BETWEEN 0 AND 100)),
    extracted_info JSON NOT NULL,
    score_breakdown JSON,
    recommendations JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_resume_analyses_learner_id ON resume_analyses(learner_id);
CREATE INDEX ix_resume_analyses_document_fingerprint ON resume_analyses(document_fingerprint);
CREATE INDEX ix_resume_analyses_target_role_id ON resume_analyses(target_role_id);

CREATE TABLE resume_skills (
    id VARCHAR NOT NULL PRIMARY KEY,
    resume_id VARCHAR NOT NULL REFERENCES resume_analyses(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    status TEXT NOT NULL,
    match_type TEXT NOT NULL,
    excerpt TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (resume_id, skill_id)
);

CREATE INDEX ix_resume_skills_resume_id ON resume_skills(resume_id);
CREATE INDEX ix_resume_skills_skill_id ON resume_skills(skill_id);

CREATE TABLE ats_scores (
    id VARCHAR NOT NULL PRIMARY KEY,
    resume_id VARCHAR NOT NULL REFERENCES resume_analyses(id),
    posting_id VARCHAR NOT NULL REFERENCES job_postings(id),
    score FLOAT NOT NULL CHECK (score BETWEEN 0 AND 100),
    breakdown JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_ats_scores_resume_id ON ats_scores(resume_id);
CREATE INDEX ix_ats_scores_posting_id ON ats_scores(posting_id);

CREATE TABLE resume_role_matches (
    id VARCHAR NOT NULL PRIMARY KEY,
    resume_id VARCHAR NOT NULL REFERENCES resume_analyses(id),
    role_id VARCHAR NOT NULL REFERENCES job_roles(id),
    score FLOAT NOT NULL CHECK (score BETWEEN 0 AND 100),
    matched_skills JSON NOT NULL,
    missing_skills JSON NOT NULL,
    breakdown JSON NOT NULL,
    recommendations JSON NOT NULL,
    algorithm_version TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (resume_id, role_id)
);

CREATE INDEX ix_resume_role_matches_resume_id ON resume_role_matches(resume_id);
CREATE INDEX ix_resume_role_matches_role_id ON resume_role_matches(role_id);
-- Phase 3: Adaptive Multilingual AI Skill Assessment & Demonstrated Evidence
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS integrity_flags;
DROP TABLE IF EXISTS learner_skill_profiles;
DROP TABLE IF EXISTS skill_progression;
DROP TABLE IF EXISTS demonstrated_evidence;
DROP TABLE IF EXISTS assessment_feedback;
DROP TABLE IF EXISTS assessment_attempts;
DROP TABLE IF EXISTS assessment_assignments;
DROP TABLE IF EXISTS assessment_sessions;

CREATE TABLE assessment_sessions (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    language TEXT NOT NULL,
    target_role_id VARCHAR REFERENCES job_roles(id),
    target_skill_id VARCHAR REFERENCES skills(id),
    mode TEXT NOT NULL,
    max_challenges INTEGER NOT NULL,
    status TEXT NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    state_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_assessment_sessions_learner_id ON assessment_sessions(learner_id);

CREATE TABLE assessment_assignments (
    id VARCHAR NOT NULL PRIMARY KEY,
    session_id VARCHAR NOT NULL REFERENCES assessment_sessions(id),
    ordinal INTEGER NOT NULL,
    challenge_id TEXT NOT NULL,
    source_kind TEXT NOT NULL,
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    challenge_type TEXT NOT NULL,
    difficulty FLOAT NOT NULL,
    selection_reason TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (session_id, ordinal),
    UNIQUE (session_id, challenge_id)
);

CREATE INDEX ix_assessment_assignments_session_id ON assessment_assignments(session_id);

CREATE TABLE assessment_attempts (
    id VARCHAR NOT NULL PRIMARY KEY,
    session_id VARCHAR NOT NULL REFERENCES assessment_sessions(id),
    item_id TEXT NOT NULL,
    assignment_id VARCHAR REFERENCES assessment_assignments(id),
    client_attempt_id VARCHAR,
    language TEXT NOT NULL,
    response TEXT NOT NULL,
    score FLOAT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (session_id, item_id)
);

CREATE INDEX ix_assessment_attempts_session_id ON assessment_attempts(session_id);

CREATE TABLE assessment_feedback (
    id VARCHAR NOT NULL PRIMARY KEY,
    attempt_id VARCHAR NOT NULL REFERENCES assessment_attempts(id),
    rubric JSON NOT NULL,
    evaluator_version TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_assessment_feedback_attempt_id ON assessment_feedback(attempt_id);

CREATE TABLE demonstrated_evidence (
    id VARCHAR NOT NULL PRIMARY KEY,
    attempt_id VARCHAR NOT NULL REFERENCES assessment_attempts(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 4),
    confidence FLOAT NOT NULL,
    evidence_count INTEGER NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (attempt_id, skill_id)
);

CREATE INDEX ix_demonstrated_evidence_attempt_id ON demonstrated_evidence(attempt_id);
CREATE INDEX ix_demonstrated_evidence_skill_id ON demonstrated_evidence(skill_id);

CREATE TABLE skill_progression (
    id VARCHAR NOT NULL PRIMARY KEY,
    evidence_id VARCHAR NOT NULL REFERENCES demonstrated_evidence(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 4),
    confidence FLOAT NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (evidence_id)
);

CREATE INDEX ix_skill_progression_learner_id ON skill_progression(learner_id);
CREATE INDEX ix_skill_progression_skill_id ON skill_progression(skill_id);

CREATE TABLE learner_skill_profiles (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    estimated_level INTEGER NOT NULL CHECK (estimated_level BETWEEN 0 AND 4),
    confidence FLOAT NOT NULL,
    evidence_count INTEGER NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (learner_id, skill_id)
);

CREATE INDEX ix_learner_skill_profiles_learner_id ON learner_skill_profiles(learner_id);

CREATE TABLE integrity_flags (
    id VARCHAR NOT NULL PRIMARY KEY,
    session_id VARCHAR NOT NULL REFERENCES assessment_sessions(id),
    attempt_id VARCHAR REFERENCES assessment_attempts(id),
    flag_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    details JSON NOT NULL,
    review_status TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_integrity_flags_session_id ON integrity_flags(session_id);
-- Phase 4: Skill Gap Analysis, Career Matching & Personalized Learning Roadmap
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS roadmap_progress;
DROP TABLE IF EXISTS readiness_history;
DROP TABLE IF EXISTS learning_roadmaps;

CREATE TABLE learning_roadmaps (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    role_id VARCHAR NOT NULL REFERENCES job_roles(id),
    version INTEGER NOT NULL,
    weekly_hours INTEGER NOT NULL,
    language TEXT NOT NULL,
    status TEXT NOT NULL,
    parent_roadmap_id VARCHAR,
    readiness_snapshot JSON NOT NULL,
    skill_dependencies JSON NOT NULL,
    weeks JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_learning_roadmaps_learner_id ON learning_roadmaps(learner_id);
CREATE INDEX ix_learning_roadmaps_role_id ON learning_roadmaps(role_id);

CREATE TABLE roadmap_progress (
    id VARCHAR NOT NULL PRIMARY KEY,
    roadmap_id VARCHAR NOT NULL REFERENCES learning_roadmaps(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    activity_id TEXT NOT NULL,
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    resource_id VARCHAR,
    status TEXT NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (roadmap_id, activity_id)
);

CREATE INDEX ix_roadmap_progress_roadmap_id ON roadmap_progress(roadmap_id);
CREATE INDEX ix_roadmap_progress_learner_id ON roadmap_progress(learner_id);

CREATE TABLE readiness_history (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    role_id VARCHAR NOT NULL REFERENCES job_roles(id),
    confirmed_readiness FLOAT NOT NULL,
    provisional_readiness FLOAT NOT NULL,
    evidence_completeness FLOAT NOT NULL,
    requirements_satisfied INTEGER NOT NULL,
    total_requirements INTEGER NOT NULL,
    trigger_event TEXT NOT NULL,
    details JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_readiness_history_learner_id ON readiness_history(learner_id);
CREATE INDEX ix_readiness_history_role_id ON readiness_history(role_id);
-- Phase 5: Cryptographic Skill Passport, Digital Credentials & Public Verification
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS credential_verification;
DROP TABLE IF EXISTS digital_credentials;
DROP TABLE IF EXISTS issuer_public_keys;

CREATE TABLE issuer_public_keys (
    id VARCHAR NOT NULL PRIMARY KEY,
    issuer_id TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    public_key_pem TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE digital_credentials (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    evidence_id VARCHAR NOT NULL REFERENCES demonstrated_evidence(id),
    evidence_digest VARCHAR(64) NOT NULL,
    proficiency_level INTEGER NOT NULL CHECK (proficiency_level BETWEEN 0 AND 4),
    schema_version TEXT NOT NULL,
    public_key_id TEXT NOT NULL,
    signed_payload JSON NOT NULL,
    signature TEXT NOT NULL,
    issued_at TIMESTAMP WITH TIME ZONE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE,
    public_share_enabled BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (learner_id, skill_id, evidence_digest)
);

CREATE INDEX ix_digital_credentials_learner_id ON digital_credentials(learner_id);
CREATE INDEX ix_digital_credentials_skill_id ON digital_credentials(skill_id);
CREATE INDEX ix_digital_credentials_evidence_digest ON digital_credentials(evidence_digest);

CREATE TABLE credential_verification (
    id VARCHAR NOT NULL PRIMARY KEY,
    credential_id VARCHAR NOT NULL REFERENCES digital_credentials(id),
    public_key_id TEXT NOT NULL,
    revoked BOOLEAN NOT NULL,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (credential_id)
);

CREATE INDEX ix_credential_verification_credential_id ON credential_verification(credential_id);
-- Phase 6: Intelligent Recruitment, Job Matching & Skill Demand Analytics
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS recruiter_shortlists;
DROP TABLE IF EXISTS job_applications;
DROP TABLE IF EXISTS learner_preferences;
DROP TABLE IF EXISTS ats_scores;
DROP TABLE IF EXISTS posting_requirements;
DROP TABLE IF EXISTS job_postings;
DROP TABLE IF EXISTS recruiter_profiles;
DROP TABLE IF EXISTS organizations;

CREATE TABLE organizations (
    id VARCHAR NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    industry TEXT NOT NULL,
    location TEXT NOT NULL,
    description TEXT NOT NULL,
    is_fictional_demo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE recruiter_profiles (
    id VARCHAR NOT NULL PRIMARY KEY,
    user_id VARCHAR NOT NULL UNIQUE REFERENCES users(id),
    org_id VARCHAR REFERENCES organizations(id),
    organization TEXT NOT NULL,
    display_name TEXT NOT NULL,
    is_mock BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE job_postings (
    id VARCHAR NOT NULL PRIMARY KEY,
    recruiter_id VARCHAR NOT NULL REFERENCES recruiter_profiles(id),
    org_id VARCHAR REFERENCES organizations(id),
    role_id VARCHAR NOT NULL REFERENCES job_roles(id),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    employment_type TEXT NOT NULL,
    work_mode TEXT NOT NULL,
    location TEXT NOT NULL,
    experience_note TEXT NOT NULL,
    salary_min INTEGER NOT NULL,
    salary_max INTEGER NOT NULL,
    currency TEXT NOT NULL,
    salary_period TEXT NOT NULL,
    status TEXT NOT NULL,
    is_fictional_demo BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (salary_min >= 0 AND salary_max >= salary_min)
);

CREATE INDEX ix_job_postings_recruiter_id ON job_postings(recruiter_id);
CREATE INDEX ix_job_postings_org_id ON job_postings(org_id);
CREATE INDEX ix_job_postings_role_id ON job_postings(role_id);

CREATE TABLE posting_requirements (
    id VARCHAR NOT NULL PRIMARY KEY,
    posting_id VARCHAR NOT NULL REFERENCES job_postings(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    min_level INTEGER NOT NULL CHECK (min_level BETWEEN 0 AND 4),
    requirement_type TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (posting_id, skill_id)
);

CREATE TABLE ats_scores (
    id VARCHAR NOT NULL PRIMARY KEY,
    resume_id VARCHAR NOT NULL REFERENCES resume_analyses(id),
    posting_id VARCHAR NOT NULL REFERENCES job_postings(id),
    score FLOAT NOT NULL CHECK (score BETWEEN 0 AND 100),
    breakdown JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE learner_preferences (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL UNIQUE REFERENCES learner_profiles(id),
    discoverable BOOLEAN NOT NULL,
    blind_review BOOLEAN NOT NULL,
    expected_salary_min INTEGER,
    expected_salary_max INTEGER,
    preferred_locations JSON NOT NULL,
    work_modes JSON NOT NULL,
    employment_types JSON NOT NULL,
    languages JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE job_applications (
    id VARCHAR NOT NULL PRIMARY KEY,
    posting_id VARCHAR NOT NULL REFERENCES job_postings(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    status TEXT NOT NULL,
    cover_note TEXT,
    recruiter_notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (posting_id, learner_id)
);

CREATE INDEX ix_job_applications_posting_id ON job_applications(posting_id);
CREATE INDEX ix_job_applications_learner_id ON job_applications(learner_id);

CREATE TABLE recruiter_shortlists (
    id VARCHAR NOT NULL PRIMARY KEY,
    recruiter_id VARCHAR NOT NULL REFERENCES recruiter_profiles(id),
    posting_id VARCHAR NOT NULL REFERENCES job_postings(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (recruiter_id, posting_id, learner_id)
);
-- Phase 7: Grounded Multilingual RAG Pipeline & Career Assistant
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS chat_messages;
DROP TABLE IF EXISTS chat_sessions;
DROP TABLE IF EXISTS rag_chunks;
DROP TABLE IF EXISTS rag_documents;

CREATE TABLE rag_documents (
    id VARCHAR NOT NULL PRIMARY KEY,
    source_uri TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    language TEXT NOT NULL,
    content_fingerprint VARCHAR(64) NOT NULL,
    version TEXT NOT NULL,
    body TEXT NOT NULL,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_rag_documents_content_fingerprint ON rag_documents(content_fingerprint);

CREATE TABLE rag_chunks (
    id VARCHAR NOT NULL PRIMARY KEY,
    document_id VARCHAR NOT NULL REFERENCES rag_documents(id),
    ordinal INTEGER NOT NULL,
    content_fingerprint VARCHAR(64) NOT NULL,
    body TEXT NOT NULL,
    embedding JSON,
    embedding_model TEXT,
    vector_dim INTEGER,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (document_id, ordinal)
);

CREATE INDEX ix_rag_chunks_document_id ON rag_chunks(document_id);

CREATE TABLE chat_sessions (
    id VARCHAR NOT NULL PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    title TEXT NOT NULL,
    language TEXT NOT NULL,
    include_personal_context BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_chat_sessions_learner_id ON chat_sessions(learner_id);

CREATE TABLE chat_messages (
    id VARCHAR NOT NULL PRIMARY KEY,
    session_id VARCHAR NOT NULL REFERENCES chat_sessions(id),
    role TEXT NOT NULL,
    body TEXT NOT NULL,
    citations JSON NOT NULL,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_chat_messages_session_id ON chat_messages(session_id);
-- Phase 9: Supabase PostgreSQL Auth Status, Event Monitoring & Admin Audit Logging
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS admin_audit_logs;
DROP TABLE IF EXISTS auth_events;
DROP TABLE IF EXISTS account_statuses;

CREATE TABLE account_statuses (
    id VARCHAR NOT NULL PRIMARY KEY,
    user_id VARCHAR NOT NULL UNIQUE REFERENCES users(id),
    email TEXT NOT NULL,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('learner','recruiter','admin')),
    status TEXT NOT NULL CHECK (status IN ('active','suspended','pending_approval')),
    email_verified BOOLEAN NOT NULL,
    last_login_at TIMESTAMP WITH TIME ZONE,
    is_mock BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE auth_events (
    id VARCHAR NOT NULL PRIMARY KEY,
    user_id VARCHAR,
    event_key TEXT NOT NULL UNIQUE,
    event_type TEXT NOT NULL,
    outcome TEXT NOT NULL,
    correlation_id VARCHAR,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_auth_events_user_id ON auth_events(user_id);

CREATE TABLE admin_audit_logs (
    id VARCHAR NOT NULL PRIMARY KEY,
    actor_id TEXT NOT NULL,
    action TEXT NOT NULL,
    target_id VARCHAR,
    outcome TEXT NOT NULL,
    correlation_id TEXT NOT NULL,
    context_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_admin_audit_logs_actor_id ON admin_audit_logs(actor_id);

-- PostgreSQL / Supabase RLS policies (apply on Supabase SQL Editor after migration):
-- ALTER TABLE account_statuses ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE auth_events ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE admin_audit_logs ENABLE ROW LEVEL SECURITY;
-- REVOKE ALL ON account_statuses, auth_events, admin_audit_logs FROM anon, authenticated;
-- Phase 9.1: Executable PostgreSQL Row Level Security (RLS) & Least-Privilege Grants
-- Run on Supabase PostgreSQL AFTER migrations 002..008.
-- Safe and idempotent. Never prints or embeds credentials.

-- 1. Enable RLS on all application & audit tables so direct anonymous/authenticated
--    Supabase Data API access is denied by default unless explicitly permitted.
DO $$
DECLARE
    tbl text;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'users',
        'user_roles',
        'account_statuses',
        'auth_events',
        'admin_audit_logs',
        'learner_profiles',
        'recruiter_profiles',
        'organizations',
        'claimed_skills',
        'resume_analyses',
        'resume_skills',
        'resume_role_matches',
        'ats_scores',
        'assessment_questions',
        'historical_attempts',
        'assessment_sessions',
        'assessment_attempts',
        'assessment_assignments',
        'assessment_feedback',
        'demonstrated_evidence',
        'skill_progression',
        'learner_skill_profiles',
        'integrity_flags',
        'learning_roadmaps',
        'roadmap_progress',
        'readiness_history',
        'digital_credentials',
        'credential_verification',
        'issuer_public_keys',
        'job_postings',
        'posting_requirements',
        'learner_preferences',
        'job_applications',
        'recruiter_shortlists',
        'rag_documents',
        'rag_chunks',
        'chat_sessions',
        'chat_messages',
        'sample_answers',
        'descriptive_prompts',
        'fairness_probes',
        'fairness_results',
        'dataset_guides',
        'dataset_imports'
    ]
    LOOP
        IF EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tablename = tbl) THEN
            EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', tbl);
            EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated', tbl);
        END IF;
    END LOOP;
END $$;

-- 2. Public-safe read-only catalog tables (optional read access for anon/authenticated if needed)
DO $$
DECLARE
    pub_tbl text;
BEGIN
    FOREACH pub_tbl IN ARRAY ARRAY['skills', 'skill_prerequisites', 'job_roles', 'job_requirements', 'learning_resources']
    LOOP
        IF EXISTS (SELECT 1 FROM pg_tables WHERE schemaname = 'public' AND tablename = pub_tbl) THEN
            EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', pub_tbl);
            EXECUTE format('REVOKE INSERT, UPDATE, DELETE ON TABLE public.%I FROM anon, authenticated', pub_tbl);
            EXECUTE format('GRANT SELECT ON TABLE public.%I TO anon, authenticated', pub_tbl);
            EXECUTE format(
                'DROP POLICY IF EXISTS public_catalog_read ON public.%I; CREATE POLICY public_catalog_read ON public.%I FOR SELECT TO anon, authenticated USING (true)',
                pub_tbl, pub_tbl
            );
        END IF;
    END LOOP;
END $$;
