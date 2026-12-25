"""Authentication, landing page, profile, and auth API routes."""

from __future__ import annotations

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from backend.services.auth_service import (
    api_login_required,
    authenticate_user,
    change_user_password,
    get_csrf_token,
    get_current_user,
    get_db,
    login_required,
    login_user_session,
    logout_user_session,
    register_user,
    update_user_profile,
)
from backend.services.dashboard_service import get_dashboard_stats
from backend.utils.validators import is_safe_redirect_target

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/", methods=["GET"])
def index():
    """Public landing page; redirects authenticated users straight to dashboard."""
    if get_current_user(get_db()) is not None:
        return redirect(url_for("dashboard.dashboard_view"))
    return render_template("index.html", page_title="JobTrack Pro — Smart Job Application Management")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle user registration form."""
    if get_current_user(get_db()) is not None:
        return redirect(url_for("dashboard.dashboard_view"))

    errors: dict[str, str] = {}
    form_data: dict[str, str] = {"name": "", "email": ""}

    if request.method == "POST":
        form_data = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip(),
        }
        user, errors = register_user(get_db(), request.form.to_dict())
        if user is not None:
            login_user_session(user)
            flash("Welcome to JobTrack Pro! Your account has been created.", "success")
            return redirect(url_for("dashboard.dashboard_view"))

    return render_template(
        "register.html",
        page_title="Create Account — JobTrack Pro",
        errors=errors,
        form_data=form_data,
    ), (400 if errors else 200)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login form."""
    if get_current_user(get_db()) is not None:
        return redirect(url_for("dashboard.dashboard_view"))

    errors: dict[str, str] = {}
    form_data: dict[str, str] = {"email": ""}
    next_url = request.args.get("next") or request.form.get("next") or ""

    if request.method == "POST":
        form_data = {"email": request.form.get("email", "").strip()}
        remember = request.form.get("remember") == "on"
        user, errors = authenticate_user(get_db(), request.form.to_dict())
        if user is not None:
            login_user_session(user, remember=remember)
            flash(f"Welcome back, {user.name}!", "success")
            if is_safe_redirect_target(next_url):
                return redirect(next_url)
            return redirect(url_for("dashboard.dashboard_view"))

    return render_template(
        "login.html",
        page_title="Sign In — JobTrack Pro",
        errors=errors,
        form_data=form_data,
        next_url=next_url if is_safe_redirect_target(next_url) else "",
    ), (401 if errors else 200)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Log out the current user and clear session data."""
    logout_user_session()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """User profile and account settings page."""
    conn = get_db()
    user = get_current_user(conn)
    assert user is not None

    profile_errors: dict[str, str] = {}
    password_errors: dict[str, str] = {}
    active_section = request.args.get("section", "profile")

    if request.method == "POST":
        action = request.form.get("action", "update_profile")
        if action == "change_password":
            active_section = "settings"
            ok, password_errors = change_user_password(conn, user, request.form.to_dict())
            if ok:
                flash("Your password has been updated successfully.", "success")
                return redirect(url_for("auth.profile") + "#settings")
        else:
            active_section = "profile"
            updated_user, profile_errors = update_user_profile(conn, user, request.form.to_dict())
            if updated_user is not None:
                flash("Profile details updated successfully.", "success")
                return redirect(url_for("auth.profile"))

    stats = get_dashboard_stats(conn, user.id)
    return render_template(
        "profile.html",
        page_title="Profile & Settings — JobTrack Pro",
        active_page="settings" if active_section == "settings" else "profile",
        stats=stats,
        profile_errors=profile_errors,
        password_errors=password_errors,
    ), (400 if (profile_errors or password_errors) else 200)


@auth_bp.route("/settings", methods=["GET"])
@login_required
def settings_redirect():
    """Direct sidebar Settings link to the settings section of Profile."""
    return redirect(url_for("auth.profile", section="settings") + "#settings")


# ---------------------------------------------------------------------------
# JSON REST API Endpoints — Authentication
# ---------------------------------------------------------------------------


@auth_bp.route("/api/auth/csrf", methods=["GET"])
def api_csrf():
    """Return the active session CSRF token for API clients."""
    token = get_csrf_token()
    response = jsonify({"success": True, "csrf_token": token})
    response.headers["X-CSRF-Token"] = token
    return response, 200


@auth_bp.route("/api/auth/register", methods=["POST"])
def api_register():
    """Register a new user account via JSON API."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid JSON request body."}), 400

    user, errors = register_user(get_db(), payload)
    if errors:
        status_code = 409 if "already exists" in errors.get("email", "") else 400
        return jsonify({"success": False, "error": "Validation failed.", "errors": errors}), status_code

    assert user is not None
    csrf_token = login_user_session(user)
    response = jsonify(
        {
            "success": True,
            "message": "Account created successfully.",
            "user": user.to_dict(),
            "csrf_token": csrf_token,
        }
    )
    response.headers["X-CSRF-Token"] = csrf_token
    return response, 201


@auth_bp.route("/api/auth/login", methods=["POST"])
def api_login():
    """Authenticate an existing user via JSON API."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Invalid JSON request body."}), 400

    user, errors = authenticate_user(get_db(), payload)
    if errors:
        code = 401 if "general" in errors else 400
        return jsonify({"success": False, "error": next(iter(errors.values())), "errors": errors}), code

    assert user is not None
    csrf_token = login_user_session(user, remember=bool(payload.get("remember", True)))
    response = jsonify(
        {
            "success": True,
            "message": "Login successful.",
            "user": user.to_dict(),
            "csrf_token": csrf_token,
        }
    )
    response.headers["X-CSRF-Token"] = csrf_token
    return response, 200


@auth_bp.route("/api/auth/logout", methods=["POST"])
@api_login_required
def api_logout():
    """Terminate the current authenticated session via JSON API."""
    logout_user_session()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
@api_login_required
def api_me():
    """Return the currently authenticated user's profile."""
    user = get_current_user(get_db())
    assert user is not None
    return jsonify({"success": True, "user": user.to_dict()}), 200
