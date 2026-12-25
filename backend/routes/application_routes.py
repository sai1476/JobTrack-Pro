"""Job application management page routes and JSON REST API routes."""

from __future__ import annotations

from datetime import date

from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.services.application_service import (
    create_application,
    delete_application,
    get_application,
    list_applications,
    update_application,
    update_application_status,
)
from backend.services.auth_service import (
    api_login_required,
    get_current_user,
    get_db,
    login_required,
)
from backend.utils.validators import (
    VALID_JOB_TYPES,
    VALID_STATUSES,
    clean_text,
    is_safe_redirect_target,
)

application_bp = Blueprint("applications", __name__)


@application_bp.route("/applications", methods=["GET"])
@login_required
def applications_list():
    """List, search, filter, and sort all applications for the logged-in user."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    search = clean_text(request.args.get("q", ""), max_length=120)
    status = request.args.get("status", "")
    job_type = request.args.get("job_type", "")
    sort_by = request.args.get("sort", "date_desc")

    active_status = status if status in VALID_STATUSES else ""
    active_job_type = job_type if job_type in VALID_JOB_TYPES else ""
    has_filters = bool(search or active_status or active_job_type or sort_by != "date_desc")

    apps = list_applications(
        conn,
        user_id=user.id,
        search=search,
        status=active_status,
        job_type=active_job_type,
        sort_by=sort_by,
    )
    total_unfiltered = len(list_applications(conn, user_id=user.id)) if has_filters else len(apps)

    return render_template(
        "applications.html",
        page_title="My Applications — JobTrack Pro",
        active_page="applications",
        applications=apps,
        total_unfiltered=total_unfiltered,
        filters={
            "q": search,
            "status": active_status,
            "job_type": active_job_type,
            "sort": sort_by,
        },
        has_filters=has_filters,
    )


@application_bp.route("/applications/add", methods=["GET", "POST"])
@login_required
def add_application():
    """Create a new job application."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    errors: dict[str, str] = {}
    form_data: dict[str, str] = {
        "company_name": "",
        "job_title": "",
        "location": "",
        "job_type": "Full-time",
        "application_date": date.today().isoformat(),
        "status": "Applied",
        "description": "",
        "job_url": "",
        "notes": "",
    }

    if request.method == "POST":
        form_data = {key: request.form.get(key, "").strip() for key in form_data}
        application, errors = create_application(conn, user.id, form_data)
        if application is not None:
            flash(f"Added application for {application.job_title} at {application.company_name}.", "success")
            return redirect(url_for("applications.application_details", app_id=application.id))

    return render_template(
        "add_application.html",
        page_title="Add Application — JobTrack Pro",
        active_page="add_application",
        form_data=form_data,
        errors=errors,
    ), (400 if errors else 200)


@application_bp.route("/applications/<int:app_id>", methods=["GET"])
@login_required
def application_details(app_id: int):
    """Display full details for a single user-owned application."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    application = get_application(conn, app_id, user.id)
    if application is None:
        abort(404)

    return render_template(
        "application_details.html",
        page_title=f"{application.job_title} at {application.company_name} — JobTrack Pro",
        active_page="applications",
        application=application,
    )


@application_bp.route("/applications/<int:app_id>/edit", methods=["GET", "POST"])
@login_required
def edit_application(app_id: int):
    """Edit an existing user-owned job application."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    application = get_application(conn, app_id, user.id)
    if application is None:
        abort(404)

    errors: dict[str, str] = {}
    form_data = application.to_dict()

    if request.method == "POST":
        form_data = {
            "company_name": request.form.get("company_name", "").strip(),
            "job_title": request.form.get("job_title", "").strip(),
            "location": request.form.get("location", "").strip(),
            "job_type": request.form.get("job_type", "Full-time").strip(),
            "application_date": request.form.get("application_date", "").strip(),
            "status": request.form.get("status", "Applied").strip(),
            "description": request.form.get("description", "").strip(),
            "job_url": request.form.get("job_url", "").strip(),
            "notes": request.form.get("notes", "").strip(),
        }
        updated, errors, found = update_application(conn, app_id, user.id, form_data, partial=False)
        if not found:
            abort(404)
        if updated is not None:
            flash(f"Updated {updated.company_name} — {updated.job_title}.", "success")
            return redirect(url_for("applications.application_details", app_id=updated.id))

    return render_template(
        "edit_application.html",
        page_title=f"Edit {application.company_name} — JobTrack Pro",
        active_page="applications",
        application=application,
        form_data=form_data,
        errors=errors,
    ), (400 if errors else 200)


