"""Portable SQLAlchemy schema. All public responses use explicit column projections."""
from sqlalchemy import (JSON, Boolean, CheckConstraint, Column, DateTime, Float,
                        ForeignKey, Integer, MetaData, String, Table, Text,
                        UniqueConstraint, create_engine, event, func)

metadata = MetaData()


def table(name, *columns):
    return Table(name, metadata, Column("id", String, primary_key=True), *columns,
                 Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()))


def field(name, kind=Text, **options):
    return Column(name, kind, nullable=False, **options)


def ref(name, target, nullable=False):
    return Column(name, String, ForeignKey(target + ".id"), nullable=nullable, index=True)


def level(name):
    return Column(name, Integer, CheckConstraint(f"{name} BETWEEN 0 AND 4"), nullable=False)


skills = table("skills", field("name"), field("category"), field("aliases"))
roles = table("job_roles", field("title"), field("description"))
users = table("users", field("login", unique=True), field("password_hash"))
user_roles = table("user_roles", ref("user_id", "users"), field("role"),
                   CheckConstraint("role IN ('learner','recruiter','admin')"), UniqueConstraint("user_id", "role"))
learners = table("learner_profiles", ref("user_id", "users", True), ref("target_role", "job_roles", True),
                 field("is_mock", Boolean), field("profile", JSON), UniqueConstraint("user_id"))
organizations = table("organizations", field("name"), field("industry"), field("location"),
                      field("description"), field("is_fictional_demo", Boolean))
recruiters = table("recruiter_profiles", ref("user_id", "users"),
                   ref("org_id", "organizations", True),
                   field("organization"), field("display_name"),
                   field("is_mock", Boolean), UniqueConstraint("user_id"))
prereqs = table("skill_prerequisites", ref("skill_id", "skills"), ref("requires", "skills"),
                UniqueConstraint("skill_id", "requires"), CheckConstraint("skill_id <> requires"))
claims = table("claimed_skills", ref("learner_id", "learner_profiles"), ref("skill_id", "skills"),
               UniqueConstraint("learner_id", "skill_id"))
requirements = table("job_requirements", ref("role_id", "job_roles"), ref("skill_id", "skills"),
                     level("min_level"), UniqueConstraint("role_id", "skill_id"))
postings = table("job_postings", ref("recruiter_id", "recruiter_profiles"),
                 ref("org_id", "organizations", True), ref("role_id", "job_roles"),
                 field("title"), field("description"), field("employment_type"),
                 field("work_mode"), field("location"), field("experience_note"),
                 field("salary_min", Integer), field("salary_max", Integer),
                 field("currency"), field("salary_period"), field("status"),
                 field("is_fictional_demo", Boolean),
                 CheckConstraint("salary_min >= 0 AND salary_max >= salary_min"))
posting_skills = table("posting_requirements", ref("posting_id", "job_postings"), ref("skill_id", "skills"),
                       level("min_level"), field("requirement_type"),
                       UniqueConstraint("posting_id", "skill_id"))
learner_preferences = table("learner_preferences", ref("learner_id", "learner_profiles"),
                            field("discoverable", Boolean), field("blind_review", Boolean),
                            Column("expected_salary_min", Integer, nullable=True),
                            Column("expected_salary_max", Integer, nullable=True),
                            field("preferred_locations", JSON), field("work_modes", JSON),
                            field("employment_types", JSON), field("languages", JSON),
                            UniqueConstraint("learner_id"))
job_applications = table("job_applications", ref("posting_id", "job_postings"),
                         ref("learner_id", "learner_profiles"), field("status"),
                         Column("cover_note", Text, nullable=True),
                         Column("recruiter_notes", Text, nullable=True),
                         UniqueConstraint("posting_id", "learner_id"))
recruiter_shortlists = table("recruiter_shortlists", ref("recruiter_id", "recruiter_profiles"),
                             ref("posting_id", "job_postings"), ref("learner_id", "learner_profiles"),
                             Column("notes", Text, nullable=True),
                             UniqueConstraint("recruiter_id", "posting_id", "learner_id"))
resumes = table("resume_analyses", ref("learner_id", "learner_profiles"),
                field("document_fingerprint", String(64), index=True),
                field("source_type"), field("language"),
                ref("target_role_id", "job_roles", True),
                field("parser_version"), field("algorithm_version"),
                Column("overall_score", Float, CheckConstraint("overall_score IS NULL OR (overall_score BETWEEN 0 AND 100)"), nullable=True),
                field("extracted_info", JSON),
                Column("score_breakdown", JSON, nullable=True),
                field("recommendations", JSON))
