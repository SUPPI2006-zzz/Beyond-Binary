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
