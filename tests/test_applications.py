"""Job application CRUD, search/filter/sort, validation, and isolation tests."""

from __future__ import annotations


def test_application_crud_via_api(client, auth_helper):
    reg = auth_helper["register_api"](email="crud@example.com")
    csrf = reg["csrf"]

    # Create
    created = auth_helper["create_app_api"](
        csrf,
        company_name="Stripe",
        job_title="Backend Engineer",
        location="Dublin",
        job_type="Full-time",
        application_date="2026-12-10",
        status="Applied",
    )
    assert created["response"].status_code == 201
    app_id = created["data"]["application"]["id"]

    # Read single
    get_resp = client.get(f"/api/applications/{app_id}")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["application"]["company_name"] == "Stripe"

    # Update (partial status + notes update)
    upd_resp = client.put(
        f"/api/applications/{app_id}",
        json={"status": "Interview", "notes": "Phone screen scheduled"},
        headers={"X-CSRF-Token": csrf},
    )
    assert upd_resp.status_code == 200
    updated_app = upd_resp.get_json()["application"]
    assert updated_app["status"] == "Interview"
    assert updated_app["notes"] == "Phone screen scheduled"
    assert updated_app["company_name"] == "Stripe"

    # Delete
    del_resp = client.delete(f"/api/applications/{app_id}", headers={"X-CSRF-Token": csrf})
    assert del_resp.status_code == 200

    # Confirm deleted
    assert client.get(f"/api/applications/{app_id}").status_code == 404


def test_application_crud_via_html_pages(client, auth_helper):
    auth_helper["register_api"](email="htmlcrud@example.com")

    add_page = client.get("/applications/add")
    assert add_page.status_code == 200
    csrf = auth_helper["extract_csrf"](add_page.get_data(as_text=True))

    create_resp = client.post(
        "/applications/add",
        data={
            "csrf_token": csrf,
            "company_name": "Linear",
            "job_title": "Product Engineer",
            "location": "Remote",
            "job_type": "Remote",
            "application_date": "2026-12-18",
            "status": "Assessment",
            "description": "Fast-paced engineering role.",
            "job_url": "https://linear.app/careers",
            "notes": "Take-home project sent.",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    html = create_resp.get_data(as_text=True)
    assert "Linear" in html
    assert "Product Engineer" in html

    # List page contains application
    list_resp = client.get("/applications")
    assert list_resp.status_code == 200
    assert "Linear" in list_resp.get_data(as_text=True)


def test_search_filter_and_sort_applications(client, auth_helper):
    csrf = auth_helper["register_api"](email="filter@example.com")["csrf"]

    auth_helper["create_app_api"](
        csrf,
        company_name="Google",
        job_title="Python Developer",
        job_type="Full-time",
        status="Interview",
        application_date="2026-12-01",
    )
    auth_helper["create_app_api"](
        csrf,
        company_name="Datadog",
        job_title="Backend Intern",
        job_type="Internship",
        status="Applied",
        application_date="2026-12-20",
    )
    auth_helper["create_app_api"](
        csrf,
        company_name="Notion",
        job_title="Full Stack Engineer",
        job_type="Remote",
        status="Offer",
        application_date="2026-12-10",
    )

    # Search by company
    r_company = client.get("/api/applications?q=google").get_json()
    assert r_company["count"] == 1
    assert r_company["applications"][0]["company_name"] == "Google"

    # Search by job title
    r_title = client.get("/api/applications?q=intern").get_json()
    assert r_title["count"] == 1
    assert r_title["applications"][0]["company_name"] == "Datadog"

    # Filter by status
    r_status = client.get("/api/applications?status=Offer").get_json()
    assert r_status["count"] == 1
    assert r_status["applications"][0]["company_name"] == "Notion"

    # Filter by job type
    r_type = client.get("/api/applications?job_type=Internship").get_json()
    assert r_type["count"] == 1
    assert r_type["applications"][0]["company_name"] == "Datadog"

    # Sort ascending by date
    r_asc = client.get("/api/applications?sort=date_asc").get_json()
    assert [a["company_name"] for a in r_asc["applications"]] == ["Google", "Notion", "Datadog"]

    # Sort descending by date
    r_desc = client.get("/api/applications?sort=date_desc").get_json()
    assert [a["company_name"] for a in r_desc["applications"]] == ["Datadog", "Notion", "Google"]


def test_validation_rejects_bad_url_and_missing_fields(client, auth_helper):
    csrf = auth_helper["register_api"](email="val@example.com")["csrf"]

    # Missing required fields
    bad_missing = auth_helper["create_app_api"](csrf, company_name="", job_title="")
    assert bad_missing["response"].status_code == 400
    assert "company_name" in bad_missing["data"]["errors"]
    assert "job_title" in bad_missing["data"]["errors"]

    # Unsafe javascript: URL rejected
    bad_url = auth_helper["create_app_api"](csrf, job_url="javascript:alert(1)")
    assert bad_url["response"].status_code == 400
    assert "job_url" in bad_url["data"]["errors"]

    # Invalid status rejected
    bad_status = auth_helper["create_app_api"](csrf, status="Ghosting")
    assert bad_status["response"].status_code == 400
    assert "status" in bad_status["data"]["errors"]


def test_cross_user_access_prevented(client, auth_helper):
    # User A creates an application
    reg_a = auth_helper["register_api"](email="usera@example.com")
    app_a_id = auth_helper["create_app_api"](reg_a["csrf"], company_name="Secret Corp")["data"]["application"]["id"]
    client.post("/api/auth/logout", headers={"X-CSRF-Token": reg_a["csrf"]})

    # User B logs in and attempts to access/modify/delete User A's application
    reg_b = auth_helper["register_api"](email="userb@example.com")
    csrf_b = reg_b["csrf"]

    assert client.get("/api/applications").get_json()["count"] == 0
    assert client.get(f"/api/applications/{app_a_id}").status_code == 404
    assert client.put(
        f"/api/applications/{app_a_id}",
        json={"status": "Offer"},
        headers={"X-CSRF-Token": csrf_b},
    ).status_code == 404
    assert client.delete(
        f"/api/applications/{app_a_id}",
        headers={"X-CSRF-Token": csrf_b},
    ).status_code == 404
    assert client.get(f"/applications/{app_a_id}").status_code == 404
