"""REST API endpoints for the grounded multilingual RAG career assistant and knowledge index."""
from __future__ import annotations

import hmac
import os
import re
import uuid
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import delete, func, select
from werkzeug.exceptions import BadRequest, Forbidden, NotFound, Unauthorized

from backend.middleware.auth import (
    current_auth_user,
    enforce_learner_ownership,
    enforce_recruiter_ownership,
    require_admin_or_issuer_token,
)
from backend.models import schema as db
from backend.services.rag_assistant import generate_grounded_reply, generation_provider_status
from backend.services.rag_ingestion import INDEX_VERSION, reindex_knowledge_base
from backend.services.rag_retrieval import EmbeddingProvider

chat_api = Blueprint("chat", __name__, url_prefix="/api")

_LEARNER_RE = re.compile(r"L[0-9]{3}")
_CHAT_RE = re.compile(r"CHAT-[0-9a-f]{12}")
_ALLOWED_LANGUAGES = {"en", "kn", "hi"}
_MAX_MSG_CHARS = 2000


def _engine():
    return current_app.extensions["database"]


def _validate_learner(raw: Any) -> str:
    if not isinstance(raw, str) or not _LEARNER_RE.fullmatch(raw):
        raise BadRequest("Invalid learner_id format.")
    enforce_learner_ownership(raw)
    return raw


def _validate_chat_id(raw: str) -> str:
    if not _CHAT_RE.fullmatch(raw):
        raise BadRequest("Invalid chat session ID.")
    return raw


def _validate_language(raw: Any) -> str:
    if raw is None or raw == "":
        return "en"
    if not isinstance(raw, str) or raw not in _ALLOWED_LANGUAGES:
        raise BadRequest("Unsupported language; allowed values are 'en', 'kn', or 'hi'.")
    return raw


def _require_admin() -> None:
    expected = os.environ.get("ISSUER_ADMIN_TOKEN", "").strip()
    if not expected:
        if os.environ.get("BEYOND_BINARY_ENV", "development").lower() == "production":
            raise Unauthorized("Admin token not configured.")
        expected = "dev-issuer-admin-token"
    provided = request.headers.get("X-Issuer-Admin-Token", "").strip()
    if not provided or not hmac.compare_digest(provided, expected):
        raise Forbidden("Authorized administrator token required.")


def _authorize_chat(conn, session_id: str, learner_id: str | None) -> dict[str, Any]:
    row = conn.execute(
        select(db.chats, db.learners.c.is_mock)
        .select_from(db.chats.join(db.learners, db.chats.c.learner_id == db.learners.c.id))
        .where(db.chats.c.id == session_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise NotFound("Chat session not found.")
    if not learner_id or not _LEARNER_RE.fullmatch(learner_id) or row["learner_id"] != learner_id:
        raise Forbidden("Access restricted to the owning synthetic demo learner.")
    enforce_learner_ownership(row["learner_id"])
    return dict(row)


@chat_api.get("/chat/status")
def chat_status():
    gen = generation_provider_status()
    emb = EmbeddingProvider.status()
    return {
        "data": {
            "generation_provider": gen,
            "embedding_provider": emb,
            "retrieval_mode": "hybrid_semantic_and_lexical" if emb["configured"] else "lexical_tfidf_fallback",
            "live_ai_generation_status": "active" if gen["configured"] else "pending_api_key_configuration",
            "live_embedding_status": "active" if emb["configured"] else "pending_api_key_configuration",
        }
    }


@chat_api.post("/chat/sessions")
def create_chat_session():
    payload = request.get_json(silent=True) or {}
    learner_id = _validate_learner(payload.get("learner_id"))
    language = _validate_language(payload.get("language"))
    include_ctx = bool(payload.get("include_personal_context", True))
    title = str(payload.get("title", "Career Guidance Chat")).strip()[:80] or "Career Guidance Chat"

    with _engine().begin() as conn:
        learner = conn.execute(
            select(db.learners.c.id, db.learners.c.is_mock).where(db.learners.c.id == learner_id)
        ).mappings().one_or_none()
        if learner is None or not learner["is_mock"]:
            raise NotFound("Learner not found.")
        chat_id = f"CHAT-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.chats.insert().values(
                id=chat_id,
                user_id=None,
                learner_id=learner_id,
                title=title,
                language=language,
                include_personal_context=include_ctx,
            )
        )
        return {
            "data": {
                "session_id": chat_id,
                "learner_id": learner_id,
                "title": title,
                "language": language,
                "include_personal_context": include_ctx,
            }
        }, 201


@chat_api.get("/chat/sessions")
def list_chat_sessions():
    learner_id = _validate_learner(request.args.get("learner_id"))
    with _engine().connect() as conn:
        rows = [
            {
                **dict(r),
                "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
            }
            for r in conn.execute(
                select(
                    db.chats.c.id.label("session_id"),
                    db.chats.c.title,
                    db.chats.c.language,
                    db.chats.c.include_personal_context,
                    db.chats.c.created_at,
                )
                .where(db.chats.c.learner_id == learner_id)
                .order_by(db.chats.c.created_at.desc())
                .limit(50)
            ).mappings()
        ]
        return {"data": rows}


@chat_api.get("/chat/sessions/<session_id>")
def get_chat_session(session_id: str):
    _validate_chat_id(session_id)
    learner_id = request.args.get("learner_id")
    with _engine().connect() as conn:
        row = _authorize_chat(conn, session_id, learner_id)
        msgs = [
            {
                "message_id": m["id"],
                "role": m["role"],
                "text": m["body"],
                "citations": m["citations"],
                "metadata": m["metadata_json"],
                "created_at": m["created_at"].isoformat() if hasattr(m["created_at"], "isoformat") else str(m["created_at"]),
            }
            for m in conn.execute(
                select(db.messages).where(db.messages.c.session_id == session_id).order_by(db.messages.c.created_at, db.messages.c.id)
            ).mappings()
        ]
        return {
            "data": {
                "session_id": row["id"],
                "learner_id": row["learner_id"],
                "title": row["title"],
                "language": row["language"],
                "messages": msgs,
            }
        }


