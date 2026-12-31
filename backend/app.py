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
from backend.routes.claims import claims_api
from backend.routes.credentials import credentials_api
from backend.routes.innovations import innovations_api
from backend.routes.integrity import integrity_api
from backend.routes.interviews import interviews_api
from backend.routes.journey import journey_api
from backend.routes.mentor import mentor_api
from backend.routes.onboarding import onboarding_api
from backend.routes.placement import placement_api
from backend.routes.privacy_notifications import privacy_notifications_api
from backend.routes.recruitment import recruitment_api
from backend.routes.recruitment_pro import recruitment_pro_api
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
    limiter.limit("60 per minute")(recruitment_pro_api)
    limiter.limit("40 per minute")(claims_api)
    limiter.limit("40 per minute")(interviews_api)
    limiter.limit("60 per minute")(integrity_api)
    limiter.limit("60 per minute")(journey_api)
    limiter.limit("60 per minute")(placement_api)
    limiter.limit("60 per minute")(innovations_api)
    limiter.limit("60 per minute")(privacy_notifications_api)
    limiter.limit("30 per minute")(chat_api)
    limiter.limit("60 per minute")(mentor_api)
    limiter.limit("40 per minute")(admin_auth_api)
    app.register_blueprint(api)
    app.register_blueprint(resumes_api)
    app.register_blueprint(assessments_api)
    app.register_blueprint(roadmaps_api)
    app.register_blueprint(credentials_api)
    app.register_blueprint(onboarding_api)
    app.register_blueprint(recruitment_api)
    app.register_blueprint(recruitment_pro_api)
    app.register_blueprint(claims_api)
    app.register_blueprint(interviews_api)
    app.register_blueprint(integrity_api)
    app.register_blueprint(journey_api)
    app.register_blueprint(placement_api)
    app.register_blueprint(innovations_api)
    app.register_blueprint(privacy_notifications_api)
    app.register_blueprint(chat_api)
    app.register_blueprint(mentor_api)
    app.register_blueprint(admin_auth_api)

    _PUBLIC_EXACT = {
        "/api/health",
        "/api/auth/validate-registration",
        "/api/issuer/public-keys",
        "/api/verify",
        "/api/innovations/portable-bundle/verify",
        "/api/resumes/ocr-capabilities",
        "/api/chat/status",
        "/api/rag/status",
        "/api/onboarding/catalog",
        "/api/onboarding/recommend",
        "/api/mentor/modes",
        "/api/mentor/curriculum-matrix",
    }
    _PUBLIC_GET_PREFIXES = (
        "/api/skills",
        "/api/roles",
        "/api/resources",
        "/api/verify",
        "/api/analytics/skill-demand",
    )
    _PUBLIC_POST_PREFIXES = (
        "/api/verify",  # Allow POST /api/verify for credential verification
    )

    def _is_public_endpoint(method: str, path: str) -> bool:
        if path in _PUBLIC_EXACT:
            return True
        if method == "GET":
            if path == "/api/jobs" or (path.startswith("/api/jobs/") and not path.endswith("/candidates")):
                return True
            if any(path == p.rstrip("/") or path.startswith(p) for p in _PUBLIC_GET_PREFIXES):
                return True
        if method == "POST" and any(path == p.rstrip("/") or path.startswith(p) for p in _PUBLIC_POST_PREFIXES):
            return True
        return False

    @app.before_request
    def enforce_production_auth_gate():
        if request.method == "OPTIONS":
            return None
        from backend.middleware.auth import authenticate_request
        from werkzeug.exceptions import Forbidden, Unauthorized

        is_prod = os.getenv("BEYOND_BINARY_ENV", "development").strip().lower() == "production"
        auth_header = request.headers.get("Authorization", "")

        if not is_prod:
            # In dev/test, populate g.auth_user whenever a Bearer token is supplied
            if auth_header.startswith("Bearer "):
                try:
                    authenticate_request(required=True)
                except (Unauthorized, Forbidden) as exc:
                    return {"error": {"code": exc.code, "message": str(exc.description)}}, exc.code
            return None

        if _is_public_endpoint(request.method, request.path):
            return None

        if not request.path.startswith("/api/admin/") and request.path not in {"/api/auth/me", "/api/auth/session-event"}:
            try:
                authenticate_request(required=True)
            except (Unauthorized, Forbidden) as exc:
                return {"error": {"code": exc.code, "message": str(exc.description)}}, exc.code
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
