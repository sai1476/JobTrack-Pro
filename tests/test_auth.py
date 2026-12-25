"""Authentication, session security, profile, and CSRF tests."""

from __future__ import annotations


def test_html_register_login_and_logout_flow(client, auth_helper):
    # Register page renders and provides CSRF token
    reg_page = client.get("/register")
    assert reg_page.status_code == 200
    csrf = auth_helper["extract_csrf"](reg_page.get_data(as_text=True))

    # Successful registration redirects to dashboard
    reg_resp = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "name": "Alex Rivera",
            "email": "alex@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert reg_resp.status_code == 200
    body = reg_resp.get_data(as_text=True)
    assert "Welcome back, Alex Rivera!" in body

    # Logout requires CSRF token
    csrf_dash = auth_helper["extract_csrf"](body)
    logout_resp = client.post(
        "/logout",
        data={"csrf_token": csrf_dash},
        follow_redirects=True,
    )
    assert logout_resp.status_code == 200
    assert "Sign in" in logout_resp.get_data(as_text=True)

    # Protected dashboard redirects after logout
    protected = client.get("/dashboard", follow_redirects=False)
    assert protected.status_code == 302
    assert "/login" in protected.headers["Location"]

    # Log back in with valid credentials
    login_page = client.get("/login")
    login_csrf = auth_helper["extract_csrf"](login_page.get_data(as_text=True))
    login_resp = client.post(
        "/login",
        data={
            "csrf_token": login_csrf,
            "email": "alex@example.com",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert "Welcome back, Alex Rivera!" in login_resp.get_data(as_text=True)


def test_duplicate_email_and_password_hashing(client, app):
    r1 = client.post(
        "/api/auth/register",
        json={
            "name": "User One",
            "email": "dup@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert r1.status_code == 201
    user_data = r1.get_json()["user"]
    assert "password_hash" not in user_data

    # Confirm DB stores hashed password, never plaintext
    with app.app_context():
        db = app.extensions["get_db"]()
        row = db.execute("SELECT password_hash FROM users WHERE email = ?", ("dup@example.com",)).fetchone()
        assert row is not None
        assert row["password_hash"] != "Password123"
        assert row["password_hash"].startswith("pbkdf2:sha256:")

    # Duplicate email (case-insensitive) rejected with 409
    r2 = client.post(
        "/api/auth/register",
        json={
            "name": "User Two",
            "email": "DUP@EXAMPLE.COM",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert r2.status_code == 409


def test_invalid_credentials_rejected(client, auth_helper):
    auth_helper["register_api"](email="valid@example.com", password="Password123")
    csrf = auth_helper["login_api"](email="valid@example.com", password="Password123")["csrf"]
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})

    bad_resp = client.post(
        "/api/auth/login",
        json={"email": "valid@example.com", "password": "WrongPassword9"},
    )
    assert bad_resp.status_code == 401
    assert bad_resp.get_json()["success"] is False

    unknown_resp = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "Password123"},
    )
    assert unknown_resp.status_code == 401


def test_csrf_protection_enforced_on_mutating_endpoints(client, auth_helper):
    auth_helper["register_api"](email="csrf@example.com", password="Password123")

    # Missing X-CSRF-Token header must return 403
    no_csrf = client.post(
        "/api/applications",
        json={"company_name": "Stripe", "job_title": "Engineer"},
    )
    assert no_csrf.status_code == 403

    # Wrong CSRF token must also return 403
    bad_csrf = client.post(
        "/api/applications",
        json={"company_name": "Stripe", "job_title": "Engineer"},
        headers={"X-CSRF-Token": "invalid-token"},
    )
    assert bad_csrf.status_code == 403


def test_profile_update_and_password_change(client, auth_helper):
    reg = auth_helper["register_api"](name="Initial Name", email="profile@example.com", password="Password123")
    assert reg["response"].status_code == 201

    page = client.get("/profile")
    assert page.status_code == 200
    csrf = auth_helper["extract_csrf"](page.get_data(as_text=True))

    # Update profile name & email
    upd = client.post(
        "/profile",
        data={
            "csrf_token": csrf,
            "action": "update_profile",
            "name": "Updated Name",
            "email": "updated@example.com",
        },
        follow_redirects=True,
    )
    assert upd.status_code == 200
    assert "Updated Name" in upd.get_data(as_text=True)

    # Change password
    csrf2 = auth_helper["extract_csrf"](upd.get_data(as_text=True))
    pw_upd = client.post(
        "/profile",
        data={
            "csrf_token": csrf2,
            "action": "change_password",
            "current_password": "Password123",
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
        follow_redirects=True,
    )
    assert pw_upd.status_code == 200
    assert "password has been updated" in pw_upd.get_data(as_text=True).lower()

    # Logout and verify new password works
    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf2})
    old_login = client.post(
        "/api/auth/login",
        json={"email": "updated@example.com", "password": "Password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"email": "updated@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200


def test_unauthorized_api_access_returns_401(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/applications").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401
    assert client.get("/api/dashboard/activity").status_code == 401
    assert client.get("/api/dashboard/recent-applications").status_code == 401
