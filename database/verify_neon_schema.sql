-- =============================================================================
-- Beyond Binary — Read-Only Supabase Schema Verification Script
-- Run AFTER database/supabase_setup.sql in the Supabase SQL Editor.
-- Safe read-only SELECT queries only.
-- =============================================================================

-- 1. Expected vs Existing Table Count
WITH expected(table_name) AS (
    VALUES
        'admin_audit_logs',
        'auth_events',
        'dataset_guides',
        'dataset_imports',
        'descriptive_prompts',
        'fairness_probes',
        'issuer_public_keys',
        'job_roles',
        'organizations',
        'rag_documents',
        'recruiter_queries',
        'skills',
        'users',
        'account_statuses',
        'assessment_questions',
        'fairness_results',
        'job_requirements',
        'learner_profiles',
        'learning_resources',
        'rag_chunks',
        'recruiter_profiles',
        'sample_answers',
        'skill_prerequisites',
        'user_roles',
        'assessment_sessions',
        'chat_sessions',
        'claimed_skills',
        'historical_attempts',
        'job_postings',
        'learner_preferences',
        'learner_skill_profiles',
        'learning_roadmaps',
        'readiness_history',
        'resume_analyses',
        'assessment_assignments',
        'ats_scores',
        'chat_messages',
        'job_applications',
        'posting_requirements',
        'recruiter_shortlists',
        'resume_role_matches',
        'resume_skills',
        'roadmap_progress',
        'assessment_attempts',
        'assessment_feedback',
        'demonstrated_evidence',
        'integrity_flags',
        'digital_credentials',
        'skill_progression',
        'credential_verification'
),
existing AS (
    SELECT tablename AS table_name
    FROM pg_tables
    WHERE schemaname = 'public'
)
SELECT
    (SELECT count(*) FROM expected) AS expected_table_count,
    (SELECT count(*) FROM existing e JOIN expected ex USING (table_name)) AS matched_table_count,
    (SELECT count(*) FROM expected ex LEFT JOIN existing e USING (table_name) WHERE e.table_name IS NULL) AS missing_table_count;

-- 2. Missing Tables (should return 0 rows)
WITH expected(table_name) AS (
    VALUES
        'admin_audit_logs',
        'auth_events',
        'dataset_guides',
        'dataset_imports',
        'descriptive_prompts',
        'fairness_probes',
        'issuer_public_keys',
        'job_roles',
        'organizations',
        'rag_documents',
        'recruiter_queries',
        'skills',
        'users',
        'account_statuses',
        'assessment_questions',
        'fairness_results',
        'job_requirements',
        'learner_profiles',
        'learning_resources',
        'rag_chunks',
        'recruiter_profiles',
        'sample_answers',
        'skill_prerequisites',
        'user_roles',
        'assessment_sessions',
        'chat_sessions',
        'claimed_skills',
        'historical_attempts',
        'job_postings',
        'learner_preferences',
        'learner_skill_profiles',
        'learning_roadmaps',
        'readiness_history',
        'resume_analyses',
        'assessment_assignments',
        'ats_scores',
        'chat_messages',
        'job_applications',
        'posting_requirements',
        'recruiter_shortlists',
        'resume_role_matches',
        'resume_skills',
        'roadmap_progress',
        'assessment_attempts',
        'assessment_feedback',
        'demonstrated_evidence',
        'integrity_flags',
        'digital_credentials',
        'skill_progression',
        'credential_verification'
)
SELECT ex.table_name AS missing_table
FROM expected ex
LEFT JOIN pg_tables pt ON pt.schemaname = 'public' AND pt.tablename = ex.table_name
WHERE pt.tablename IS NULL
ORDER BY ex.table_name;

-- 3. RLS Status & Policy Count for All Application Tables
WITH expected(table_name) AS (
    VALUES
        'admin_audit_logs',
        'auth_events',
        'dataset_guides',
        'dataset_imports',
        'descriptive_prompts',
        'fairness_probes',
        'issuer_public_keys',
        'job_roles',
        'organizations',
        'rag_documents',
        'recruiter_queries',
        'skills',
        'users',
        'account_statuses',
        'assessment_questions',
        'fairness_results',
        'job_requirements',
        'learner_profiles',
        'learning_resources',
        'rag_chunks',
        'recruiter_profiles',
        'sample_answers',
        'skill_prerequisites',
        'user_roles',
        'assessment_sessions',
        'chat_sessions',
        'claimed_skills',
        'historical_attempts',
        'job_postings',
        'learner_preferences',
        'learner_skill_profiles',
        'learning_roadmaps',
        'readiness_history',
        'resume_analyses',
        'assessment_assignments',
        'ats_scores',
        'chat_messages',
        'job_applications',
        'posting_requirements',
        'recruiter_shortlists',
        'resume_role_matches',
        'resume_skills',
        'roadmap_progress',
        'assessment_attempts',
        'assessment_feedback',
        'demonstrated_evidence',
        'integrity_flags',
        'digital_credentials',
        'skill_progression',
        'credential_verification'
)
SELECT
    ex.table_name,
    COALESCE(c.relrowsecurity, false) AS rls_enabled,
    (SELECT count(*) FROM pg_policies p WHERE p.schemaname = 'public' AND p.tablename = ex.table_name) AS policy_count
FROM expected ex
LEFT JOIN pg_class c ON c.relname = ex.table_name
LEFT JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname = 'public'
ORDER BY rls_enabled ASC, ex.table_name;

-- 4. Foreign Key & Index Totals
SELECT
    (SELECT count(*) FROM information_schema.table_constraints WHERE constraint_schema = 'public' AND constraint_type = 'FOREIGN KEY') AS foreign_key_count,
    (SELECT count(*) FROM pg_indexes WHERE schemaname = 'public') AS index_count;
