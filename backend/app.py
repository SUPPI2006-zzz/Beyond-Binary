import os
from flask import Flask, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException
from backend.config import database_url
from backend.models.schema import connect, metadata
from backend.routes.admin_auth import admin_auth_api
from backend.routes.assessments import assessments_api
from backend.routes.catalog import api
from backend.routes.chat import chat_api
from backend.routes.credentials import credentials_api
from backend.routes.onboarding import onboarding_api
from backend.routes.recruitment import recruitment_api
from backend.routes.resumes import resumes_api
from backend.routes.roadmaps import roadmaps_api


def create_app(url=None):
    app = Flask(__name__, static_folder=None)
    engine = connect(url or database_url())
    metadata.create_all(engine)
    app.extensions["database"] = engine
    env_mode = os.getenv("BEYOND_BINARY_ENV", "development").strip().lower()
    default_cors = "" if env_mode == "production" else "http://localhost:5173,http://127.0.0.1:5173"
    origins = {
        v.strip().rstrip("/")
        for v in os.getenv("CORS_ORIGINS", default_cors).split(",")
        if v.strip() and v.strip() != "*"
    }
    limiter = Limiter(get_remote_address, app=app, default_limits=["120 per minute"],
                      storage_uri=os.getenv("RATELIMIT_STORAGE_URI", "memory://"), headers_enabled=True)
    limiter.limit("30 per minute")(resumes_api)
    limiter.limit("60 per minute")(assessments_api)
    limiter.limit("60 per minute")(roadmaps_api)
    limiter.limit("60 per minute")(credentials_api)
    limiter.limit("60 per minute")(recruitment_api)
    limiter.limit("30 per minute")(chat_api)
    limiter.limit("40 per minute")(admin_auth_api)
    app.register_blueprint(api)
    app.register_blueprint(resumes_api)
    app.register_blueprint(assessments_api)
    app.register_blueprint(roadmaps_api)
    app.register_blueprint(credentials_api)
    app.register_blueprint(onboarding_api)
    app.register_blueprint(recruitment_api)
    app.register_blueprint(chat_api)
    app.register_blueprint(admin_auth_api)

    _PUBLIC_EXACT = {
        "/api/health",
        "/api/auth/validate-registration",
        "/api/issuer/public-keys",
        "/api/verify",
        "/api/chat/status",
        "/api/rag/status",
        "/api/onboarding/catalog",
        "/api/onboarding/recommend",
    }
    _PUBLIC_GET_PREFIXES = (
        "/api/skills",
        "/api/roles",
        "/api/resources",
        "/api/verify",  # Changed from "/api/verify/" to "/api/verify" to match both /api/verify (POST) and /api/verify/* (GET)
        "/api/jobs",
        "/api/analytics/skill-demand",
    )
    _PUBLIC_POST_PREFIXES = (
        "/api/verify",  # Allow POST /api/verify for credential verification
    )

    @app.before_request
    def enforce_production_auth_gate():
        if os.getenv("BEYOND_BINARY_ENV", "development").strip().lower() != "production":
            return None
        if request.method == "OPTIONS":
            return None
        path = request.path
        if path in _PUBLIC_EXACT:
            return None
        if request.method == "GET" and any(path == p.rstrip("/") or path.startswith(p) for p in _PUBLIC_GET_PREFIXES):
            return None
        if request.method == "POST" and any(path == p.rstrip("/") or path.startswith(p) for p in _PUBLIC_POST_PREFIXES):
            return None
        # All other routes require a verified Bearer token in production
        if not path.startswith("/api/admin/") and path not in {"/api/auth/me", "/api/auth/session-event"}:
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return {"error": {"code": 401, "message": "Authentication required in production."}}, 401
            from backend.middleware.auth import verify_bearer_token
            from werkzeug.exceptions import Unauthorized
            try:
                verify_bearer_token(auth_header[7:].strip())
            except Unauthorized as exc:
                return {"error": {"code": 401, "message": str(exc.description)}}, 401
        return None

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        if os.getenv("BEYOND_BINARY_ENV", "development").lower() == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.vary.add("Origin")
        if request.headers.get("Origin") in origins:
            response.headers["Access-Control-Allow-Origin"] = request.headers["Origin"]
            response.headers["Access-Control-Allow-Methods"] = "GET, HEAD, POST, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Issuer-Admin-Token, X-Request-Id"
        return response

    @app.errorhandler(HTTPException)
    def http_error(error):
        response = error.get_response()
        response.data = app.json.dumps({"error": {"code": error.code, "message": error.name}})
        response.content_type = "application/json"
        return response

    @app.errorhandler(Exception)
    def internal_error(error):
        app.logger.exception("API request failed")
        return {"error": {"code": 500, "message": "Internal Server Error"}}, 500

    return app
