"""Strict JWT verification middleware for Neon Auth and Supabase Auth with server-managed RBAC."""
from __future__ import annotations

import functools
import os
import uuid
from typing import Any

import jwt
from flask import current_app, g, request
from jwt import PyJWKClient
from sqlalchemy import select
from werkzeug.exceptions import Forbidden, Unauthorized

from backend.models import schema as db


def _get_auth_provider() -> str:
    """Determine which auth provider is configured."""
    neon_auth_url = os.environ.get("NEON_AUTH_BASE_URL", "").strip()
    neon_jwks = os.environ.get("NEON_AUTH_JWKS_URL", "").strip()
    supabase_jwks = os.environ.get("SUPABASE_JWKS_URL", "").strip()
    supabase_secret = os.environ.get("SUPABASE_JWT_SECRET", "").strip()
    
    if neon_auth_url and neon_jwks:
        return "neon"
    elif supabase_jwks or supabase_secret:
        return "supabase"
    return "none"


def _allowed_algorithms() -> list[str]:
    """Get allowed JWT algorithms based on auth provider."""
    provider = _get_auth_provider()
    if provider == "neon":
        # Neon Better Auth uses RS256 by default
        return ["RS256", "ES256"]
    elif provider == "supabase":
        if os.environ.get("SUPABASE_JWT_SECRET", "").strip():
            return ["HS256"]
        return ["RS256", "ES256"]
    return ["RS256", "ES256", "HS256"]


def verify_bearer_token(token: str) -> dict[str, Any]:
    """
    Cryptographically verify JWT from Neon Auth or Supabase Auth.
    Never accepts unsigned JWTs, algorithm substitution, or arbitrary issuer keys.
    """
    if not token or token.count(".") != 2:
        raise Unauthorized("Malformed authentication token.")

    provider = _get_auth_provider()
    
    if provider == "none":
        raise Unauthorized("Authentication provider is not configured on the server.")

    # Get provider-specific configuration
    if provider == "neon":
        jwks_url = os.environ.get("NEON_AUTH_JWKS_URL", "").strip()
        issuer = os.environ.get("NEON_AUTH_BASE_URL", "").strip().rstrip("/")
        audience = None  # Neon Auth doesn't use aud claim by default
        jwt_secret = None
    else:  # supabase
        jwks_url = os.environ.get("SUPABASE_JWKS_URL", "").strip()
        issuer = os.environ.get("SUPABASE_JWT_ISSUER", "").strip()
        audience = os.environ.get("SUPABASE_JWT_AUDIENCE", "authenticated").strip()
        jwt_secret = os.environ.get("SUPABASE_JWT_SECRET", "").strip()

    if not jwt_secret and not jwks_url:
        raise Unauthorized(f"Authentication provider ({provider}) is not fully configured.")

    # Verify algorithm
    header = jwt.get_unverified_header(token)
    alg = header.get("alg")
    allowed = _allowed_algorithms()
    if alg not in allowed:
        raise Unauthorized(f"Disallowed JWT signing algorithm '{alg}'.")

    # Decode and verify
    options = {
        "require": ["exp", "sub"],
        "verify_aud": bool(audience),
        "verify_iss": bool(issuer),
    }
    
    try:
        if jwt_secret:
            # HS256 with shared secret (Supabase)
            claims = jwt.decode(
                token,
                jwt_secret,
                algorithms=allowed,
                audience=audience or None,
                issuer=issuer or None,
                options=options,
            )
        else:
            # RS256/ES256 with JWKS (Neon Auth or Supabase)
            jwk_client = PyJWKClient(jwks_url, cache_keys=True, timeout=10)
            signing_key = jwk_client.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=allowed,
                audience=audience or None,
                issuer=issuer or None,
                options=options,
            )
    except jwt.ExpiredSignatureError as exc:
        raise Unauthorized("Authentication token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise Unauthorized(f"Invalid authentication token: {str(exc)}") from exc

    # Validate subject
    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub.strip():
        raise Unauthorized("Token subject (sub) is missing or invalid.")
    
    # Add provider info to claims
    claims["_auth_provider"] = provider
    return claims


def _load_server_account(user_id: str) -> dict[str, Any] | None:
    engine = current_app.extensions["database"]
    with engine.connect() as conn:
        row = conn.execute(
            select(
                db.account_statuses.c.user_id,
                db.account_statuses.c.email,
                db.account_statuses.c.role,
                db.account_statuses.c.status,
                db.account_statuses.c.email_verified,
            ).where(db.account_statuses.c.user_id == user_id)
        ).mappings().one_or_none()
        return dict(row) if row else None


def _log_auth_failure(reason: str, user_id: str | None = None) -> None:
    try:
        engine = current_app.extensions["database"]
        with engine.begin() as conn:
            conn.execute(
                db.auth_events.insert().values(
                    id=f"AE-{uuid.uuid4().hex[:12]}",
                    user_id=user_id,
                    event_key=f"fail-{uuid.uuid4().hex}",
                    event_type="auth_authorization_failed",
                    outcome="denied",
                    correlation_id=request.headers.get("X-Request-Id") or uuid.uuid4().hex[:12],
                    metadata_json={"path": request.path, "reason": reason[:120]},
                )
            )
    except Exception:
        pass


def require_auth(fn):
    """Require a valid verified Supabase JWT and active (non-suspended) server account."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            _log_auth_failure("missing_bearer_token")
            raise Unauthorized("Bearer authentication token required.")
        token = auth_header[7:].strip()
        try:
            claims = verify_bearer_token(token)
        except Unauthorized as exc:
            _log_auth_failure(str(exc.description))
            raise

        user_id = claims["sub"]
        account = _load_server_account(user_id)
        if account is not None and account["status"] == "suspended":
            _log_auth_failure("account_suspended", user_id=user_id)
            raise Forbidden("Account is suspended.")

        # NEVER trust editable user_metadata.role — strictly use server-managed DB role
        server_role = account["role"] if account else "learner"
        g.auth_user = {
            "user_id": user_id,
            "email": claims.get("email"),
            "role": server_role,
            "aal": claims.get("aal", "aal1"),
            "session_id": claims.get("session_id"),
            "email_verified": bool(account["email_verified"]) if account else bool(claims.get("email_confirmed_at")),
            "account_status": account["status"] if account else "active",
        }
        return fn(*args, **kwargs)
    return wrapper


def require_role(*allowed_roles: str, require_mfa: bool = False):
    """Enforce trusted server-managed RBAC and optional MFA (`aal2`) assurance."""
    def decorator(fn):
        @require_auth
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            user = g.auth_user
            if user["role"] not in allowed_roles:
                _log_auth_failure(f"role_denied:{user['role']}", user_id=user["user_id"])
                raise Forbidden("Insufficient permissions for this resource.")
            if require_mfa and user.get("aal") != "aal2":
                _log_auth_failure("mfa_aal2_required", user_id=user["user_id"])
                raise Forbidden("Multi-factor authentication (aal2) is required for administrator access.")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
