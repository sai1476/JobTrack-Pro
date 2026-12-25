"""Dashboard page routes and analytics JSON REST API routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

from backend.services.auth_service import (
    api_login_required,
    get_current_user,
    get_db,
    login_required,
)
from backend.services.dashboard_service import (
    get_activity_data,
    get_dashboard_context,
    get_dashboard_stats,
    get_recent_applications,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard_view():
    """Render the primary SaaS-style job search dashboard."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    context = get_dashboard_context(conn, user.id)
    return render_template(
        "dashboard.html",
        page_title="Dashboard — JobTrack Pro",
        active_page="dashboard",
        **context,
    )


@dashboard_bp.route("/analytics", methods=["GET"])
@login_required
def analytics_view():
    """Render the dashboard focused on the Analytics section."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    context = get_dashboard_context(conn, user.id)
    return render_template(
        "dashboard.html",
        page_title="Analytics — JobTrack Pro",
        active_page="analytics",
        focus_analytics=True,
        **context,
    )


# ---------------------------------------------------------------------------
# JSON REST API Endpoints — Dashboard & Analytics
# ---------------------------------------------------------------------------


@dashboard_bp.route("/api/dashboard/stats", methods=["GET"])
@api_login_required
def api_dashboard_stats():
    """Return real-time KPI statistics, status distribution, and pipeline counts."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    stats = get_dashboard_stats(conn, user.id)
    return jsonify({"success": True, "stats": stats}), 200


@dashboard_bp.route("/api/dashboard/activity", methods=["GET"])
@api_login_required
def api_dashboard_activity():
    """Return monthly application counts over the trailing N months (default 6)."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    raw_months = request.args.get("months", "6")
    try:
        months = int(raw_months)
    except ValueError:
        return jsonify({"success": False, "error": "The 'months' parameter must be an integer."}), 400

    activity = get_activity_data(conn, user.id, months=months)
    return jsonify({"success": True, "activity": activity}), 200


@dashboard_bp.route("/api/dashboard/recent-applications", methods=["GET"])
@api_login_required
def api_recent_applications():
    """Return the user's latest job applications (default 5)."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    raw_limit = request.args.get("limit", "5")
    try:
        limit = int(raw_limit)
    except ValueError:
        return jsonify({"success": False, "error": "The 'limit' parameter must be an integer."}), 400

    apps = get_recent_applications(conn, user.id, limit=limit)
    return jsonify(
        {
            "success": True,
            "count": len(apps),
            "applications": [app.to_dict() for app in apps],
        }
    ), 200
