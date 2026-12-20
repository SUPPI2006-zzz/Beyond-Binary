"""Regression tests for onboarding preferences ownership isolation and Gemini default routing."""
from __future__ import annotations

import time
import jwt

from backend.app import create_app


def _make_token(secret: str, sub: str) -> str:
    now = int(time.time())
    return jwt.encode(
        {"sub": sub, "aud": "authenticated", "iss": "https://test.supabase.co/auth/v1", "iat": now, "exp": now + 600},
        secret,
        algorithm="HS256",
    )


def test_onboarding_preferences_cross_user_isolation(monkeypatch):
    secret = "test-onboarding-jwt-secret-key-32b"
    monkeypatch.setenv("SUPABASE_JWT_SECRET", secret)
    monkeypatch.setenv("SUPABASE_JWT_ISSUER", "https://test.supabase.co/auth/v1")
    monkeypatch.setenv("SUPABASE_JWT_AUDIENCE", "authenticated")
    monkeypatch.setenv("BEYOND_BINARY_ENV", "production")

    app = create_app("sqlite:///:memory:")
    client = app.test_client()

    # 1. Unauthenticated blocked in production
    assert client.get("/api/onboarding/preferences/user-a").status_code == 401
    assert client.put("/api/onboarding/preferences/user-a", json={"profile_id": "beginner"}).status_code == 401

    token_a = _make_token(secret, "user-a")
    token_b = _make_token(secret, "user-b")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 2. User A saves own preferences using /me
    put_a = client.put(
        "/api/onboarding/preferences/me",
        headers=headers_a,
        json={"profile_id": "college_student", "goals": ["campus_placements"], "weekly_hours": 10},
    )
    assert put_a.status_code == 200
    assert put_a.get_json()["data"]["learner_id"] == "user-a"

    # 3. User B cannot read or overwrite User A's preferences
    assert client.get("/api/onboarding/preferences/user-a", headers=headers_b).status_code == 403
    assert client.put(
        "/api/onboarding/preferences/user-a",
        headers=headers_b,
        json={"profile_id": "hacker"},
    ).status_code == 403

    # 4. User A's persisted record remains intact
    get_a = client.get("/api/onboarding/preferences/user-a", headers=headers_a)
    assert get_a.status_code == 200
    assert get_a.get_json()["data"]["profile_id"] == "college_student"


def test_onboarding_catalog_counts():
    app = create_app("sqlite:///:memory:")
    client = app.test_client()
    res = client.get("/api/onboarding/catalog")
    assert res.status_code == 200
    counts = res.get_json()["data"]["counts"]
    assert counts["profiles"] == 8
    assert counts["goals"] == 14
    assert counts["learning_paths"] == 13
    assert counts["curated_roles"] == 21
