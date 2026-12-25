"""Server-side validation, sanitization, and shared constants."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any
from urllib.parse import urlparse

VALID_STATUSES: tuple[str, ...] = (
    "Applied",
    "Assessment",
    "Interview",
    "Offer",
    "Rejected",
    "Withdrawn",
)

PIPELINE_STATUSES: tuple[str, ...] = (
    "Applied",
    "Assessment",
    "Interview",
    "Offer",
)

VALID_JOB_TYPES: tuple[str, ...] = (
    "Full-time",
    "Part-time",
    "Internship",
    "Contract",
    "Remote",
    "Hybrid",
)

VALID_SORT_OPTIONS: dict[str, str] = {
    "date_desc": "application_date DESC, created_at DESC, id DESC",
    "date_asc": "application_date ASC, created_at ASC, id ASC",
    "company_asc": "LOWER(company_name) ASC, application_date DESC",
    "company_desc": "LOWER(company_name) DESC, application_date DESC",
    "status": "status ASC, application_date DESC",
}

STATUS_BADGE_MAP: dict[str, str] = {
    "Applied": "status-applied",
    "Assessment": "status-assessment",
    "Interview": "status-interview",
    "Offer": "status-offer",
    "Rejected": "status-rejected",
    "Withdrawn": "status-withdrawn",
}

STATUS_COLOR_MAP: dict[str, str] = {
    "Applied": "#2563EB",
    "Assessment": "#7C3AED",
    "Interview": "#D97706",
    "Offer": "#059669",
    "Rejected": "#DC2626",
    "Withdrawn": "#64748B",
}

JOB_TYPE_BADGE_MAP: dict[str, str] = {
    "Full-time": "type-fulltime",
    "Part-time": "type-parttime",
    "Internship": "type-internship",
    "Contract": "type-contract",
    "Remote": "type-remote",
    "Hybrid": "type-hybrid",
}

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def clean_text(value: Any, max_length: int | None = None) -> str:
    """Safely convert input to stripped string and optionally enforce max length."""
    if value is None:
        return ""
    text = str(value).strip()
    if max_length is not None and len(text) > max_length:
        return text[:max_length]
    return text


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    if not email or len(email) > 254:
        return False
    return bool(EMAIL_REGEX.match(email))


def is_safe_url(url: str) -> bool:
    """Allow only well-formed http/https URLs."""
    if not url:
        return True
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and "." in parsed.netloc


def is_safe_redirect_target(target: str | None) -> bool:
    """Ensure post-login redirect targets are strictly relative internal paths."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/") and not target.startswith("//")


def is_valid_iso_date(value: str) -> bool:
    """Validate YYYY-MM-DD date string."""
    if not value:
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def validate_password(password: str) -> list[str]:
    """Validate password complexity requirements."""
    errors: list[str] = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if len(password) > 128:
        errors.append("Password must not exceed 128 characters.")
    if not re.search(r"[A-Za-z]", password):
        errors.append("Password must include at least one letter.")
    if not re.search(r"\d", password):
        errors.append("Password must include at least one number.")
    return errors


