-- Phase 5: Cryptographic Skill Passport, Digital Credentials & Public Verification
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS credential_verification;
DROP TABLE IF EXISTS digital_credentials;
DROP TABLE IF EXISTS issuer_public_keys;

CREATE TABLE issuer_public_keys (
    id VARCHAR NOT NULL PRIMARY KEY,
    issuer_id TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    public_key_pem TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE digital_credentials (
    id VARCHAR NOT NULL PRIMARY KEY,
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    skill_id VARCHAR NOT NULL REFERENCES skills(id),
    evidence_id VARCHAR NOT NULL REFERENCES demonstrated_evidence(id),
    evidence_digest VARCHAR(64) NOT NULL,
    proficiency_level INTEGER NOT NULL CHECK (proficiency_level BETWEEN 0 AND 4),
    schema_version TEXT NOT NULL,
    public_key_id TEXT NOT NULL,
    signed_payload JSON NOT NULL,
    signature TEXT NOT NULL,
    issued_at TIMESTAMP WITH TIME ZONE NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE,
    public_share_enabled BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (learner_id, skill_id, evidence_digest)
);

CREATE INDEX ix_digital_credentials_learner_id ON digital_credentials(learner_id);
CREATE INDEX ix_digital_credentials_skill_id ON digital_credentials(skill_id);
CREATE INDEX ix_digital_credentials_evidence_digest ON digital_credentials(evidence_digest);

CREATE TABLE credential_verification (
    id VARCHAR NOT NULL PRIMARY KEY,
    credential_id VARCHAR NOT NULL REFERENCES digital_credentials(id),
    public_key_id TEXT NOT NULL,
    revoked BOOLEAN NOT NULL,
    revoked_at TIMESTAMP WITH TIME ZONE,
    revocation_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (credential_id)
);

CREATE INDEX ix_credential_verification_credential_id ON credential_verification(credential_id);
