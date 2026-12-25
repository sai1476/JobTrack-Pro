"""Shared Pytest fixtures for isolated Flask + SQLite testing."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app
from backend.config import TestingConfig
from database.init_db import init_db


def extract_csrf_token(html: str) -> str:
    """Extract CSRF token from rendered HTML meta tag or hidden input."""
    meta_match = re.search(r'<meta\s+name="csrf-token"\s+content="([^"]+)"', html)
    if meta_match:
        return meta_match.group(1)
    input_match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    if input_match:
        return input_match.group(1)
    raise AssertionError("CSRF token not found in HTML response.")


@pytest.fixture()
def app(tmp_path: Path):
    """Create a fresh Flask app backed by a temporary SQLite database."""
    db_file = tmp_path / "test_job_tracker.db"
    init_db(db_file)

    class IsolatedTestConfig(TestingConfig):
        SECRET_KEY = "test-secret-key-for-pytest-only"
        DATABASE_PATH = str(db_file)

    application = create_app(IsolatedTestConfig)
    yield application


@pytest.fixture()
def client(app):
    """Return a Flask test client."""
    return app.test_client()


@pytest.fixture()
def auth_helper(client):
    """Helper fixture to register/login users via API and return CSRF tokens."""

    def register_api(
        name: str = "Test User",
        email: str = "test@example.com",
        password: str = "StrongPass1",
    ) -> dict:
        resp = client.post(
            "/api/auth/register",
            json={
                "name": name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
        )
        data = resp.get_json()
        return {"response": resp, "data": data, "csrf": data.get("csrf_token", "")}

    def login_api(
        email: str = "test@example.com",
        password: str = "StrongPass1",
    ) -> dict:
        resp = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        data = resp.get_json()
        return {"response": resp, "data": data, "csrf": data.get("csrf_token", "")}

    def create_app_api(csrf: str, **overrides) -> dict:
        payload = {
            "company_name": "Acme Corp",
            "job_title": "Software Engineer",
            "location": "Remote",
            "job_type": "Full-time",
            "application_date": "2026-12-15",
            "status": "Applied",
            "description": "Build scalable web services.",
            "job_url": "https://acme.example.com/jobs/1",
            "notes": "Applied via referral.",
        }
        payload.update(overrides)
        resp = client.post(
            "/api/applications",
            json=payload,
            headers={"X-CSRF-Token": csrf},
        )
        return {"response": resp, "data": resp.get_json()}

    return {
        "register_api": register_api,
        "login_api": login_api,
        "create_app_api": create_app_api,
        "extract_csrf": extract_csrf_token,
    }
