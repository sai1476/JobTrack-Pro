"""Flask application factory and entrypoint for JobTrack Pro."""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

# Allow running directly via `python backend/app.py` from any directory.
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from flask import Flask, flash, g, jsonify, redirect, render_template, request, url_for

from backend.config import Config, get_config
from backend.routes.application_routes import application_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.services.auth_service import get_csrf_token, get_current_user, validate_csrf_token
from backend.services.dashboard_service import get_notifications
from backend.utils.validators import (
    JOB_TYPE_BADGE_MAP,
    STATUS_BADGE_MAP,
    VALID_JOB_TYPES,
    VALID_STATUSES,
    format_display_date,
)
from database.init_db import get_db_connection, init_db


def _get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection stored on flask.g."""
    if "db" not in g:
        from flask import current_app

        g.db = get_db_connection(current_app.config["DATABASE_PATH"])
    return g.db


def _close_db(_exception: BaseException | None = None) -> None:
    """Close the per-request SQLite connection if opened."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def create_app(config_class: type[Config] | str | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    if isinstance(config_class, str) or config_class is None:
        cfg = get_config(config_class)
    else:
        cfg = config_class

    app = Flask(
        __name__,
        template_folder=cfg.TEMPLATE_FOLDER,
        static_folder=cfg.STATIC_FOLDER,
    )
    app.config.from_object(cfg)
    app.extensions["get_db"] = _get_db

    # Ensure database schema exists on startup (unless using an externally managed in-memory DB).
    if app.config["DATABASE_PATH"] != ":memory:":
        init_db(app.config["DATABASE_PATH"])

    app.teardown_appcontext(_close_db)

    # Register modular Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(application_bp)
    app.register_blueprint(dashboard_bp)

    # Global CSRF enforcement for mutating requests
    csrf_exempt_api_paths = {"/api/auth/login", "/api/auth/register"}

    @app.before_request
    def enforce_csrf_protection():
        if not app.config.get("CSRF_ENABLED", True):
            return None
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        if request.path in csrf_exempt_api_paths and request.is_json:
            return None

        submitted = request.headers.get("X-CSRF-Token")
        if not submitted and not request.is_json:
            submitted = request.form.get("csrf_token")
        if not submitted and request.is_json:
            body = request.get_json(silent=True)
            if isinstance(body, dict):
                submitted = body.get("csrf_token")

        if not validate_csrf_token(submitted):
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "error": "Invalid or missing CSRF token."}), 403
            flash("Your session token expired or was invalid. Please try again.", "error")
            referrer = request.referrer
            if referrer and referrer.startswith(request.host_url):
                return redirect(referrer), 302
            return render_template(
                "index.html",
                page_title="Invalid Request — JobTrack Pro",
                error_code=403,
                error_message="Security check failed (invalid or missing CSRF token). Please refresh and try again.",
            ), 403
        return None

    # Security response headers
    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Jinja2 template filters
    @app.template_filter("format_date")
    def format_date_filter(value: str | None) -> str:
        return format_display_date(value)

    @app.template_filter("status_badge")
    def status_badge_filter(status: str) -> str:
        return STATUS_BADGE_MAP.get(status, "status-withdrawn")

    @app.template_filter("job_type_badge")
    def job_type_badge_filter(job_type: str) -> str:
        return JOB_TYPE_BADGE_MAP.get(job_type, "type-fulltime")

    # Shared Jinja2 context
    @app.context_processor
    def inject_globals():
        user = get_current_user(_get_db())
        notifications = get_notifications(_get_db(), user.id) if user is not None else []
        return {
            "current_user": user,
            "csrf_token": get_csrf_token,
            "valid_statuses": VALID_STATUSES,
            "valid_job_types": VALID_JOB_TYPES,
            "today_display": date.today().strftime("%A, %b %d, %Y"),
            "today_iso": date.today().isoformat(),
            "nav_notifications": notifications,
        }

    # Error handlers (HTML for pages, JSON for /api/*)
    @app.errorhandler(400)
    def handle_400(_err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Bad request."}), 400
        return render_template(
            "index.html",
            page_title="Bad Request — JobTrack Pro",
            error_code=400,
            error_message="We couldn't process that request. Please check your input and try again.",
        ), 400

    @app.errorhandler(403)
    def handle_403(_err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Forbidden."}), 403
        return render_template(
            "index.html",
            page_title="Access Denied — JobTrack Pro",
            error_code=403,
            error_message="You don't have permission to access this resource.",
        ), 403

    @app.errorhandler(404)
    def handle_404(_err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Resource not found."}), 404
        return render_template(
            "index.html",
            page_title="Page Not Found — JobTrack Pro",
            error_code=404,
            error_message="The page or application record you're looking for could not be found.",
        ), 404

    @app.errorhandler(500)
    def handle_500(_err):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "error": "Internal server error."}), 500
        return render_template(
            "index.html",
            page_title="Server Error — JobTrack Pro",
            error_code=500,
            error_message="Something unexpected went wrong on our end. Please try again shortly.",
        ), 500

    return app


app = create_app()


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host=host, port=port, debug=debug)
