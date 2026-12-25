"""Application configuration module with environment-based settings."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(env_path: Path) -> None:
    """Minimal .env loader using only the Python standard library."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_db_path(raw_path: str | None) -> str:
    if not raw_path:
        return str(BASE_DIR / "instance" / "job_tracker.db")
    if raw_path == ":memory:":
        return raw_path
    path = Path(raw_path)
    if not path.is_absolute():
        path = BASE_DIR / path
    return str(path)


class Config:
    """Base configuration shared across environments."""

    BASE_DIR = BASE_DIR
    TEMPLATE_FOLDER = str(BASE_DIR / "frontend" / "templates")
    STATIC_FOLDER = str(BASE_DIR / "frontend" / "static")

    # Never hardcode a production secret; generate ephemeral fallback for local dev only.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DATABASE_PATH = _resolve_db_path(os.environ.get("DATABASE_PATH"))

    # Security & session configuration
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), False)
    PERMANENT_SESSION_LIFETIME = timedelta(
        days=int(os.environ.get("PERMANENT_SESSION_LIFETIME_DAYS", "7"))
    )
    CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB request limit
    JSON_SORT_KEYS = False


class DevelopmentConfig(Config):
    """Local development configuration."""

    DEBUG = True


class TestingConfig(Config):
    """Automated testing configuration."""

    TESTING = True
    DEBUG = False
    SESSION_COOKIE_SECURE = False
    CSRF_ENABLED = True


class ProductionConfig(Config):
    """Production deployment configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), True)


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[Config]:
    """Return the configuration class for the requested environment."""
    selected = (env_name or os.environ.get("FLASK_ENV") or "development").strip().lower()
    return CONFIG_MAP.get(selected, DevelopmentConfig)