@application_bp.route("/applications/<int:app_id>/status", methods=["POST"])
@login_required
def quick_update_status(app_id: int):
    """Quickly update an application's status from tables or modals."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    new_status = request.form.get("status", "").strip()
    updated, errors, found = update_application_status(conn, app_id, user.id, new_status)
    if not found:
        abort(404)

    if errors:
        flash(errors.get("status", "Could not update status."), "error")
    elif updated is not None:
        flash(f"{updated.company_name} status updated to {updated.status}.", "success")

    next_url = request.form.get("next") or request.referrer
    if next_url and is_safe_redirect_target(next_url):
        return redirect(next_url)
    return redirect(url_for("applications.application_details", app_id=app_id))


@application_bp.route("/applications/<int:app_id>/delete", methods=["POST"])
@login_required
def delete_application_route(app_id: int):
    """Delete a user-owned application."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    deleted = delete_application(conn, app_id, user.id)
    if not deleted:
        abort(404)

    flash("Job application deleted.", "success")
    next_url = request.form.get("next", "")
    if next_url and is_safe_redirect_target(next_url):
        return redirect(next_url)
    return redirect(url_for("applications.applications_list"))


# ---------------------------------------------------------------------------
# JSON REST API Endpoints — Applications
# ---------------------------------------------------------------------------


@application_bp.route("/api/applications", methods=["GET"])
@api_login_required
def api_list_applications():
    """List applications with optional search, status, job_type, and sort params."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    apps = list_applications(
        conn,
        user_id=user.id,
        search=request.args.get("q", ""),
        status=request.args.get("status", ""),
        job_type=request.args.get("job_type", ""),
        sort_by=request.args.get("sort", "date_desc"),
    )
    return jsonify(
        {
            "success": True,
            "count": len(apps),
            "applications": [app.to_dict() for app in apps],
        }
    ), 200


@application_bp.route("/api/applications", methods=["POST"])
@api_login_required
def api_create_application():
    """Create a new application via JSON API."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid JSON request body."}), 400

    application, errors = create_application(conn, user.id, payload)
    if errors:
        return jsonify({"success": False, "error": "Validation failed.", "errors": errors}), 400

    assert application is not None
    return jsonify(
        {
            "success": True,
            "message": "Application created successfully.",
            "application": application.to_dict(),
        }
    ), 201


@application_bp.route("/api/applications/<int:app_id>", methods=["GET"])
@api_login_required
def api_get_application(app_id: int):
    """Retrieve a single user-owned application via JSON API."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    application = get_application(conn, app_id, user.id)
    if application is None:
        return jsonify({"success": False, "error": "Application not found."}), 404

    return jsonify({"success": True, "application": application.to_dict()}), 200


@application_bp.route("/api/applications/<int:app_id>", methods=["PUT"])
@api_login_required
def api_update_application(app_id: int):
    """Update an existing user-owned application via JSON API (supports partial updates)."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid JSON request body."}), 400

    updated, errors, found = update_application(conn, app_id, user.id, payload, partial=True)
    if not found:
        return jsonify({"success": False, "error": "Application not found."}), 404
    if errors:
        return jsonify({"success": False, "error": "Validation failed.", "errors": errors}), 400

    assert updated is not None
    return jsonify(
        {
            "success": True,
            "message": "Application updated successfully.",
            "application": updated.to_dict(),
        }
    ), 200


@application_bp.route("/api/applications/<int:app_id>", methods=["DELETE"])
@api_login_required
def api_delete_application(app_id: int):
    """Delete a user-owned application via JSON API."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    deleted = delete_application(conn, app_id, user.id)
    if not deleted:
        return jsonify({"success": False, "error": "Application not found."}), 404

    return jsonify({"success": True, "message": "Application deleted successfully."}), 200
