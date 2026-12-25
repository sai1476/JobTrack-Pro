"""Authentication, session management, CSRF, and authorization service."""

from __future__ import annotations

import hmac
import secrets
import sqlite3
from functools import wraps
from typing import Any, Callable

from flask import current_app, g, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from backend.models.user import User
from backend.utils.validators import (
    validate_login,
    validate_password_change,
    validate_profile_update,
    validate_registration,
)

PASSWORD_HASH_METHOD = "pbkdf2:sha256"


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-SHA256 with a random salt."""
    return generate_password_hash(password, method=PASSWORD_HASH_METHOD, salt_length=16)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, password)


def get_csrf_token() -> str:
    """Return the active session CSRF token, creating one if absent."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return str(token)


def validate_csrf_token(submitted_token: str | None) -> bool:
    """Constant-time verification of a submitted CSRF token."""
    expected = session.get("csrf_token")
    if not expected or not submitted_token:
        return False
    return hmac.compare_digest(str(expected), str(submitted_token))


def login_user_session(user: User, remember: bool = True) -> str:
    """Start an authenticated session with a fresh CSRF token."""
    session.clear()
    session["user_id"] = user.id
    session["user_name"] = user.name
    session.permanent = remember
    csrf_token = secrets.token_urlsafe(32)
    session["csrf_token"] = csrf_token
    g.current_user = user
    return csrf_token


def logout_user_session() -> None:
    """Clear the authenticated user session completely."""
    session.clear()
    g.current_user = None


def get_current_user(conn: sqlite3.Connection) -> User | None:
    """Load and cache the currently authenticated user on flask.g."""
    if hasattr(g, "current_user"):
        return g.current_user

    user_id = session.get("user_id")
    if not user_id:
        g.current_user = None
        return None

    user = User.find_by_id(conn, int(user_id))
    if user is None:
        session.clear()
    g.current_user = user
    return user


def get_db() -> sqlite3.Connection:
    """Convenience accessor for the per-request SQLite connection."""
    return current_app.extensions["get_db"]()


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Protect HTML views so only authenticated users can access them."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user = get_current_user(get_db())
        if user is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def api_login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    """Protect JSON API endpoints with a 401 Unauthorized response."""

    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        user = get_current_user(get_db())
        if user is None:
            return jsonify({"success": False, "error": "Authentication required."}), 401
        return view(*args, **kwargs)

    return wrapped


def register_user(
    conn: sqlite3.Connection,
    payload: dict[str, Any],
) -> tuple[User | None, dict[str, str]]:
    """Validate and register a new user account."""
    cleaned, errors = validate_registration(payload)
    if errors:
        return None, errors

    existing = User.find_by_email(conn, cleaned["email"])
    if existing is not None:
        return None, {"email": "An account with this email address already exists."}

    password_hash = hash_password(cleaned["password"])
    try:
        user = User.create(
            conn,
            name=cleaned["name"],
            email=cleaned["email"],
            password_hash=password_hash,
        )
    except sqlite3.IntegrityError:
        return None, {"email": "An account with this email address already exists."}

    return user, {}


def authenticate_user(
    conn: sqlite3.Connection,
    payload: dict[str, Any],
) -> tuple[User | None, dict[str, str]]:
    """Validate login credentials and return the authenticated user if valid."""
    cleaned, errors = validate_login(payload)
    if errors:
        return None, errors

    user = User.find_by_email(conn, cleaned["email"])
    if user is None or not verify_password(user.password_hash, cleaned["password"]):
        return None, {"general": "Invalid email address or password."}

    return user, {}


def update_user_profile(
    conn: sqlite3.Connection,
    user: User,
    payload: dict[str, Any],
) -> tuple[User | None, dict[str, str]]:
    """Update a user's display name and email address."""
    cleaned, errors = validate_profile_update(payload)
    if errors:
        return None, errors

    if cleaned["email"].lower() != user.email.lower():
        existing = User.find_by_email(conn, cleaned["email"])
        if existing is not None and existing.id != user.id:
            return None, {"email": "That email address is already in use by another account."}

    updated = User.update_profile(conn, user.id, cleaned["name"], cleaned["email"])
    if updated is not None:
        session["user_name"] = updated.name
        g.current_user = updated
    return updated, {}


def change_user_password(
    conn: sqlite3.Connection,
    user: User,
    payload: dict[str, Any],
) -> tuple[bool, dict[str, str]]:
    """Change a user's password after verifying their current password."""
    cleaned, errors = validate_password_change(payload)
    if errors:
        return False, errors

    if not verify_password(user.password_hash, cleaned["current_password"]):
        return False, {"current_password": "Current password is incorrect."}

    if verify_password(user.password_hash, cleaned["new_password"]):
        return False, {"new_password": "New password must be different from your current password."}

    updated = User.update_password(conn, user.id, hash_password(cleaned["new_password"]))
    return updated, {}
