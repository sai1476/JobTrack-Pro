"""Dashboard statistics, analytics, pipeline, and notifications service."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from backend.models.application import Application
from backend.utils.validators import PIPELINE_STATUSES, STATUS_COLOR_MAP, VALID_STATUSES


def _shift_month(anchor: date, offset_months: int) -> date:
    """Return the first day of the month shifted by offset_months from anchor."""
    year = anchor.year + (anchor.month - 1 + offset_months) // 12
    month = (anchor.month - 1 + offset_months) % 12 + 1
    return date(year, month, 1)


def _format_month_delta(current: int, previous: int) -> dict[str, Any]:
    """Build an honest month-over-month comparison from real DB counts."""
    diff = current - previous
    if previous == 0:
        if current == 0:
            label = "No applications yet this month"
        else:
            label = f"+{current} this month"
        return {
            "current": current,
            "previous": previous,
            "delta": diff,
            "percent": None,
            "direction": "up" if current > 0 else "flat",
            "label": label,
        }

    percent = round((diff / previous) * 100)
    sign = "+" if diff > 0 else ""
    return {
        "current": current,
        "previous": previous,
        "delta": diff,
        "percent": percent,
        "direction": "up" if diff > 0 else ("down" if diff < 0 else "flat"),
        "label": f"{sign}{percent}% vs last month",
    }


def get_dashboard_stats(
    conn: sqlite3.Connection,
    user_id: int,
    today: date | None = None,
) -> dict[str, Any]:
    """Compute real KPI counts, status distribution, rates, and progression pipeline."""
    ref_date = today or date.today()
    status_counts = Application.count_by_status(conn, user_id)
    total = sum(status_counts.values())

    current_month_key = ref_date.strftime("%Y-%m")
    previous_month_date = _shift_month(ref_date, -1)
    previous_month_key = previous_month_date.strftime("%Y-%m")

    current_month_count = Application.count_in_month(conn, user_id, current_month_key)
    previous_month_count = Application.count_in_month(conn, user_id, previous_month_key)
    monthly_comparison = _format_month_delta(current_month_count, previous_month_count)

    # Active pipeline excludes Rejected and Withdrawn from successful progression.
    active_pipeline_total = sum(status_counts[s] for s in PIPELINE_STATUSES)
    pipeline = []
    for stage in PIPELINE_STATUSES:
        count = status_counts[stage]
        share = round((count / active_pipeline_total) * 100) if active_pipeline_total > 0 else 0
        pipeline.append(
            {
                "stage": stage,
                "count": count,
                "share_of_active": share,
                "color": STATUS_COLOR_MAP[stage],
            }
        )

    # Meaningful summary rates derived strictly from real records.
    progressed_count = (
        status_counts["Assessment"] + status_counts["Interview"] + status_counts["Offer"]
    )
    response_count = progressed_count + status_counts["Rejected"]
    response_rate = round((response_count / total) * 100) if total > 0 else 0
    offer_rate = round((status_counts["Offer"] / total) * 100) if total > 0 else 0

    distribution = [
        {
            "status": status,
            "count": status_counts[status],
            "percentage": round((status_counts[status] / total) * 100) if total > 0 else 0,
            "color": STATUS_COLOR_MAP[status],
        }
        for status in VALID_STATUSES
    ]

    return {
        "total": total,
        "applied": status_counts["Applied"],
        "assessments": status_counts["Assessment"],
        "interviews": status_counts["Interview"],
        "offers": status_counts["Offer"],
        "rejected": status_counts["Rejected"],
        "withdrawn": status_counts["Withdrawn"],
        "status_counts": status_counts,
        "distribution": distribution,
        "pipeline": pipeline,
        "active_pipeline_total": active_pipeline_total,
        "excluded_from_pipeline": status_counts["Rejected"] + status_counts["Withdrawn"],
        "response_rate": response_rate,
        "offer_rate": offer_rate,
        "monthly_comparison": monthly_comparison,
        "is_empty": total == 0,
    }


def get_activity_data(
    conn: sqlite3.Connection,
    user_id: int,
    months: int = 6,
    today: date | None = None,
) -> dict[str, Any]:
    """Return application counts for each of the trailing N calendar months."""
    safe_months = max(1, min(int(months), 24))
    ref_date = today or date.today()
    first_month = _shift_month(ref_date, -(safe_months - 1))
    raw_counts = Application.get_monthly_counts(conn, user_id, first_month.isoformat())

    labels: list[str] = []
    keys: list[str] = []
    values: list[int] = []
    for i in range(safe_months):
        month_start = _shift_month(first_month, i)
        key = month_start.strftime("%Y-%m")
        labels.append(month_start.strftime("%b %Y"))
        keys.append(key)
        values.append(raw_counts.get(key, 0))

    return {
        "months": safe_months,
        "keys": keys,
        "labels": labels,
        "values": values,
        "total_in_period": sum(values),
    }


def get_recent_applications(
    conn: sqlite3.Connection,
    user_id: int,
    limit: int = 5,
) -> list[Application]:
    """Return the user's most recent applications."""
    safe_limit = max(1, min(int(limit), 25))
    return Application.find_all_by_user(conn, user_id=user_id, sort_by="date_desc", limit=safe_limit)


