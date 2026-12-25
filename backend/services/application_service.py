"""Job application business logic service."""

from __future__ import annotations

import sqlite3
from typing import Any

from backend.models.application import Application
from backend.utils.validators import (
    VALID_JOB_TYPES,
    VALID_SORT_OPTIONS,
    VALID_STATUSES,
    clean_text,
    validate_application_data,
)


def list_applications(
    conn: sqlite3.Connection,
    user_id: int,
    search: str = "",
    status: str = "",
    job_type: str = "",
    sort_by: str = "date_desc",
    limit: int | None = None,
) -> list[Application]:
    """Fetch user-owned applications using safe, normalized filter options."""
    safe_search = clean_text(search, max_length=120)
    safe_status = status if status in VALID_STATUSES else ""
    safe_job_type = job_type if job_type in VALID_JOB_TYPES else ""
    safe_sort = sort_by if sort_by in VALID_SORT_OPTIONS else "date_desc"

    return Application.find_all_by_user(
        conn,
        user_id=user_id,
        search=safe_search,
        status=safe_status,
        job_type=safe_job_type,
        sort_by=safe_sort,
        limit=limit,
    )


def get_application(
    conn: sqlite3.Connection,
    application_id: int,
    user_id: int,
) -> Application | None:
    """Return a single application if it exists and belongs to the user."""
    return Application.find_by_id_and_user(conn, application_id, user_id)


def create_application(
    conn: sqlite3.Connection,
    user_id: int,
    payload: dict[str, Any],
) -> tuple[Application | None, dict[str, str]]:
    """Validate and create a new job application for the given user."""
    cleaned, errors = validate_application_data(payload, partial=False)
    if errors:
        return None, errors

    application = Application.create(conn, user_id, cleaned)
    return application, {}


def update_application(
    conn: sqlite3.Connection,
    application_id: int,
    user_id: int,
    payload: dict[str, Any],
    partial: bool = False,
) -> tuple[Application | None, dict[str, str], bool]:
    """Validate and update an existing application.

    Returns (application, errors, found).
    """
    existing = Application.find_by_id_and_user(conn, application_id, user_id)
    if existing is None:
        return None, {}, False

    cleaned, errors = validate_application_data(payload, partial=partial)
    if errors:
        return None, errors, True

    updated = Application.update(conn, application_id, user_id, cleaned)
    return updated, {}, updated is not None


def update_application_status(
    conn: sqlite3.Connection,
    application_id: int,
    user_id: int,
    status: str,
) -> tuple[Application | None, dict[str, str], bool]:
    """Update only the status field of a user-owned application."""
    return update_application(
        conn,
        application_id=application_id,
        user_id=user_id,
        payload={"status": status},
        partial=True,
    )


def delete_application(
    conn: sqlite3.Connection,
    application_id: int,
    user_id: int,
) -> bool:
    """Delete a user-owned application. Returns True if a row was deleted."""
    return Application.delete(conn, application_id, user_id)
