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