def validate_registration(data: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate user registration payload."""
    name = clean_text(data.get("name"))
    email = clean_text(data.get("email")).lower()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password")

    errors: dict[str, str] = {}

    if not name:
        errors["name"] = "Full name is required."
    elif len(name) < 2:
        errors["name"] = "Full name must be at least 2 characters."
    elif len(name) > 100:
        errors["name"] = "Full name must not exceed 100 characters."

    if not email:
        errors["email"] = "Email address is required."
    elif not is_valid_email(email):
        errors["email"] = "Please enter a valid email address."

    if not password:
        errors["password"] = "Password is required."
    else:
        pw_errors = validate_password(str(password))
        if pw_errors:
            errors["password"] = pw_errors[0]

    if confirm_password is not None and str(password) != str(confirm_password):
        errors["confirm_password"] = "Passwords do not match."

    return {"name": name, "email": email, "password": str(password)}, errors


def validate_login(data: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate login payload."""
    email = clean_text(data.get("email")).lower()
    password = str(data.get("password") or "")

    errors: dict[str, str] = {}
    if not email:
        errors["email"] = "Email address is required."
    elif not is_valid_email(email):
        errors["email"] = "Please enter a valid email address."

    if not password:
        errors["password"] = "Password is required."

    return {"email": email, "password": password}, errors


def validate_profile_update(data: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate profile name and email updates."""
    name = clean_text(data.get("name"))
    email = clean_text(data.get("email")).lower()

    errors: dict[str, str] = {}
    if not name:
        errors["name"] = "Full name is required."
    elif len(name) < 2:
        errors["name"] = "Full name must be at least 2 characters."
    elif len(name) > 100:
        errors["name"] = "Full name must not exceed 100 characters."

    if not email:
        errors["email"] = "Email address is required."
    elif not is_valid_email(email):
        errors["email"] = "Please enter a valid email address."

    return {"name": name, "email": email}, errors


def validate_password_change(data: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Validate password change payload."""
    current_password = str(data.get("current_password") or "")
    new_password = str(data.get("new_password") or "")
    confirm_password = str(data.get("confirm_password") or "")

    errors: dict[str, str] = {}
    if not current_password:
        errors["current_password"] = "Current password is required."

    if not new_password:
        errors["new_password"] = "New password is required."
    else:
        pw_errors = validate_password(new_password)
        if pw_errors:
            errors["new_password"] = pw_errors[0]

    if confirm_password != new_password:
        errors["confirm_password"] = "New passwords do not match."

    return {
        "current_password": current_password,
        "new_password": new_password,
    }, errors


def validate_application_data(
    data: dict[str, Any],
    partial: bool = False,
) -> tuple[dict[str, str], dict[str, str]]:
    """Validate job application create/update payload."""
    cleaned: dict[str, str] = {}
    errors: dict[str, str] = {}

    def _should_validate(field: str) -> bool:
        return (not partial) or (field in data)

    if _should_validate("company_name"):
        company_name = clean_text(data.get("company_name"))
        if not company_name:
            errors["company_name"] = "Company name is required."
        elif len(company_name) > 150:
            errors["company_name"] = "Company name must not exceed 150 characters."
        cleaned["company_name"] = company_name

    if _should_validate("job_title"):
        job_title = clean_text(data.get("job_title"))
        if not job_title:
            errors["job_title"] = "Job title is required."
        elif len(job_title) > 150:
            errors["job_title"] = "Job title must not exceed 150 characters."
        cleaned["job_title"] = job_title

    if _should_validate("location"):
        location = clean_text(data.get("location"))
        if len(location) > 150:
            errors["location"] = "Location must not exceed 150 characters."
        cleaned["location"] = location

    if _should_validate("job_type"):
        job_type = clean_text(data.get("job_type")) or "Full-time"
        if job_type not in VALID_JOB_TYPES:
            errors["job_type"] = f"Job type must be one of: {', '.join(VALID_JOB_TYPES)}."
        cleaned["job_type"] = job_type

    if _should_validate("application_date"):
        raw_date = clean_text(data.get("application_date"))
        if not raw_date:
            raw_date = date.today().isoformat() if not partial else ""
        if not raw_date:
            errors["application_date"] = "Application date is required."
        elif not is_valid_iso_date(raw_date):
            errors["application_date"] = "Application date must be a valid date (YYYY-MM-DD)."
        cleaned["application_date"] = raw_date

    if _should_validate("status"):
        status = clean_text(data.get("status")) or "Applied"
        if status not in VALID_STATUSES:
            errors["status"] = f"Status must be one of: {', '.join(VALID_STATUSES)}."
        cleaned["status"] = status

    if _should_validate("description"):
        description = clean_text(data.get("description"))
        if len(description) > 5000:
            errors["description"] = "Job description must not exceed 5,000 characters."
        cleaned["description"] = description

    if _should_validate("job_url"):
        job_url = clean_text(data.get("job_url"))
        if len(job_url) > 500:
            errors["job_url"] = "Job posting URL must not exceed 500 characters."
        elif job_url and not is_safe_url(job_url):
            errors["job_url"] = "Job posting URL must start with http:// or https:// and be valid."
        cleaned["job_url"] = job_url

    if _should_validate("notes"):
        notes = clean_text(data.get("notes"))
        if len(notes) > 3000:
            errors["notes"] = "Personal notes must not exceed 3,000 characters."
        cleaned["notes"] = notes

    return cleaned, errors


def format_display_date(value: str | None) -> str:
    """Format ISO date or timestamp into a readable string like 'Dec 25, 2026'."""
    if not value:
        return "—"
    try:
        if "T" in value:
            dt = datetime.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")
        else:
            dt = datetime.strptime(value[:10], "%Y-%m-%d")
        return dt.strftime("%b %d, %Y")
    except ValueError:
        return value
