"""
Application configuration.

Loads all settings from environment variables (.env file), so that no
secrets or environment-specific values are hard-coded in source code.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv

# Load .env from project root (two levels up from backend/core/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Base configuration shared by all environments."""

    BASE_DIR = BASE_DIR

    # --- Flask ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me-before-production")
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

    # --- Database ---
    # A relative sqlite URI (e.g. "sqlite:///database/cyberguard.db") is
    # resolved relative to BASE_DIR here, not the process's current
    # working directory - otherwise running scripts from a different
    # folder silently fails with "unable to open database file".
    _raw_database_url = os.environ.get("DATABASE_URL", "sqlite:///database/cyberguard.db")
    if _raw_database_url.startswith("sqlite:///") and not _raw_database_url.startswith("sqlite:////"):
        _relative_path = _raw_database_url[len("sqlite:///"):]
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, _relative_path)}"
    else:
        SQLALCHEMY_DATABASE_URI = _raw_database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- JWT ---
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change-me-before-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "60"))
    )
    # Enables the token_in_blocklist_loader callback (backend/auth/jwt_callbacks.py)
    # so a logged-out token is rejected immediately instead of staying
    # valid until it naturally expires.
    JWT_BLOCKLIST_ENABLED = True
    JWT_BLOCKLIST_TOKEN_CHECKS = ["access"]

    # --- Email ---
    SMTP_HOST = os.environ.get("SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USERNAME = os.environ.get("SMTP_USERNAME", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    SMTP_USE_TLS = os.environ.get("SMTP_USE_TLS", "1") == "1"
    ALERT_EMAIL_FROM = os.environ.get("ALERT_EMAIL_FROM", "")
    ALERT_EMAIL_TO = os.environ.get("ALERT_EMAIL_TO", "")
    # Safety limit so a burst of alerts (e.g. a simulation) cannot flood a mailbox.
    EMAIL_MAX_PER_MINUTE = int(os.environ.get("EMAIL_MAX_PER_MINUTE", "10"))
    # Public URL used for the "open in CyberGuard" link inside alert emails.
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:5000")

    # --- CORS ---
    CORS_ALLOWED_ORIGINS = os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:5000").split(",")

    # --- Login rate limiting / lockout (section 28) ---
    # Counts recent `login_failed` activity_logs rows for the attempted
    # email within the window below; once the threshold is reached,
    # further attempts are rejected with 429 until the window rolls
    # off, regardless of whether the password is now correct. DB-backed
    # (not a plain in-memory dict) so it survives worker restarts and is
    # consistent across the multiple Flask processes a real deployment
    # would run.
    LOGIN_MAX_FAILED_ATTEMPTS = int(os.environ.get("LOGIN_MAX_FAILED_ATTEMPTS", "5"))
    LOGIN_LOCKOUT_WINDOW_MINUTES = int(os.environ.get("LOGIN_LOCKOUT_WINDOW_MINUTES", "15"))

    # --- ML ---
    ML_MODEL_DIR = os.path.join(BASE_DIR, "ml", "models")


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    # Let AppError/HTTPException/Exception handlers run in tests instead
    # of letting exceptions propagate out of the test client - this lets
    # us verify the same error-handling behavior tests will see as in
    # production, rather than a testing-only shortcut.
    PROPAGATE_EXCEPTIONS = False


class ProductionConfig(Config):
    DEBUG = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return CONFIG_MAP.get(env, DevelopmentConfig)


# Known placeholder values from .env.example - if any of these are still
# in use, the corresponding secret was never actually configured.
_INSECURE_DEFAULTS = {
    "dev-secret-key-change-me-before-production",
    "dev-jwt-secret-change-me-before-production",
    "change-me-in-production",
}


def validate_config(config_class):
    """
    Refuses to let the app start in production with a default/placeholder
    secret key - a real (if easy to miss) security requirement from
    section 28 of the spec ("no secrets in source code" implies no
    unchanged placeholder secrets in production either).
    """
    if config_class is ProductionConfig:
        if config_class.SECRET_KEY in _INSECURE_DEFAULTS:
            raise RuntimeError(
                "Refusing to start: SECRET_KEY is still a placeholder value. "
                "Set a real SECRET_KEY environment variable before running in production."
            )
        if config_class.JWT_SECRET_KEY in _INSECURE_DEFAULTS:
            raise RuntimeError(
                "Refusing to start: JWT_SECRET_KEY is still a placeholder value. "
                "Set a real JWT_SECRET_KEY environment variable before running in production."
            )
