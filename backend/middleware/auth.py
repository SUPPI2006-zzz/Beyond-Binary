"""Strict JWT verification middleware for Neon Auth and Supabase Auth with server-managed RBAC."""
from __future__ import annotations

import functools
import hmac
import os
import uuid
from typing import Any

import jwt
from flask import current_app, g, request
from jwt import PyJWKClient
from sqlalchemy import select
from werkzeug.exceptions import Forbidden, Unauthorized

from backend.models import schema as db


def _get_auth_provider(token: str | None = None) -> str:
    """Determine which configured auth provider to verify against."""
    neon_auth_url = os.environ.get("NEON_AUTH_BASE_URL", "").strip().rstrip("/")
    neon_jwks = os.environ.get("NEON_AUTH_JWKS_URL", "").strip()
    supabase_jwks = os.environ.get("SUPABASE_JWKS_URL", "").strip()
    supabase_secret = os.environ.get("SUPABASE_JWT_SECRET", "").strip()
    supabase_issuer = os.environ.get("SUPABASE_JWT_ISSUER", "").strip().rstrip("/")

    neon_ok = bool(neon_auth_url and neon_jwks)
    supabase_ok = bool(supabase_jwks or supabase_secret)

    if neon_ok and supabase_ok:
        if token:
            try:
                unverified_claims = jwt.decode(token, options={"verify_signature": False})
                iss = str(unverified_claims.get("iss") or "").strip().rstrip("/")
                if supabase_issuer and iss == supabase_issuer:
                    return "supabase"
                if iss == neon_auth_url:
                    return "neon"
            except jwt.InvalidTokenError:
                pass
        if supabase_secret and not supabase_jwks:
            return "supabase"
        return "neon"
    if neon_ok:
        return "neon"
    if supabase_ok:
        return "supabase"
    return "none"


def _allowed_algorithms(provider: str | None = None) -> list[str]:
    """Get allowed JWT algorithms based on auth provider."""
    provider = provider or _get_auth_provider()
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

    provider = _get_auth_provider(token)
    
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
    allowed = _allowed_algorithms(provider)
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
        learner_id = conn.execute(
            select(db.learners.c.id).where(db.learners.c.user_id == user_id)
        ).scalar_one_or_none()
        rec_row = conn.execute(
            select(db.recruiters.c.id, db.recruiters.c.org_id).where(db.recruiters.c.user_id == user_id)
        ).mappings().one_or_none()
        officer_id = conn.execute(
            select(db.placement_officers.c.id).where(db.placement_officers.c.user_id == user_id)
        ).scalar_one_or_none()

        base = dict(row) if row else {}
        if not base and not learner_id and not rec_row and not officer_id:
            return None
        return {
            **base,
            "learner_id": learner_id,
            "recruiter_id": rec_row["id"] if rec_row else None,
            "org_id": rec_row["org_id"] if rec_row else None,
            "officer_id": officer_id,
        }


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


