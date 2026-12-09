"""Application configuration for HR Connect (Local SQLite & Production Supabase/Render)."""

import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
UPLOAD_DIR = os.path.join(INSTANCE_DIR, "uploads")


def normalize_database_url(raw_url: str | None) -> str:
    """Normalize Postgres/Supabase connection strings for SQLAlchemy + psycopg3."""
    if not raw_url:
        return f"sqlite:///{os.path.join(INSTANCE_DIR, 'hr_connect.db')}"

    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://") and "+psycopg" not in url:
        url = "postgresql+psycopg://" + url[len("postgresql://") :]

    # Supabase requires SSL connections
    if ("supabase.co" in url or "supabase.com" in url) and "sslmode=" not in url:
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}sslmode=require"
    return url


class Config:
    """Default configuration supporting Supabase PostgreSQL on Render and local SQLite."""

    APP_ENV = os.environ.get("APP_ENV", "development").lower()
    SECRET_KEY = os.environ.get("HRCONNECT_SECRET_KEY") or os.environ.get(
        "SECRET_KEY", "hr-connect-dev-secret-2026-key"
    )
    SQLALCHEMY_DATABASE_URI = normalize_database_url(os.environ.get("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    IS_POSTGRES = SQLALCHEMY_DATABASE_URI.startswith("postgresql")
    SQLALCHEMY_ENGINE_OPTIONS = (
        {
            "pool_pre_ping": True,
            "pool_recycle": 300,
            "pool_size": 5,
            "max_overflow": 10,
            "connect_args": {
                "prepare_threshold": None,  # Required for Supabase Transaction Pooler (:6543)
                "connect_timeout": 10,
            },
        }
        if IS_POSTGRES
        else {}
    )

    UPLOAD_FOLDER = UPLOAD_DIR
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB upload limit
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = APP_ENV == "production"

    # Production vs Demo toggles (demo buttons disabled by default)
    DEMO_MODE = os.environ.get("DEMO_MODE", "false").lower() == "true"
    SEED_DEMO_DATA = os.environ.get(
        "SEED_DEMO_DATA", "false" if APP_ENV == "production" else "true"
    ).lower() == "true"

    # Initial HR Admin bootstrap (used when database has no users yet in production)
    ADMIN_BOOTSTRAP_EMAIL = os.environ.get("ADMIN_BOOTSTRAP_EMAIL", "hr.admin@hrconnect.company")
    ADMIN_BOOTSTRAP_PASSWORD = os.environ.get("ADMIN_BOOTSTRAP_PASSWORD", "AdminPass2026!")
    ADMIN_BOOTSTRAP_NAME = os.environ.get("ADMIN_BOOTSTRAP_NAME", "HR Administrator")

    # Optional Supabase JS Realtime credentials
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")


class TestConfig(Config):
    """Isolated in-memory configuration for automated testing."""

    TESTING = True
    APP_ENV = "testing"
    DEMO_MODE = True
    SEED_DEMO_DATA = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SESSION_COOKIE_SECURE = False
    WTF_CSRF_ENABLED = False
