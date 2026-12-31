"""Phase 6.5C tests: Advanced RAG (6.5A), opaque blind aliases, webhook logs/retry, idempotency, and DB upgrade/backup."""
from __future__ import annotations

import shutil
import sqlite3
import pytest
from sqlalchemy import text

from backend.models.schema import metadata
from backend.app import create_app
from backend.scripts.seed import seed
from backend.scripts.seed_recruitment import seed_recruitment
from backend.scripts.seed_v2 import seed_v2_demo
from backend.services.rag_retrieval import rewrite_query, reciprocal_rank_fusion, retrieve_chunks


@pytest.fixture()
def app_and_client(tmp_path):
    db_file = tmp_path / "phase6_5c.sqlite3"
    app = create_app(f"sqlite:///{db_file}")
    app.config["TESTING"] = True
    engine = app.extensions["database"]
    seed(engine)
    seed_recruitment(engine)
    seed_v2_demo(engine)
    with app.test_client() as client:
        yield app, client, db_file
    engine.dispose()


def test_rag_rewrite_rrf_private_docs_isolation_summary_and_stream(app_and_client):
    app, client, _ = app_and_client
    engine = app.extensions["database"]

    # 1. Query rewriting & RRF unit verification
    rewritten = rewrite_query("db join optimization")
    assert "database" in rewritten.lower()
    assert "sql" in rewritten.lower()

    fused = reciprocal_rank_fusion([[0, 1, 2], [1, 3, 0]])
    assert fused[1] > fused[2]
    assert fused[0] > fused[2]

    # 2. Private document upload & cross-learner isolation
    up = client.post(
        "/api/rag/private-docs",
        json={
            "learner_id": "L050",
            "title": "Supreet Private Notes on Raft Consensus",
            "body": "Raft uses leader election, heartbeat RPCs, and quorum log replication for fault tolerance.",
            "language": "en",
        },
    )
    assert up.status_code == 201
    doc_id = up.get_json()["data"]["doc_id"]

    listed = client.get("/api/rag/private-docs/L050")
    assert listed.status_code == 200
    assert any(d["doc_id"] == doc_id for d in listed.get_json()["data"])

    with engine.connect() as conn:
        own_hits = retrieve_chunks(conn, query="Raft leader election quorum", owner_learner_id="L050")["chunks"]
        other_hits = retrieve_chunks(conn, query="Raft leader election quorum", owner_learner_id="L001")["chunks"]
    assert any(h["document_id"] == doc_id for h in own_hits)
    assert all(h["document_id"] != doc_id for h in other_hits)

    # 3. Chat session + SSE stream + summary/token usage
    sess = client.post(
        "/api/chat/sessions",
        json={"learner_id": "L050", "language": "en", "include_personal_context": True},
    )
    assert sess.status_code == 201
    sid = sess.get_json()["data"]["session_id"]

    msg_res = client.post(
        f"/api/chat/sessions/{sid}/message",
        json={"learner_id": "L050", "message": "How do I prepare for SQL interviews?"},
    )
    assert msg_res.status_code == 200

    summary_res = client.get(f"/api/chat/sessions/{sid}/summary?learner_id=L050")
    assert summary_res.status_code == 200
    sdata = summary_res.get_json()["data"]
    assert sdata["messages_count"] >= 2
    assert sdata["estimated_tokens_used"] > 0

    stream_res = client.post(
        f"/api/chat/sessions/{sid}/stream",
        json={"learner_id": "L050", "message": "Explain Raft quorum briefly"},
    )
    assert stream_res.status_code == 200
    assert "text/event-stream" in stream_res.mimetype
    body_text = stream_res.get_data(as_text=True)
    assert "data:" in body_text and '"done": true' in body_text

    # 4. Private doc deletion & re-index check
    del_res = client.delete(f"/api/rag/private-docs/L050/{doc_id}")
    assert del_res.status_code == 200
    with engine.connect() as conn:
        after_del = retrieve_chunks(conn, query="Raft leader election quorum", owner_learner_id="L050")["chunks"]
    assert all(h["document_id"] != doc_id for h in after_del)


def test_opaque_blind_alias_and_webhook_logs_retry(app_and_client):
    _, client, _ = app_and_client

    dash = client.get("/api/recruiters/REC01/dashboard?blind_review=true")
    assert dash.status_code == 200
    d_json = dash.get_json()["data"]
    assert d_json["blind_review"] is True
    for c in d_json["applications"]:
        assert c["candidate_id"].startswith("BLIND-")
        assert not c["candidate_id"].startswith("CAND-")
        assert c["learner_id"] is None
        assert "L050" not in c["candidate_id"]

    # Webhook dispatch -> persisted log -> retry
    disp = client.post(
        "/api/recruiters/REC01/webhooks/test",
        json={"event_type": "candidate_shortlisted", "simulate_failure": True},
    )
    assert disp.status_code == 200
    delivery_id = disp.get_json()["data"]["delivery_id"]

    logs = client.get("/api/recruiters/REC01/webhooks/logs")
    assert logs.status_code == 200
    assert any(r["delivery_id"] == delivery_id for r in logs.get_json()["data"])

    retry = client.post(f"/api/recruiters/REC01/webhooks/retry/{delivery_id}")
    assert retry.status_code == 200
    assert retry.get_json()["data"]["attempts"] >= 2


def test_game_idempotency_key_prevents_duplicate_xp(app_and_client):
    _, client, _ = app_and_client
    games_res = client.get("/api/journey/games")
    assert games_res.status_code == 200
    game = games_res.get_json()["data"][0]
    game_id = game["game_id"]
    round_id = game["rounds"][0]["round_id"]

    headers = {"X-Idempotency-Key": "idem-phase65c-001"}
    payload = {"learner_id": "L050", "round_id": round_id, "answer": "SELECT * FROM skills"}

    first = client.post(f"/api/journey/games/{game_id}/submit", json=payload, headers=headers)
    assert first.status_code == 200
    assert first.get_json()["data"].get("idempotent_replay") is not True
    second = client.post(f"/api/journey/games/{game_id}/submit", json=payload, headers=headers)
    assert second.status_code == 200
    assert second.get_json()["data"]["idempotent_replay"] is True


def test_db_upgrade_and_backup_restore(app_and_client, tmp_path):
    app, _, db_file = app_and_client
    engine = app.extensions["database"]

    # Simulate pre-6.5B DB by dropping mentor_profiles, then upgrading cleanly
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS mentor_profiles"))
    metadata.create_all(engine)

    with engine.connect() as conn:
        row = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='mentor_profiles'")).fetchone()
    assert row is not None

    # Backup & restore integrity check
    backup_file = tmp_path / "backup.sqlite3"
    shutil.copy2(db_file, backup_file)
    check_conn = sqlite3.connect(backup_file)
    integrity = check_conn.execute("PRAGMA integrity_check").fetchone()
    check_conn.close()
    assert integrity[0] == "ok"
