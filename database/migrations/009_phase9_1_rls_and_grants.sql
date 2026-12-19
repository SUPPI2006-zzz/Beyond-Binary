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
