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
