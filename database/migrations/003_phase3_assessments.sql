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
