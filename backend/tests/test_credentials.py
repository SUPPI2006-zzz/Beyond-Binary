"""Phase 5 tests: Ed25519 Digital Credentials, Eligibility, Tamper Detection, Revocation & QR."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.services.crypto_keys import canonical_json_bytes, generate_ed25519_keypair, load_or_init_issuer_key


@pytest.fixture(scope="module")
def env_keys(tmp_path_factory):
    key_dir = tmp_path_factory.mktemp("keys")
    key_path = key_dir / "test_issuer_ed25519.pem"
    priv_pem, _ = generate_ed25519_keypair()
    key_path.write_bytes(priv_pem)
    return key_path


@pytest.fixture(scope="module")
def db_path(tmp_path_factory):
    return tmp_path_factory.mktemp("db_p5") / "test_p5.sqlite"


@pytest.fixture(scope="module")
def app(db_path, env_keys):
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("ISSUER_PRIVATE_KEY_PATH", str(env_keys))
        mp.setenv("ISSUER_ADMIN_TOKEN", "test-admin-secret")
        application = create_app(f"sqlite:///{db_path}")
        seed(application.extensions["database"])
        yield application
        application.extensions["database"].dispose()


def _seed_confirmed_objective_evidence(app, learner_id: str, skill_id: str = "S01"):
    """Insert 2 confirmed objective assessment records (I001, I002) via real API/DB."""
    client = app.test_client()
    with app.extensions["database"].begin() as conn:
        # Ensure L040 has 2 confirmed objective evidence records for S01
        import uuid
        sid = f"AS-{uuid.uuid4().hex[:12]}"
        conn.execute(
            db.sessions.insert().values(
                id=sid, learner_id=learner_id, language="en", target_role_id="J01",
                target_skill_id=skill_id, mode="quick", max_challenges=5, status="completed",
                expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
                state_json={},
            )
        )
        for idx, item_id in enumerate(("I001", "I002"), start=1):
            aid = f"AA-{uuid.uuid4().hex[:12]}"
            atid = f"AT-{uuid.uuid4().hex[:12]}"
            evid = f"EV-{uuid.uuid4().hex[:12]}"
            conn.execute(
                db.assignments.insert().values(
                    id=aid, session_id=sid, ordinal=idx, challenge_id=item_id,
                    source_kind="organizer_item", skill_id=skill_id,
                    challenge_type="predict_output", difficulty=-1.8 + idx * 0.2,
                    selection_reason="test_objective", status="submitted",
                )
            )
            conn.execute(
                db.attempts.insert().values(
                    id=atid, session_id=sid, item_id=item_id, assignment_id=aid,
                    language="en", response="12", score=4.0,
                )
            )
            conn.execute(
                db.feedback.insert().values(
                    id=f"AF-{uuid.uuid4().hex[:12]}", attempt_id=atid,
                    rubric={"score": 4, "evaluation_method": "deterministic_objective", "review_status": "evaluated"},
                    evaluator_version="bb-eval-v1.0",
                )
            )
            conn.execute(
                db.evidence.insert().values(
                    id=evid, attempt_id=atid, skill_id=skill_id, level=2,
                    confidence=0.85, evidence_count=idx, explanation="Confirmed objective item.",
                )
            )
        conn.execute(
            db.learner_skills.insert().values(
                id=f"LSP-{uuid.uuid4().hex[:12]}", learner_id=learner_id, skill_id=skill_id,
                estimated_level=2, confidence=0.85, evidence_count=2,
                explanation="Estimated Level 2 from 2 confirmed objective assessments.",
            )
        )
    return client


def test_key_generation_canonical_serialization_and_persistence(db_path, env_keys, monkeypatch):
    monkeypatch.setenv("ISSUER_PRIVATE_KEY_PATH", str(env_keys))
    k1 = load_or_init_issuer_key(key_path=env_keys)
    k2 = load_or_init_issuer_key(key_path=env_keys)
    assert k1.public_key_pem == k2.public_key_pem

    p1 = {"b": 2, "a": 1}
    p2 = {"a": 1, "b": 2}
    assert canonical_json_bytes(p1) == canonical_json_bytes(p2)


def test_eligibility_exclusions(app):
    client = app.test_client()

    # Resume claim alone does NOT qualify
    client.post("/api/resumes/analyze-text", json={"learner_id": "L041", "target_role_id": "J01", "text": "Skills\nPython, SQL"})
    # Provisional fallback assessment alone does NOT qualify
    st = client.post("/api/assessments/start", json={"learner_id": "L041", "skill_id": "S01", "mode": "quick"})
    sid = st.json["data"]["session_id"]
    ch = st.json["data"]["next_challenge"]
    client.post(
        f"/api/assessments/{sid}/submit",
        json={"learner_id": "L041", "item_id": ch["item_id"], "response": "Loop sums 2+4+6=12 and returns 0 for empty."},
    )

    elig = client.get("/api/credentials/eligibility/L041")
    assert elig.status_code == 200
    assert elig.json["data"]["eligible_count"] == 0

    issue_fail = client.post("/api/credentials/issue", json={"learner_id": "L041", "skill_id": "S01"})
    assert issue_fail.status_code == 422


def test_issue_verify_tamper_detection_qr_download_and_restart_persistence(app, db_path, env_keys, monkeypatch):
    client = _seed_confirmed_objective_evidence(app, "L040", "S01")

    # 1. Confirm eligibility
    elig = client.get("/api/credentials/eligibility/L040")
    assert elig.status_code == 200
    assert elig.json["data"]["eligible_count"] == 1

    # 2. Issue credential
    issue = client.post("/api/credentials/issue", json={"learner_id": "L040", "skill_id": "S01"})
    assert issue.status_code == 201
    cred_data = issue.json["data"]
    cid = cred_data["credential_id"]
    signed = cred_data["signed_credential"]

    # Duplicate issuance is idempotent (200)
    dup = client.post("/api/credentials/issue", json={"learner_id": "L040", "skill_id": "S01"})
    assert dup.status_code == 200 and dup.json["meta"]["duplicate"] is True

    # 3. Public verification URL & GET /api/verify/{id}
    ver_get = client.get(f"/api/verify/{cid}")
    assert ver_get.status_code == 200
    assert ver_get.json["data"]["valid"] is True
    assert ver_get.json["data"]["status"] == "valid_and_active"
    assert "PRIVATE KEY" not in json.dumps(ver_get.json)

    # 4. POST /api/verify with original signed credential
    ver_post = client.post("/api/verify", json=signed)
    assert ver_post.status_code == 200 and ver_post.json["data"]["status"] == "valid_and_active"

    # 5. Tamper detection: modify proficiency_level, learner_id, evidence_digest, untrusted key, schema, malformed
    tampered_level = {**signed, "proficiency_level": 4}
    assert client.post("/api/verify", json=tampered_level).json["data"]["status"] == "invalid_signature"

    tampered_learner = {**signed, "learner_id": "L999"}
    assert client.post("/api/verify", json=tampered_learner).json["data"]["status"] == "invalid_signature"

    tampered_ev = {**signed, "evidence_digest": "0" * 64}
    assert client.post("/api/verify", json=tampered_ev).json["data"]["status"] == "invalid_signature"

    untrusted = {**signed, "public_key_id": "untrusted-key-99"}
    assert client.post("/api/verify", json=untrusted).json["data"]["status"] == "unknown_issuer"

    bad_schema = {**signed, "schema_version": "bb-cred-v9.9"}
    assert client.post("/api/verify", json=bad_schema).json["data"]["status"] == "unsupported_schema"

    assert client.post("/api/verify", json={"credential_id": "CRED-1"}).json["data"]["status"] == "malformed_credential"

    # 6. QR code PNG & SVG + Downloadable JSON + Public Keys (no private key exposed)
    qr_png = client.get(f"/api/credentials/{cid}/qr?format=png")
    assert qr_png.status_code == 200 and qr_png.mimetype == "image/png" and qr_png.data.startswith(b"\x89PNG")

    qr_svg = client.get(f"/api/credentials/{cid}/qr?format=svg")
    assert qr_svg.status_code == 200 and b"<svg" in qr_svg.data

    dl = client.get(f"/api/credentials/{cid}/download")
    assert dl.status_code == 200 and "attachment" in dl.headers.get("Content-Disposition", "")
    assert "PRIVATE KEY" not in dl.data.decode("utf-8")

    pkeys = client.get("/api/issuer/public-keys")
    assert pkeys.status_code == 200 and "PRIVATE KEY" not in json.dumps(pkeys.json)

    passport = client.get("/api/learners/L040/credentials")
    assert passport.status_code == 200 and len(passport.json["data"]["verified_credentials"]) == 1

    # 7. Restart simulation: new Flask app instance loads persisted key and verifies old credential!
    monkeypatch.setenv("ISSUER_PRIVATE_KEY_PATH", str(env_keys))
    app2 = create_app(f"sqlite:///{db_path}")
    try:
        c2 = app2.test_client()
        assert c2.get(f"/api/verify/{cid}").json["data"]["status"] == "valid_and_active"
    finally:
        app2.extensions["database"].dispose()


def test_revocation_and_expiration(app):
    client = _seed_confirmed_objective_evidence(app, "L042", "S01")
    issue = client.post("/api/credentials/issue", json={"learner_id": "L042", "skill_id": "S01"})
    cid = issue.json["data"]["credential_id"]
    signed = issue.json["data"]["signed_credential"]

    # Unauthorized revocation rejected
    assert client.post(f"/api/credentials/{cid}/revoke", json={"reason": "hack"}).status_code == 403

    # Authorized revocation succeeds
    rev = client.post(
        f"/api/credentials/{cid}/revoke",
        headers={"X-Issuer-Admin-Token": "test-admin-secret"},
        json={"reason": "Superseded by reassessment"},
    )
    assert rev.status_code == 200 and rev.json["data"]["revoked"] is True

    # Revoked credential remains cryptographically authentic (signature_valid=True) but inactive (status='revoked')
    ver = client.get(f"/api/verify/{cid}").json["data"]
    assert ver["valid"] is False
    assert ver["status"] == "revoked"
    assert ver["signature_valid"] is True

    # Expired credential check (signed with past expires_at)
    from backend.services.crypto_keys import sign_payload
    k = load_or_init_issuer_key()
    expired_body = {
        **{x: v for x, v in signed.items() if x != "signature"},
        "expires_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
    }
    expired_cred = {**expired_body, "signature": sign_payload(expired_body, k)}
    exp_ver = client.post("/api/verify", json=expired_cred).json["data"]
    assert exp_ver["valid"] is False and exp_ver["status"] == "expired"
