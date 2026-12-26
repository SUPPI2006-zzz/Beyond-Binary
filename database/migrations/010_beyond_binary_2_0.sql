-- Beyond Binary 2.0 Competitive Feature Expansion Migration
-- Mirrors SQLAlchemy definitions in backend/models/schema.py (idempotent)

CREATE TABLE IF NOT EXISTS verification_artifacts (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    artifact_type TEXT NOT NULL,
    title TEXT NOT NULL,
    source_url TEXT,
    claimed_skills JSONB NOT NULL,
    verification_status TEXT NOT NULL,
    verification_mode TEXT NOT NULL,
    corroboration_score DOUBLE PRECISION NOT NULL,
    details JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS project_defences (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    artifact_id TEXT,
    project_title TEXT NOT NULL,
    project_summary TEXT NOT NULL,
    claimed_skills JSONB NOT NULL,
    questions JSONB NOT NULL,
    answers JSONB NOT NULL,
    evaluation JSONB NOT NULL,
    status TEXT NOT NULL,
    receipt_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS evidence_receipts (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    skill_id TEXT REFERENCES skills(id),
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    prompt_hash VARCHAR(64) NOT NULL,
    evidence_hash VARCHAR(64) NOT NULL,
    proficiency_level INTEGER NOT NULL CHECK (proficiency_level BETWEEN 0 AND 4),
    confidence DOUBLE PRECISION NOT NULL,
    confidence_interval JSONB NOT NULL,
    rubric_breakdown JSONB NOT NULL,
    evaluator_version TEXT NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_sessions (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    role_id TEXT REFERENCES job_roles(id),
    language TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    evidence_anchors JSONB NOT NULL,
    report_json JSONB NOT NULL,
    receipt_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_turns (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES interview_sessions(id),
    ordinal INTEGER NOT NULL,
    speaker TEXT NOT NULL,
    skill_id TEXT REFERENCES skills(id),
    evidence_ref TEXT,
    prompt_text TEXT NOT NULL,
    response_text TEXT,
    rubric_score DOUBLE PRECISION,
    evaluation_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS integrity_events (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES assessment_sessions(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    event_type TEXT NOT NULL,
    consent_granted BOOLEAN NOT NULL,
    details JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS identity_verifications (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL UNIQUE REFERENCES learner_profiles(id),
    consent_granted BOOLEAN NOT NULL,
    verification_method TEXT NOT NULL,
    status TEXT NOT NULL,
    metadata_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS integrity_appeals (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL REFERENCES integrity_flags(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    reason TEXT NOT NULL,
    supporting_evidence JSONB NOT NULL,
    status TEXT NOT NULL,
    reviewer_id TEXT,
    resolution_note TEXT,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learning_modules (
    id TEXT PRIMARY KEY,
    track_id TEXT NOT NULL,
    skill_id TEXT NOT NULL REFERENCES skills(id),
    title TEXT NOT NULL,
    module_type TEXT NOT NULL,
    language TEXT NOT NULL,
    content_json JSONB NOT NULL,
    estimated_minutes INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS learner_module_progress (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    module_id TEXT NOT NULL REFERENCES learning_modules(id),
    status TEXT NOT NULL,
    submission_json JSONB NOT NULL,
    score DOUBLE PRECISION,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (learner_id, module_id)
);

CREATE TABLE IF NOT EXISTS learner_engagement (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL UNIQUE REFERENCES learner_profiles(id),
    xp INTEGER NOT NULL,
    current_streak_days INTEGER NOT NULL,
    longest_streak_days INTEGER NOT NULL,
    league TEXT NOT NULL,
    last_active_date TEXT,
    opt_in_leaderboard BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS community_posts (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    post_type TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    linked_credential_id TEXT,
    linked_receipt_id TEXT,
    opt_in_public BOOLEAN NOT NULL,
    cheers_count INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS talent_pools (
    id TEXT PRIMARY KEY,
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    criteria_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS talent_pool_members (
    id TEXT PRIMARY KEY,
    pool_id TEXT NOT NULL REFERENCES talent_pools(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    added_by TEXT NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (pool_id, learner_id)
);

CREATE TABLE IF NOT EXISTS saved_searches (
    id TEXT PRIMARY KEY,
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    name TEXT NOT NULL,
    raw_query TEXT NOT NULL,
    filters_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pipeline_stages (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL UNIQUE REFERENCES job_applications(id),
    stage TEXT NOT NULL,
    updated_by TEXT NOT NULL,
    collaboration_notes JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_scorecards (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL REFERENCES job_applications(id),
    reviewer_id TEXT NOT NULL,
    rubric_scores JSONB NOT NULL,
    overall_recommendation TEXT NOT NULL,
    evidence_reasons JSONB NOT NULL,
    human_override_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interview_schedules (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL REFERENCES job_applications(id),
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    scheduled_for TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL,
    format TEXT NOT NULL,
    status TEXT NOT NULL,
    meeting_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recruitment_messages (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL REFERENCES job_applications(id),
    sender_role TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS job_offers (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL UNIQUE REFERENCES job_applications(id),
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    salary_offered INTEGER NOT NULL,
    currency TEXT NOT NULL,
    start_date TEXT NOT NULL,
    terms_json JSONB NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS rejection_feedback (
    id TEXT PRIMARY KEY,
    application_id TEXT NOT NULL UNIQUE REFERENCES job_applications(id),
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    summary TEXT NOT NULL,
    missing_skills JSONB NOT NULL,
    recommended_actions JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS placement_officers (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    institution_name TEXT NOT NULL,
    display_name TEXT NOT NULL,
    department TEXT NOT NULL,
    is_mock BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS placement_consents (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL UNIQUE REFERENCES learner_profiles(id),
    institution_name TEXT NOT NULL,
    consent_granted BOOLEAN NOT NULL,
    share_resumes BOOLEAN NOT NULL,
    share_readiness BOOLEAN NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS campus_drives (
    id TEXT PRIMARY KEY,
    officer_id TEXT NOT NULL REFERENCES placement_officers(id),
    organization_name TEXT NOT NULL,
    role_id TEXT NOT NULL REFERENCES job_roles(id),
    title TEXT NOT NULL,
    drive_date TEXT NOT NULL,
    min_readiness DOUBLE PRECISION NOT NULL,
    status TEXT NOT NULL,
    details_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS drive_nominations (
    id TEXT PRIMARY KEY,
    drive_id TEXT NOT NULL REFERENCES campus_drives(id),
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    officer_id TEXT NOT NULL REFERENCES placement_officers(id),
    readiness_score DOUBLE PRECISION NOT NULL,
    justification TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (drive_id, learner_id)
);

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    recipient_id TEXT NOT NULL,
    recipient_role TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    link_path TEXT,
    is_read BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS privacy_requests (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL REFERENCES learner_profiles(id),
    request_type TEXT NOT NULL,
    status TEXT NOT NULL,
    details_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS role_challenges (
    id TEXT PRIMARY KEY,
    recruiter_id TEXT NOT NULL REFERENCES recruiter_profiles(id),
    role_id TEXT REFERENCES job_roles(id),
    skill_id TEXT NOT NULL REFERENCES skills(id),
    title TEXT NOT NULL,
    challenge_type TEXT NOT NULL,
    difficulty DOUBLE PRECISION NOT NULL,
    prompt_en TEXT NOT NULL,
    prompt_kn TEXT,
    rubric_json JSONB NOT NULL,
    fairness_checked BOOLEAN NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reviewer_calibrations (
    id TEXT PRIMARY KEY,
    reviewer_id TEXT NOT NULL,
    probe_id TEXT NOT NULL REFERENCES fairness_probes(id),
    reviewer_score INTEGER NOT NULL,
    anchor_score INTEGER NOT NULL,
    deviation DOUBLE PRECISION NOT NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS accessibility_profiles (
    id TEXT PRIMARY KEY,
    learner_id TEXT NOT NULL UNIQUE REFERENCES learner_profiles(id),
    time_multiplier DOUBLE PRECISION NOT NULL,
    dyslexia_font BOOLEAN NOT NULL,
    high_contrast BOOLEAN NOT NULL,
    screen_reader_mode BOOLEAN NOT NULL,
    text_first_no_audio BOOLEAN NOT NULL,
    reduced_cognitive_load BOOLEAN NOT NULL,
    preferred_language TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
