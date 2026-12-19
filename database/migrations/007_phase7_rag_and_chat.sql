-- Phase 7: Grounded Multilingual RAG Pipeline & Career Assistant
-- Portable across SQLite and PostgreSQL.

DROP TABLE IF EXISTS chat_messages;
DROP TABLE IF EXISTS chat_sessions;
DROP TABLE IF EXISTS rag_chunks;
DROP TABLE IF EXISTS rag_documents;

CREATE TABLE rag_documents (
    id VARCHAR NOT NULL PRIMARY KEY,
    source_uri TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    source_ref TEXT NOT NULL,
    language TEXT NOT NULL,
    content_fingerprint VARCHAR(64) NOT NULL,
    version TEXT NOT NULL,
    body TEXT NOT NULL,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_rag_documents_content_fingerprint ON rag_documents(content_fingerprint);

CREATE TABLE rag_chunks (
    id VARCHAR NOT NULL PRIMARY KEY,
    document_id VARCHAR NOT NULL REFERENCES rag_documents(id),
    ordinal INTEGER NOT NULL,
    content_fingerprint VARCHAR(64) NOT NULL,
    body TEXT NOT NULL,
    embedding JSON,
    embedding_model TEXT,
    vector_dim INTEGER,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (document_id, ordinal)
);

CREATE INDEX ix_rag_chunks_document_id ON rag_chunks(document_id);

CREATE TABLE chat_sessions (
    id VARCHAR NOT NULL PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    learner_id VARCHAR NOT NULL REFERENCES learner_profiles(id),
    title TEXT NOT NULL,
    language TEXT NOT NULL,
    include_personal_context BOOLEAN NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_chat_sessions_learner_id ON chat_sessions(learner_id);

CREATE TABLE chat_messages (
    id VARCHAR NOT NULL PRIMARY KEY,
    session_id VARCHAR NOT NULL REFERENCES chat_sessions(id),
    role TEXT NOT NULL,
    body TEXT NOT NULL,
    citations JSON NOT NULL,
    metadata_json JSON NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_chat_messages_session_id ON chat_messages(session_id);