def authenticate_request(*, required: bool = True) -> dict[str, Any] | None:
    """Verify Bearer JWT, reject suspended accounts, and populate server-managed g.auth_user."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        if required:
            _log_auth_failure("missing_bearer_token")
            raise Unauthorized("Bearer authentication token required.")
        return None

    token = auth_header[7:].strip()
    try:
        claims = verify_bearer_token(token)
    except Unauthorized as exc:
        _log_auth_failure(str(exc.description))
        raise

    user_id = claims["sub"]
    account = _load_server_account(user_id)
    if account is not None and account.get("status") == "suspended":
        _log_auth_failure("account_suspended", user_id=user_id)
        raise Forbidden("Account is suspended.")

    # NEVER trust editable user_metadata.role — strictly use server-managed DB role
    server_role = account.get("role") if (account and account.get("role")) else "learner"
    g.auth_user = {
        "user_id": user_id,
        "email": claims.get("email"),
        "role": server_role,
        "aal": claims.get("aal", "aal1"),
        "session_id": claims.get("session_id"),
        "email_verified": bool(account.get("email_verified")) if (account and "email_verified" in account) else bool(claims.get("email_confirmed_at")),
        "account_status": account.get("status", "active") if account else "active",
        "learner_id": account.get("learner_id") if account else None,
        "recruiter_id": account.get("recruiter_id") if account else None,
        "org_id": account.get("org_id") if account else None,
        "officer_id": account.get("officer_id") if account else None,
    }
    return g.auth_user


def current_auth_user() -> dict[str, Any] | None:
    return getattr(g, "auth_user", None)


def enforce_learner_ownership(learner_id: str) -> None:
    """When authenticated (always in production), restrict learner resources to the owner or admin."""
    user = current_auth_user()
    if user is None:
        return
    if user["role"] == "admin":
        return
    if user["role"] != "learner":
        _log_auth_failure(f"learner_resource_role_denied:{user['role']}", user_id=user["user_id"])
        raise Forbidden("Learner or administrator role required.")
    allowed_ids = {i for i in (user.get("learner_id"), user.get("user_id")) if i}
    if learner_id not in allowed_ids:
        _log_auth_failure("cross_learner_access_denied", user_id=user["user_id"])
        raise Forbidden("Access denied: resource belongs to another learner.")


def enforce_recruiter_ownership(recruiter_id: str | None = None, *, org_id: str | None = None) -> None:
    """When authenticated (always in production), restrict recruiter resources to owning recruiter/org or admin."""
    user = current_auth_user()
    if user is None:
        return
    if user["role"] == "admin":
        return
    if user["role"] != "recruiter":
        _log_auth_failure(f"recruiter_resource_role_denied:{user['role']}", user_id=user["user_id"])
        raise Forbidden("Recruiter or administrator role required.")
    if recruiter_id is not None and user.get("recruiter_id") != recruiter_id:
        _log_auth_failure("cross_recruiter_access_denied", user_id=user["user_id"])
        raise Forbidden("Access denied: resource belongs to another recruiter.")
    if org_id is not None and user.get("org_id") != org_id:
        _log_auth_failure("cross_organization_access_denied", user_id=user["user_id"])
        raise Forbidden("Access denied: resource belongs to another organization.")


def enforce_placement_officer() -> None:
    """When authenticated (always in production), require admin or registered placement officer."""
    user = current_auth_user()
    if user is None:
        return
    if user["role"] == "admin" or user.get("officer_id"):
        return
    _log_auth_failure("placement_officer_role_denied", user_id=user["user_id"])
    raise Forbidden("Placement officer or administrator authorization required.")


def require_admin_or_issuer_token(*, require_mfa_in_prod: bool = True) -> str:
    """Enforce either admin JWT (aal2 in production) or constant-time X-Issuer-Admin-Token."""
    user = current_auth_user() or authenticate_request(required=False)
    is_prod = os.environ.get("BEYOND_BINARY_ENV", "development").strip().lower() == "production"
    if user is not None:
        if user["role"] == "admin":
            if is_prod and require_mfa_in_prod and user.get("aal") != "aal2":
                _log_auth_failure("mfa_aal2_required", user_id=user["user_id"])
                raise Forbidden("Multi-factor authentication (aal2) is required.")
            return user["user_id"]
        _log_auth_failure(f"privileged_mutation_role_denied:{user['role']}", user_id=user["user_id"])
        raise Forbidden("Administrator or authorized reviewer permissions required.")

    expected = os.environ.get("ISSUER_ADMIN_TOKEN", "").strip()
    if not expected:
        if is_prod:
            raise Unauthorized("Administrator authentication required.")
        expected = "dev-issuer-admin-token"
    provided = request.headers.get("X-Issuer-Admin-Token", "").strip()
    if provided and hmac.compare_digest(provided, expected):
        return "issuer-admin-token"
    _log_auth_failure("missing_privileged_admin_auth")
    raise Forbidden("Authorized administrator or reviewer token required.")


def require_auth(fn):
    """Require a valid verified JWT and active (non-suspended) server account."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        authenticate_request(required=True)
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