resume_skills = table("resume_skills", ref("resume_id", "resume_analyses"), ref("skill_id", "skills"),
                      field("status"), field("match_type"), field("excerpt"),
                      UniqueConstraint("resume_id", "skill_id"))
resume_role_matches = table("resume_role_matches", ref("resume_id", "resume_analyses"), ref("role_id", "job_roles"),
                            field("score", Float), CheckConstraint("score BETWEEN 0 AND 100"),
                            field("matched_skills", JSON), field("missing_skills", JSON),
                            field("breakdown", JSON), field("recommendations", JSON),
                            field("algorithm_version"), UniqueConstraint("resume_id", "role_id"))
ats = table("ats_scores", ref("resume_id", "resume_analyses"), ref("posting_id", "job_postings"),
            field("score", Float), CheckConstraint("score BETWEEN 0 AND 100"), field("breakdown", JSON))
questions = table("assessment_questions", ref("skill_id", "skills"), field("kind"), field("prompt"),
                  field("answer_key"), field("difficulty", Float))
historical = table("historical_attempts", ref("learner_id", "learner_profiles"), ref("item_id", "assessment_questions"),
                   field("correct", Boolean), field("seconds_taken", Integer), CheckConstraint("seconds_taken >= 0"))
sessions = table("assessment_sessions", ref("learner_id", "learner_profiles"), field("language"),
                 ref("target_role_id", "job_roles", True),
                 ref("target_skill_id", "skills", True),
                 field("mode"),
                 field("max_challenges", Integer),
                 field("status"),
                 field("expires_at", DateTime(timezone=True)),
                 Column("completed_at", DateTime(timezone=True), nullable=True),
                 field("state_json", JSON))
assignments = table("assessment_assignments", ref("session_id", "assessment_sessions"),
                    field("ordinal", Integer),
                    field("challenge_id"),
                    field("source_kind"),
                    ref("skill_id", "skills"),
                    field("challenge_type"),
                    field("difficulty", Float),
                    field("selection_reason"),
                    field("status"),
                    UniqueConstraint("session_id", "ordinal"),
                    UniqueConstraint("session_id", "challenge_id"))
attempts = table("assessment_attempts", ref("session_id", "assessment_sessions"), field("item_id"),
                 ref("assignment_id", "assessment_assignments", True),
                 Column("client_attempt_id", String, nullable=True),
                 field("language"),
                 field("response"),
                 Column("score", Float, nullable=True),
                 UniqueConstraint("session_id", "item_id"))
feedback = table("assessment_feedback", ref("attempt_id", "assessment_attempts"), field("rubric", JSON),
                 field("evaluator_version"))
evidence = table("demonstrated_evidence", ref("attempt_id", "assessment_attempts"), ref("skill_id", "skills"),
                 level("level"), field("confidence", Float), field("evidence_count", Integer),
                 field("explanation"), UniqueConstraint("attempt_id", "skill_id"))
progress = table("skill_progression", ref("evidence_id", "demonstrated_evidence"),
                 ref("learner_id", "learner_profiles"), ref("skill_id", "skills"),
                 level("level"), field("confidence", Float), field("explanation"),
                 UniqueConstraint("evidence_id"))
learner_skills = table("learner_skill_profiles", ref("learner_id", "learner_profiles"),
                       ref("skill_id", "skills"), level("estimated_level"),
                       field("confidence", Float), field("evidence_count", Integer),
                       field("explanation"), UniqueConstraint("learner_id", "skill_id"))
integrity_flags = table("integrity_flags", ref("session_id", "assessment_sessions"),
                        ref("attempt_id", "assessment_attempts", True),
                        field("flag_type"), field("severity"), field("details", JSON),
                        field("review_status"))
resources = table("learning_resources", ref("skill_id", "skills"), field("title"), level("teaches_up_to_level"),
                  field("language"), field("kind"), field("minutes", Integer), CheckConstraint("minutes > 0"),
                  field("data_use"), field("cost"), field("fictional", Boolean))
roadmaps = table("learning_roadmaps", ref("learner_id", "learner_profiles"), ref("role_id", "job_roles"),
                 field("version", Integer), field("weekly_hours", Integer), field("language"),
                 field("status"), Column("parent_roadmap_id", String, nullable=True),
                 field("readiness_snapshot", JSON), field("skill_dependencies", JSON),
                 field("weeks", JSON))
