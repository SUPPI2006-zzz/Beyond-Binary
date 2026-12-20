-- =============================================================================
-- Beyond Binary — UNIFIED SUPABASE POSTGRESQL SETUP SCRIPT
-- Includes ALL 50 application tables (Phases 1–9.1) + RLS & Grants
-- Execute this FIRST in the Supabase SQL Editor on a fresh project.
-- Safe to rerun (idempotent CREATE IF NOT EXISTS + safe RLS policies).
-- =============================================================================

-- =============================================================================
-- Beyond Binary — Complete PostgreSQL Base Schema (Generated from SQLAlchemy)
-- Total tables: 50 (dependency-ordered via metadata.sorted_tables)
-- Safe & idempotent: uses CREATE TABLE IF NOT EXISTS & CREATE INDEX IF NOT EXISTS
-- NO destructive DROP TABLE or TRUNCATE statements.
-- NO secrets, private keys, or restricted organizer answer keys included.
-- =============================================================================

CREATE TABLE IF NOT EXISTS admin_audit_logs (
	id VARCHAR NOT NULL, 
	actor_id TEXT NOT NULL, 
	action TEXT NOT NULL, 
	target_id VARCHAR, 
	outcome TEXT NOT NULL, 
	correlation_id TEXT NOT NULL, 
	context_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS auth_events (
	id VARCHAR NOT NULL, 
	user_id VARCHAR, 
	event_key TEXT NOT NULL, 
	event_type TEXT NOT NULL, 
	outcome TEXT NOT NULL, 
	correlation_id VARCHAR, 
	metadata_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (event_key)
);

CREATE TABLE IF NOT EXISTS dataset_guides (
	id VARCHAR NOT NULL, 
	body TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS dataset_imports (
	id VARCHAR NOT NULL, 
	digest TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS descriptive_prompts (
	id VARCHAR NOT NULL, 
	prompt TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS fairness_probes (
	id VARCHAR NOT NULL, 
	probe_set TEXT NOT NULL, 
	profile JSON NOT NULL, 
	answer_text TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS issuer_public_keys (
	id VARCHAR NOT NULL, 
	issuer_id TEXT NOT NULL, 
	algorithm TEXT NOT NULL, 
	public_key_pem TEXT NOT NULL, 
	status TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS job_roles (
	id VARCHAR NOT NULL, 
	title TEXT NOT NULL, 
	description TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS organizations (
	id VARCHAR NOT NULL, 
	name TEXT NOT NULL, 
	industry TEXT NOT NULL, 
	location TEXT NOT NULL, 
	description TEXT NOT NULL, 
	is_fictional_demo BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS rag_documents (
	id VARCHAR NOT NULL, 
	source_uri TEXT NOT NULL, 
	title TEXT NOT NULL, 
	source_type TEXT NOT NULL, 
	source_ref TEXT NOT NULL, 
	language TEXT NOT NULL, 
	content_fingerprint VARCHAR(64) NOT NULL, 
	version TEXT NOT NULL, 
	body TEXT NOT NULL, 
	metadata_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (source_uri)
);

CREATE TABLE IF NOT EXISTS recruiter_queries (
	id VARCHAR NOT NULL, 
	need TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS skills (
	id VARCHAR NOT NULL, 
	name TEXT NOT NULL, 
	category TEXT NOT NULL, 
	aliases TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS users (
	id VARCHAR NOT NULL, 
	login TEXT NOT NULL, 
	password_hash TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (login)
);

CREATE TABLE IF NOT EXISTS account_statuses (
	id VARCHAR NOT NULL, 
	user_id VARCHAR NOT NULL, 
	email TEXT NOT NULL, 
	display_name TEXT NOT NULL, 
	role TEXT NOT NULL, 
	status TEXT NOT NULL, 
	email_verified BOOLEAN NOT NULL, 
	last_login_at TIMESTAMP WITH TIME ZONE, 
	is_mock BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (role IN ('learner','recruiter','admin')), 
	CHECK (status IN ('active','suspended','pending_approval')), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS assessment_questions (
	id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	kind TEXT NOT NULL, 
	prompt TEXT NOT NULL, 
	answer_key TEXT NOT NULL, 
	difficulty FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS fairness_results (
	id VARCHAR NOT NULL, 
	probe_id VARCHAR NOT NULL, 
	evaluator_version TEXT NOT NULL, 
	score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 4), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(probe_id) REFERENCES fairness_probes (id)
);

CREATE TABLE IF NOT EXISTS job_requirements (
	id VARCHAR NOT NULL, 
	role_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	min_level INTEGER NOT NULL CHECK (min_level BETWEEN 0 AND 4), 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (role_id, skill_id), 
	FOREIGN KEY(role_id) REFERENCES job_roles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS learner_profiles (
	id VARCHAR NOT NULL, 
	user_id VARCHAR, 
	target_role VARCHAR, 
	is_mock BOOLEAN NOT NULL, 
	profile JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(target_role) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS learning_resources (
	id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	title TEXT NOT NULL, 
	teaches_up_to_level INTEGER NOT NULL CHECK (teaches_up_to_level BETWEEN 0 AND 4), 
	language TEXT NOT NULL, 
	kind TEXT NOT NULL, 
	minutes INTEGER NOT NULL, 
	data_use TEXT NOT NULL, 
	cost TEXT NOT NULL, 
	fictional BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (minutes > 0), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS rag_chunks (
	id VARCHAR NOT NULL, 
	document_id VARCHAR NOT NULL, 
	ordinal INTEGER NOT NULL, 
	content_fingerprint VARCHAR(64) NOT NULL, 
	body TEXT NOT NULL, 
	embedding JSON, 
	embedding_model TEXT, 
	vector_dim INTEGER, 
	metadata_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (document_id, ordinal), 
	FOREIGN KEY(document_id) REFERENCES rag_documents (id)
);

CREATE TABLE IF NOT EXISTS recruiter_profiles (
	id VARCHAR NOT NULL, 
	user_id VARCHAR NOT NULL, 
	org_id VARCHAR, 
	organization TEXT NOT NULL, 
	display_name TEXT NOT NULL, 
	is_mock BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id)
);

CREATE TABLE IF NOT EXISTS sample_answers (
	id VARCHAR NOT NULL, 
	prompt_id VARCHAR NOT NULL, 
	language TEXT NOT NULL, 
	human_score INTEGER NOT NULL CHECK (human_score BETWEEN 0 AND 4), 
	answer_text TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(prompt_id) REFERENCES descriptive_prompts (id)
);

CREATE TABLE IF NOT EXISTS skill_prerequisites (
	id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	requires VARCHAR NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (skill_id, requires), 
	CHECK (skill_id <> requires), 
	FOREIGN KEY(skill_id) REFERENCES skills (id), 
	FOREIGN KEY(requires) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS user_roles (
	id VARCHAR NOT NULL, 
	user_id VARCHAR NOT NULL, 
	role TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (role IN ('learner','recruiter','admin')), 
	UNIQUE (user_id, role), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS assessment_sessions (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	language TEXT NOT NULL, 
	target_role_id VARCHAR, 
	target_skill_id VARCHAR, 
	mode TEXT NOT NULL, 
	max_challenges INTEGER NOT NULL, 
	status TEXT NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	state_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(target_role_id) REFERENCES job_roles (id), 
	FOREIGN KEY(target_skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS chat_sessions (
	id VARCHAR NOT NULL, 
	user_id VARCHAR, 
	learner_id VARCHAR NOT NULL, 
	title TEXT NOT NULL, 
	language TEXT NOT NULL, 
	include_personal_context BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id)
);

CREATE TABLE IF NOT EXISTS claimed_skills (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (learner_id, skill_id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS historical_attempts (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	item_id VARCHAR NOT NULL, 
	correct BOOLEAN NOT NULL, 
	seconds_taken INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (seconds_taken >= 0), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(item_id) REFERENCES assessment_questions (id)
);

CREATE TABLE IF NOT EXISTS job_postings (
	id VARCHAR NOT NULL, 
	recruiter_id VARCHAR NOT NULL, 
	org_id VARCHAR, 
	role_id VARCHAR NOT NULL, 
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
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (salary_min >= 0 AND salary_max >= salary_min), 
	FOREIGN KEY(recruiter_id) REFERENCES recruiter_profiles (id), 
	FOREIGN KEY(org_id) REFERENCES organizations (id), 
	FOREIGN KEY(role_id) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS learner_preferences (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	discoverable BOOLEAN NOT NULL, 
	blind_review BOOLEAN NOT NULL, 
	expected_salary_min INTEGER, 
	expected_salary_max INTEGER, 
	preferred_locations JSON NOT NULL, 
	work_modes JSON NOT NULL, 
	employment_types JSON NOT NULL, 
	languages JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (learner_id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id)
);

CREATE TABLE IF NOT EXISTS learner_skill_profiles (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	estimated_level INTEGER NOT NULL CHECK (estimated_level BETWEEN 0 AND 4), 
	confidence FLOAT NOT NULL, 
	evidence_count INTEGER NOT NULL, 
	explanation TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (learner_id, skill_id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS learning_roadmaps (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	role_id VARCHAR NOT NULL, 
	version INTEGER NOT NULL, 
	weekly_hours INTEGER NOT NULL, 
	language TEXT NOT NULL, 
	status TEXT NOT NULL, 
	parent_roadmap_id VARCHAR, 
	readiness_snapshot JSON NOT NULL, 
	skill_dependencies JSON NOT NULL, 
	weeks JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(role_id) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS readiness_history (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	role_id VARCHAR NOT NULL, 
	confirmed_readiness FLOAT NOT NULL, 
	provisional_readiness FLOAT NOT NULL, 
	evidence_completeness FLOAT NOT NULL, 
	requirements_satisfied INTEGER NOT NULL, 
	total_requirements INTEGER NOT NULL, 
	trigger_event TEXT NOT NULL, 
	details JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(role_id) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS resume_analyses (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	document_fingerprint VARCHAR(64) NOT NULL, 
	source_type TEXT NOT NULL, 
	language TEXT NOT NULL, 
	target_role_id VARCHAR, 
	parser_version TEXT NOT NULL, 
	algorithm_version TEXT NOT NULL, 
	overall_score FLOAT CHECK (overall_score IS NULL OR (overall_score BETWEEN 0 AND 100)), 
	extracted_info JSON NOT NULL, 
	score_breakdown JSON, 
	recommendations JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(target_role_id) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS assessment_assignments (
	id VARCHAR NOT NULL, 
	session_id VARCHAR NOT NULL, 
	ordinal INTEGER NOT NULL, 
	challenge_id TEXT NOT NULL, 
	source_kind TEXT NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	challenge_type TEXT NOT NULL, 
	difficulty FLOAT NOT NULL, 
	selection_reason TEXT NOT NULL, 
	status TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (session_id, ordinal), 
	UNIQUE (session_id, challenge_id), 
	FOREIGN KEY(session_id) REFERENCES assessment_sessions (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS ats_scores (
	id VARCHAR NOT NULL, 
	resume_id VARCHAR NOT NULL, 
	posting_id VARCHAR NOT NULL, 
	score FLOAT NOT NULL, 
	breakdown JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (score BETWEEN 0 AND 100), 
	FOREIGN KEY(resume_id) REFERENCES resume_analyses (id), 
	FOREIGN KEY(posting_id) REFERENCES job_postings (id)
);

CREATE TABLE IF NOT EXISTS chat_messages (
	id VARCHAR NOT NULL, 
	session_id VARCHAR NOT NULL, 
	role TEXT NOT NULL, 
	body TEXT NOT NULL, 
	citations JSON NOT NULL, 
	metadata_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(session_id) REFERENCES chat_sessions (id)
);

CREATE TABLE IF NOT EXISTS job_applications (
	id VARCHAR NOT NULL, 
	posting_id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	status TEXT NOT NULL, 
	cover_note TEXT, 
	recruiter_notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (posting_id, learner_id), 
	FOREIGN KEY(posting_id) REFERENCES job_postings (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id)
);

CREATE TABLE IF NOT EXISTS posting_requirements (
	id VARCHAR NOT NULL, 
	posting_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	min_level INTEGER NOT NULL CHECK (min_level BETWEEN 0 AND 4), 
	requirement_type TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (posting_id, skill_id), 
	FOREIGN KEY(posting_id) REFERENCES job_postings (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS recruiter_shortlists (
	id VARCHAR NOT NULL, 
	recruiter_id VARCHAR NOT NULL, 
	posting_id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (recruiter_id, posting_id, learner_id), 
	FOREIGN KEY(recruiter_id) REFERENCES recruiter_profiles (id), 
	FOREIGN KEY(posting_id) REFERENCES job_postings (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id)
);

CREATE TABLE IF NOT EXISTS resume_role_matches (
	id VARCHAR NOT NULL, 
	resume_id VARCHAR NOT NULL, 
	role_id VARCHAR NOT NULL, 
	score FLOAT NOT NULL, 
	matched_skills JSON NOT NULL, 
	missing_skills JSON NOT NULL, 
	breakdown JSON NOT NULL, 
	recommendations JSON NOT NULL, 
	algorithm_version TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (score BETWEEN 0 AND 100), 
	UNIQUE (resume_id, role_id), 
	FOREIGN KEY(resume_id) REFERENCES resume_analyses (id), 
	FOREIGN KEY(role_id) REFERENCES job_roles (id)
);

CREATE TABLE IF NOT EXISTS resume_skills (
	id VARCHAR NOT NULL, 
	resume_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	status TEXT NOT NULL, 
	match_type TEXT NOT NULL, 
	excerpt TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (resume_id, skill_id), 
	FOREIGN KEY(resume_id) REFERENCES resume_analyses (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS roadmap_progress (
	id VARCHAR NOT NULL, 
	roadmap_id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	activity_id TEXT NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	resource_id VARCHAR, 
	status TEXT NOT NULL, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (roadmap_id, activity_id), 
	FOREIGN KEY(roadmap_id) REFERENCES learning_roadmaps (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS assessment_attempts (
	id VARCHAR NOT NULL, 
	session_id VARCHAR NOT NULL, 
	item_id TEXT NOT NULL, 
	assignment_id VARCHAR, 
	client_attempt_id VARCHAR, 
	language TEXT NOT NULL, 
	response TEXT NOT NULL, 
	score FLOAT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (session_id, item_id), 
	FOREIGN KEY(session_id) REFERENCES assessment_sessions (id), 
	FOREIGN KEY(assignment_id) REFERENCES assessment_assignments (id)
);

CREATE TABLE IF NOT EXISTS assessment_feedback (
	id VARCHAR NOT NULL, 
	attempt_id VARCHAR NOT NULL, 
	rubric JSON NOT NULL, 
	evaluator_version TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(attempt_id) REFERENCES assessment_attempts (id)
);

CREATE TABLE IF NOT EXISTS demonstrated_evidence (
	id VARCHAR NOT NULL, 
	attempt_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 4), 
	confidence FLOAT NOT NULL, 
	evidence_count INTEGER NOT NULL, 
	explanation TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (attempt_id, skill_id), 
	FOREIGN KEY(attempt_id) REFERENCES assessment_attempts (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS integrity_flags (
	id VARCHAR NOT NULL, 
	session_id VARCHAR NOT NULL, 
	attempt_id VARCHAR, 
	flag_type TEXT NOT NULL, 
	severity TEXT NOT NULL, 
	details JSON NOT NULL, 
	review_status TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(session_id) REFERENCES assessment_sessions (id), 
	FOREIGN KEY(attempt_id) REFERENCES assessment_attempts (id)
);

CREATE TABLE IF NOT EXISTS digital_credentials (
	id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	evidence_id VARCHAR NOT NULL, 
	evidence_digest VARCHAR(64) NOT NULL, 
	proficiency_level INTEGER NOT NULL CHECK (proficiency_level BETWEEN 0 AND 4), 
	schema_version TEXT NOT NULL, 
	public_key_id TEXT NOT NULL, 
	signed_payload JSON NOT NULL, 
	signature TEXT NOT NULL, 
	issued_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE, 
	public_share_enabled BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (learner_id, skill_id, evidence_digest), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id), 
	FOREIGN KEY(evidence_id) REFERENCES demonstrated_evidence (id)
);

CREATE TABLE IF NOT EXISTS skill_progression (
	id VARCHAR NOT NULL, 
	evidence_id VARCHAR NOT NULL, 
	learner_id VARCHAR NOT NULL, 
	skill_id VARCHAR NOT NULL, 
	level INTEGER NOT NULL CHECK (level BETWEEN 0 AND 4), 
	confidence FLOAT NOT NULL, 
	explanation TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (evidence_id), 
	FOREIGN KEY(evidence_id) REFERENCES demonstrated_evidence (id), 
	FOREIGN KEY(learner_id) REFERENCES learner_profiles (id), 
	FOREIGN KEY(skill_id) REFERENCES skills (id)
);

CREATE TABLE IF NOT EXISTS credential_verification (
	id VARCHAR NOT NULL, 
	credential_id VARCHAR NOT NULL, 
	public_key_id TEXT NOT NULL, 
	revoked BOOLEAN NOT NULL, 
	revoked_at TIMESTAMP WITH TIME ZONE, 
	revocation_reason TEXT, 
	created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (credential_id), 
	FOREIGN KEY(credential_id) REFERENCES digital_credentials (id)
);

-- Secondary Indexes

CREATE INDEX IF NOT EXISTS ix_admin_audit_logs_actor_id ON admin_audit_logs (actor_id);
CREATE INDEX IF NOT EXISTS ix_auth_events_user_id ON auth_events (user_id);
CREATE INDEX IF NOT EXISTS ix_fairness_probes_probe_set ON fairness_probes (probe_set);
CREATE INDEX IF NOT EXISTS ix_rag_documents_content_fingerprint ON rag_documents (content_fingerprint);
CREATE INDEX IF NOT EXISTS ix_account_statuses_user_id ON account_statuses (user_id);
CREATE INDEX IF NOT EXISTS ix_assessment_questions_skill_id ON assessment_questions (skill_id);
CREATE INDEX IF NOT EXISTS ix_fairness_results_probe_id ON fairness_results (probe_id);
CREATE INDEX IF NOT EXISTS ix_job_requirements_role_id ON job_requirements (role_id);
CREATE INDEX IF NOT EXISTS ix_job_requirements_skill_id ON job_requirements (skill_id);
CREATE INDEX IF NOT EXISTS ix_learner_profiles_target_role ON learner_profiles (target_role);
CREATE INDEX IF NOT EXISTS ix_learner_profiles_user_id ON learner_profiles (user_id);
CREATE INDEX IF NOT EXISTS ix_learning_resources_skill_id ON learning_resources (skill_id);
CREATE INDEX IF NOT EXISTS ix_rag_chunks_document_id ON rag_chunks (document_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_profiles_org_id ON recruiter_profiles (org_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_profiles_user_id ON recruiter_profiles (user_id);
CREATE INDEX IF NOT EXISTS ix_sample_answers_prompt_id ON sample_answers (prompt_id);
CREATE INDEX IF NOT EXISTS ix_skill_prerequisites_requires ON skill_prerequisites (requires);
CREATE INDEX IF NOT EXISTS ix_skill_prerequisites_skill_id ON skill_prerequisites (skill_id);
CREATE INDEX IF NOT EXISTS ix_user_roles_user_id ON user_roles (user_id);
CREATE INDEX IF NOT EXISTS ix_assessment_sessions_learner_id ON assessment_sessions (learner_id);
CREATE INDEX IF NOT EXISTS ix_assessment_sessions_target_role_id ON assessment_sessions (target_role_id);
CREATE INDEX IF NOT EXISTS ix_assessment_sessions_target_skill_id ON assessment_sessions (target_skill_id);
CREATE INDEX IF NOT EXISTS ix_chat_sessions_learner_id ON chat_sessions (learner_id);
CREATE INDEX IF NOT EXISTS ix_chat_sessions_user_id ON chat_sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_claimed_skills_learner_id ON claimed_skills (learner_id);
CREATE INDEX IF NOT EXISTS ix_claimed_skills_skill_id ON claimed_skills (skill_id);
CREATE INDEX IF NOT EXISTS ix_historical_attempts_item_id ON historical_attempts (item_id);
CREATE INDEX IF NOT EXISTS ix_historical_attempts_learner_id ON historical_attempts (learner_id);
CREATE INDEX IF NOT EXISTS ix_job_postings_org_id ON job_postings (org_id);
CREATE INDEX IF NOT EXISTS ix_job_postings_recruiter_id ON job_postings (recruiter_id);
CREATE INDEX IF NOT EXISTS ix_job_postings_role_id ON job_postings (role_id);
CREATE INDEX IF NOT EXISTS ix_learner_preferences_learner_id ON learner_preferences (learner_id);
CREATE INDEX IF NOT EXISTS ix_learner_skill_profiles_learner_id ON learner_skill_profiles (learner_id);
CREATE INDEX IF NOT EXISTS ix_learner_skill_profiles_skill_id ON learner_skill_profiles (skill_id);
CREATE INDEX IF NOT EXISTS ix_learning_roadmaps_learner_id ON learning_roadmaps (learner_id);
CREATE INDEX IF NOT EXISTS ix_learning_roadmaps_role_id ON learning_roadmaps (role_id);
CREATE INDEX IF NOT EXISTS ix_readiness_history_learner_id ON readiness_history (learner_id);
CREATE INDEX IF NOT EXISTS ix_readiness_history_role_id ON readiness_history (role_id);
CREATE INDEX IF NOT EXISTS ix_resume_analyses_document_fingerprint ON resume_analyses (document_fingerprint);
CREATE INDEX IF NOT EXISTS ix_resume_analyses_learner_id ON resume_analyses (learner_id);
CREATE INDEX IF NOT EXISTS ix_resume_analyses_target_role_id ON resume_analyses (target_role_id);
CREATE INDEX IF NOT EXISTS ix_assessment_assignments_session_id ON assessment_assignments (session_id);
CREATE INDEX IF NOT EXISTS ix_assessment_assignments_skill_id ON assessment_assignments (skill_id);
CREATE INDEX IF NOT EXISTS ix_ats_scores_posting_id ON ats_scores (posting_id);
CREATE INDEX IF NOT EXISTS ix_ats_scores_resume_id ON ats_scores (resume_id);
CREATE INDEX IF NOT EXISTS ix_chat_messages_session_id ON chat_messages (session_id);
CREATE INDEX IF NOT EXISTS ix_job_applications_learner_id ON job_applications (learner_id);
CREATE INDEX IF NOT EXISTS ix_job_applications_posting_id ON job_applications (posting_id);
CREATE INDEX IF NOT EXISTS ix_posting_requirements_posting_id ON posting_requirements (posting_id);
CREATE INDEX IF NOT EXISTS ix_posting_requirements_skill_id ON posting_requirements (skill_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_shortlists_learner_id ON recruiter_shortlists (learner_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_shortlists_posting_id ON recruiter_shortlists (posting_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_shortlists_recruiter_id ON recruiter_shortlists (recruiter_id);
CREATE INDEX IF NOT EXISTS ix_resume_role_matches_resume_id ON resume_role_matches (resume_id);
CREATE INDEX IF NOT EXISTS ix_resume_role_matches_role_id ON resume_role_matches (role_id);
CREATE INDEX IF NOT EXISTS ix_resume_skills_resume_id ON resume_skills (resume_id);
CREATE INDEX IF NOT EXISTS ix_resume_skills_skill_id ON resume_skills (skill_id);
CREATE INDEX IF NOT EXISTS ix_roadmap_progress_learner_id ON roadmap_progress (learner_id);
CREATE INDEX IF NOT EXISTS ix_roadmap_progress_roadmap_id ON roadmap_progress (roadmap_id);
CREATE INDEX IF NOT EXISTS ix_roadmap_progress_skill_id ON roadmap_progress (skill_id);
CREATE INDEX IF NOT EXISTS ix_assessment_attempts_assignment_id ON assessment_attempts (assignment_id);
CREATE INDEX IF NOT EXISTS ix_assessment_attempts_session_id ON assessment_attempts (session_id);
CREATE INDEX IF NOT EXISTS ix_assessment_feedback_attempt_id ON assessment_feedback (attempt_id);
CREATE INDEX IF NOT EXISTS ix_demonstrated_evidence_attempt_id ON demonstrated_evidence (attempt_id);
CREATE INDEX IF NOT EXISTS ix_demonstrated_evidence_skill_id ON demonstrated_evidence (skill_id);
CREATE INDEX IF NOT EXISTS ix_integrity_flags_attempt_id ON integrity_flags (attempt_id);
CREATE INDEX IF NOT EXISTS ix_integrity_flags_session_id ON integrity_flags (session_id);
CREATE INDEX IF NOT EXISTS ix_digital_credentials_evidence_digest ON digital_credentials (evidence_digest);
CREATE INDEX IF NOT EXISTS ix_digital_credentials_evidence_id ON digital_credentials (evidence_id);
CREATE INDEX IF NOT EXISTS ix_digital_credentials_learner_id ON digital_credentials (learner_id);
CREATE INDEX IF NOT EXISTS ix_digital_credentials_skill_id ON digital_credentials (skill_id);
CREATE INDEX IF NOT EXISTS ix_skill_progression_evidence_id ON skill_progression (evidence_id);
CREATE INDEX IF NOT EXISTS ix_skill_progression_learner_id ON skill_progression (learner_id);
CREATE INDEX IF NOT EXISTS ix_skill_progression_skill_id ON skill_progression (skill_id);
CREATE INDEX IF NOT EXISTS ix_credential_verification_credential_id ON credential_verification (credential_id);


-- =============================================================================
-- Row Level Security (RLS) & Least-Privilege Grants (Migration 009)
-- =============================================================================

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

