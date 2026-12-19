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