def get_notifications(
    conn: sqlite3.Connection,
    user_id: int,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Build real, actionable notifications directly from the user's applications."""
    ref_date = today or date.today()
    notifications: list[dict[str, Any]] = []

    offers = Application.find_all_by_user(conn, user_id=user_id, status="Offer", sort_by="date_desc", limit=2)
    for app in offers:
        notifications.append(
            {
                "type": "offer",
                "icon": "bi-trophy",
                "title": f"Offer from {app.company_name}",
                "subtitle": app.job_title,
                "url": f"/applications/{app.id}",
                "date": app.application_date,
            }
        )

    interviews = Application.find_all_by_user(conn, user_id=user_id, status="Interview", sort_by="date_desc", limit=3)
    for app in interviews:
        notifications.append(
            {
                "type": "interview",
                "icon": "bi-calendar-event",
                "title": f"Active interview at {app.company_name}",
                "subtitle": app.job_title,
                "url": f"/applications/{app.id}",
                "date": app.application_date,
            }
        )

    assessments = Application.find_all_by_user(conn, user_id=user_id, status="Assessment", sort_by="date_desc", limit=2)
    for app in assessments:
        notifications.append(
            {
                "type": "assessment",
                "icon": "bi-clipboard-check",
                "title": f"Pending assessment: {app.company_name}",
                "subtitle": app.job_title,
                "url": f"/applications/{app.id}",
                "date": app.application_date,
            }
        )

    cutoff = (ref_date - timedelta(days=14)).isoformat()
    stale = Application.get_stale_applied(conn, user_id=user_id, cutoff_date=cutoff, limit=2)
    for app in stale:
        notifications.append(
            {
                "type": "followup",
                "icon": "bi-clock-history",
                "title": f"Consider following up: {app.company_name}",
                "subtitle": f"Applied {app.application_date}",
                "url": f"/applications/{app.id}",
                "date": app.application_date,
            }
        )

    return notifications[:8]


def get_dashboard_context(conn: sqlite3.Connection, user_id: int) -> dict[str, Any]:
    """Assemble the full dashboard data payload for Jinja2 rendering."""
    today = date.today()
    stats = get_dashboard_stats(conn, user_id, today=today)
    activity = get_activity_data(conn, user_id, months=6, today=today)
    recent_apps = get_recent_applications(conn, user_id, limit=5)
    all_apps_for_modal = Application.find_all_by_user(conn, user_id=user_id, sort_by="date_desc", limit=50)

    return {
        "stats": stats,
        "activity": activity,
        "recent_applications": recent_apps,
        "status_update_options": all_apps_for_modal,
    }
