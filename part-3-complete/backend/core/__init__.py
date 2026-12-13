"""
Application factory for CyberGuard AI.

PHASE 3 scope: unified error handling (AppError hierarchy + standard
HTTP exceptions), consistent request logging, safe database session
teardown, and config validation - all wired around the PHASE 1/2
foundation (Flask app, extensions, models, system blueprint).
"""

from flask import Flask
from werkzeug.exceptions import HTTPException

from backend.core.config import get_config, validate_config
from backend.core.extensions import db, jwt, cors
from backend.auth.jwt_callbacks import register_jwt_callbacks
from backend.utils.exceptions import AppError
from backend.utils.responses import error_response
from backend.utils.logging_config import configure_logging


def create_app(config_object=None):
    app = Flask(__name__)

    config_object = config_object or get_config()
    app.config.from_object(config_object)
    validate_config(config_object)

    # --- Logging (before anything else, so setup itself gets logged) ---
    configure_logging(app)

    # --- Extensions ---
    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ALLOWED_ORIGINS"]}})
    register_jwt_callbacks(app, jwt)

    # Import models so they are registered on db.metadata (needed by
    # db.create_all() in scripts/init_db.py and by db.session queries).
    with app.app_context():
        from backend import models  # noqa: F401

    # --- Blueprints ---
    _register_blueprints(app)

    # --- Error handlers (unified shape, no stack traces to the client) ---
    _register_error_handlers(app)

    # --- Database session cleanup ---
    _register_teardown(app)

    # --- Security headers (section 28: harden the app's own responses) ---
    _register_security_headers(app)

    return app


def _register_blueprints(app):
    from backend.routes.system import system_bp
    from backend.routes.auth import auth_bp
    from backend.routes.users import users_bp
    from backend.routes.detection import detection_bp
    from backend.routes.alerts import alerts_bp
    from backend.routes.analytics import analytics_bp
    from backend.routes.dashboard import dashboard_bp
    from backend.routes.logs import logs_bp
    from backend.routes.simulation import simulation_bp

    app.register_blueprint(system_bp, url_prefix="/api/system")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(detection_bp, url_prefix="/api/detection")
    app.register_blueprint(alerts_bp, url_prefix="/api/alerts")
    app.register_blueprint(analytics_bp, url_prefix="/api/analytics")
    app.register_blueprint(dashboard_bp, url_prefix="/api/dashboard")
    app.register_blueprint(logs_bp, url_prefix="/api/logs")
    app.register_blueprint(simulation_bp, url_prefix="/api/simulation")


def _register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        if err.status_code >= 500:
            app.logger.exception(err.message)
        else:
            app.logger.warning("%s: %s", err.__class__.__name__, err.message)
        return error_response(err.message, err.status_code, err.errors)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        # Covers Flask/Werkzeug-raised errors we didn't explicitly throw
        # ourselves - e.g. 404 for an unmatched route, 405 for a wrong
        # HTTP method - and puts them through the same response shape.
        app.logger.warning("HTTP %s: %s", err.code, err.description)
        return error_response(err.description or err.name, err.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        # Last-resort catch-all: logs the real exception internally but
        # never leaks a stack trace or exception message to the client.
        app.logger.exception("Unhandled exception")
        return error_response("An unexpected error occurred.", 500)


def _register_security_headers(app):
    """
    Adds standard defensive HTTP response headers to every response.
    None of these replace HTTPS/TLS (which is terminated outside this
    process in any real deployment) - they harden what the app itself
    controls: clickjacking, MIME-sniffing, referrer leakage, and a
    baseline Content-Security-Policy for the frontend this same process
    serves (see app.py).
    """

    @app.after_request
    def _apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("X-XSS-Protection", "0")  # deprecated header; explicitly disabled, CSP is authoritative
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        # NOTE: the frontend's pages each bootstrap with a small inline
        # <script>, load Google Fonts, and (in the full version) Chart.js
        # from cdnjs - a stricter policy ("script-src 'self'") silently
        # breaks every page in a real browser. This policy allows exactly
        # those sources and nothing else. Hardening further (moving the
        # inline bootstraps into external files + nonces) is a known
        # future improvement.
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; "
            "script-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "connect-src 'self'; frame-ancestors 'none'",
        )
        if not app.config.get("DEBUG"):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
            )
        # Never let internal identifiers leak in headers.
        response.headers.pop("Server", None)
        return response


def _register_teardown(app):
    @app.teardown_appcontext
    def _shutdown_session(exception=None):
        # Flask-SQLAlchemy already removes the scoped session at the end
        # of each app context; this makes sure that if the context is
        # ending because of an exception, any partially-applied changes
        # are rolled back first, so the next request starts clean.
        if exception is not None:
            db.session.rollback()