@chat_api.post("/chat/sessions/<session_id>/message")
def post_chat_message(session_id: str):
    _validate_chat_id(session_id)
    payload = request.get_json(silent=True) or {}
    learner_id = payload.get("learner_id")
    message_text = str(payload.get("message", "")).strip()
    if not message_text:
        raise BadRequest("message cannot be empty.")
    if len(message_text) > _MAX_MSG_CHARS:
        raise BadRequest(f"message exceeds {_MAX_MSG_CHARS} characters.")

    with _engine().begin() as conn:
        row = _authorize_chat(conn, session_id, learner_id)
        language = _validate_language(payload.get("language")) if payload.get("language") else row["language"]

        recent = [
            {"role": m["role"], "text": m["body"][:400]}
            for m in conn.execute(
                select(db.messages.c.role, db.messages.c.body)
                .where(db.messages.c.session_id == session_id)
                .order_by(db.messages.c.created_at.desc())
                .limit(6)
            ).mappings()
        ]
        recent.reverse()

        copilot_mode = str(payload.get("copilot_mode", "learner")).strip().lower() or "learner"
        if copilot_mode not in {"learner", "recruiter", "reviewer"}:
            raise BadRequest("Invalid copilot_mode; allowed: learner, recruiter, reviewer.")

        user = current_auth_user()
        is_prod = os.environ.get("BEYOND_BINARY_ENV", "development").strip().lower() == "production"
        if copilot_mode == "recruiter":
            if user is not None or is_prod:
                enforce_recruiter_ownership(payload.get("recruiter_id"))
        elif copilot_mode == "reviewer":
            if user is not None or is_prod:
                require_admin_or_issuer_token(require_mfa_in_prod=False)

        compare_learner_id = payload.get("compare_learner_id")
        if compare_learner_id and not _LEARNER_RE.fullmatch(str(compare_learner_id)):
            raise BadRequest("Invalid compare_learner_id.")
        # Enforce consent / discoverable check when comparing another learner in recruiter copilot
        if copilot_mode == "recruiter":
            disc_target = conn.execute(
                select(db.learner_preferences.c.discoverable)
                .where(db.learner_preferences.c.learner_id == row["learner_id"])
            ).scalar_one_or_none()
            if disc_target is False:
                raise Forbidden("Candidate has not opted into recruitment discovery.")
            if compare_learner_id:
                disc_cmp = conn.execute(
                    select(db.learner_preferences.c.discoverable)
                    .where(db.learner_preferences.c.learner_id == compare_learner_id)
                ).scalar_one_or_none()
                if disc_cmp is False:
                    compare_learner_id = None

        user_msg_id = f"MSG-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.messages.insert().values(
                id=user_msg_id,
                session_id=session_id,
                role="user",
                body=message_text,
                citations=[],
                metadata_json={"language": language, "copilot_mode": copilot_mode},
            )
        )

        reply = generate_grounded_reply(
            conn,
            learner_id=row["learner_id"],
            message=message_text,
            language=language,
            include_personal_context=bool(row["include_personal_context"]),
            recent_history=recent,
            copilot_mode=copilot_mode,
            compare_learner_id=compare_learner_id,
            blind_review=bool(payload.get("blind_review", True)),
        )

        asst_msg_id = f"MSG-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.messages.insert().values(
                id=asst_msg_id,
                session_id=session_id,
                role="assistant",
                body=reply["answer"],
                citations=reply["citations"],
                metadata_json={
                    "retrieval_mode": reply["retrieval_mode"],
                    "generation_mode": reply["generation_mode"],
                    "model": reply["model"],
                    "suggested_actions": reply["suggested_actions"],
                },
            )
        )
        return {"data": {"message_id": asst_msg_id, **reply}}


@chat_api.delete("/chat/sessions/<session_id>")
def delete_chat_session(session_id: str):
    _validate_chat_id(session_id)
    learner_id = request.args.get("learner_id")
    if not learner_id and request.is_json:
        learner_id = (request.get_json(silent=True) or {}).get("learner_id")
    with _engine().begin() as conn:
        _authorize_chat(conn, session_id, learner_id)
        conn.execute(delete(db.messages).where(db.messages.c.session_id == session_id))
        conn.execute(delete(db.chats).where(db.chats.c.id == session_id))
        return {"data": {"deleted": True, "session_id": session_id}}


@chat_api.get("/rag/status")
def rag_status():
    with _engine().connect() as conn:
        doc_count = conn.scalar(select(func.count()).select_from(db.documents)) or 0
        chunk_count = conn.scalar(select(func.count()).select_from(db.chunks)) or 0
        emb_count = conn.scalar(select(func.count()).select_from(db.chunks).where(db.chunks.c.embedding.is_not(None))) or 0
        by_type = dict(
            conn.execute(select(db.documents.c.source_type, func.count()).group_by(db.documents.c.source_type)).all()
        )
        return {
            "data": {
                "index_version": INDEX_VERSION,
                "documents_count": doc_count,
                "chunks_count": chunk_count,
                "embedded_chunks_count": emb_count,
                "documents_by_type": by_type,
                "embedding_provider": EmbeddingProvider.status(),
            }
        }


@chat_api.post("/rag/reindex")
def rag_reindex():
    _require_admin()
    with _engine().begin() as conn:
        summary = reindex_knowledge_base(conn)
        return {"data": summary}