roadmap_progress = table("roadmap_progress", ref("roadmap_id", "learning_roadmaps"),
                         ref("learner_id", "learner_profiles"), field("activity_id"),
                         ref("skill_id", "skills"), Column("resource_id", String, nullable=True),
                         field("status"), Column("completed_at", DateTime(timezone=True), nullable=True),
                         UniqueConstraint("roadmap_id", "activity_id"))
readiness_history = table("readiness_history", ref("learner_id", "learner_profiles"),
                          ref("role_id", "job_roles"), field("confirmed_readiness", Float),
                          field("provisional_readiness", Float), field("evidence_completeness", Float),
                          field("requirements_satisfied", Integer), field("total_requirements", Integer),
                          field("trigger_event"), field("details", JSON))
credentials = table("digital_credentials", ref("learner_id", "learner_profiles"),
                    ref("skill_id", "skills"), ref("evidence_id", "demonstrated_evidence"),
                    field("evidence_digest", String(64), index=True),
                    level("proficiency_level"), field("schema_version"),
                    field("public_key_id"), field("signed_payload", JSON),
                    field("signature"), field("issued_at", DateTime(timezone=True)),
                    Column("expires_at", DateTime(timezone=True), nullable=True),
                    field("public_share_enabled", Boolean),
                    UniqueConstraint("learner_id", "skill_id", "evidence_digest"))
verification = table("credential_verification", ref("credential_id", "digital_credentials"),
                     field("public_key_id"), field("revoked", Boolean),
                     Column("revoked_at", DateTime(timezone=True), nullable=True),
                     Column("revocation_reason", Text, nullable=True),
                     UniqueConstraint("credential_id"))
issuer_keys = table("issuer_public_keys", field("issuer_id"), field("algorithm"),
                    field("public_key_pem"), field("status"))
documents = table("rag_documents", field("source_uri", unique=True),
                  field("title"), field("source_type"), field("source_ref"),
                  field("language"), field("content_fingerprint", String(64), index=True),
                  field("version"), field("body"), field("metadata_json", JSON))
chunks = table("rag_chunks", ref("document_id", "rag_documents"), field("ordinal", Integer),
               field("content_fingerprint", String(64)), field("body"),
               Column("embedding", JSON, nullable=True),
               Column("embedding_model", Text, nullable=True),
               Column("vector_dim", Integer, nullable=True),
               field("metadata_json", JSON),
               UniqueConstraint("document_id", "ordinal"))
chats = table("chat_sessions", ref("user_id", "users", True),
              ref("learner_id", "learner_profiles"),
              field("title"), field("language"),
              field("include_personal_context", Boolean))
messages = table("chat_messages", ref("session_id", "chat_sessions"),
                 field("role"), field("body"), field("citations", JSON),
                 field("metadata_json", JSON))
prompts = table("descriptive_prompts", field("prompt"))
answers = table("sample_answers", ref("prompt_id", "descriptive_prompts"), field("language"), level("human_score"), field("answer_text"))
queries = table("recruiter_queries", field("need"))
guides = table("dataset_guides", field("body"))
probes = table("fairness_probes", field("probe_set", index=True), field("profile", JSON), field("answer_text"))
fairness = table("fairness_results", ref("probe_id", "fairness_probes"), field("evaluator_version"), level("score"))
imports = table("dataset_imports", field("digest"))


account_statuses = table("account_statuses",
                         ref("user_id", "users"),
                         field("email"),
                         field("display_name"),
                         field("role"),
                         CheckConstraint("role IN ('learner','recruiter','admin')"),
                         field("status"),
                         CheckConstraint("status IN ('active','suspended','pending_approval')"),
                         field("email_verified", Boolean),
                         Column("last_login_at", DateTime(timezone=True), nullable=True),
                         field("is_mock", Boolean),
                         UniqueConstraint("user_id"))
auth_events = table("auth_events",
                    Column("user_id", String, nullable=True, index=True),
                    field("event_key", unique=True),
                    field("event_type"),
                    field("outcome"),
                    Column("correlation_id", String, nullable=True),
                    field("metadata_json", JSON))
admin_audit_logs = table("admin_audit_logs",
                         field("actor_id", index=True),
                         field("action"),
                         Column("target_id", String, nullable=True),
                         field("outcome"),
                         field("correlation_id"),
                         field("context_json", JSON))


def connect(url):
    kwargs = {"hide_parameters": True}
    if url.startswith("postgresql"):
        kwargs.update({"pool_pre_ping": True, "pool_size": 5, "max_overflow": 10, "pool_timeout": 15})
    engine = create_engine(url, **kwargs)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine
