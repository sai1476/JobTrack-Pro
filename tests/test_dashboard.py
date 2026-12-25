"""Dashboard statistics, pipeline, activity chart, recent list, and empty state tests."""

from __future__ import annotations

from datetime import date, timedelta


def test_empty_dashboard_behavior(client, auth_helper):
    auth_helper["register_api"](name="New User", email="empty@example.com")

    # HTML dashboard shows welcoming empty state with zero metrics and no fake rows
    resp = client.get("/dashboard")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Welcome back, New User!" in html
    assert "Add Your First Application" in html
    assert "dashboardChartData" not in html  # No fake charts rendered when empty

    # API stats all zero
    stats = client.get("/api/dashboard/stats").get_json()["stats"]
    assert stats["is_empty"] is True
    assert stats["total"] == 0
    assert stats["applied"] == 0
    assert stats["assessments"] == 0
    assert stats["interviews"] == 0
    assert stats["offers"] == 0
    assert stats["rejected"] == 0
    assert stats["withdrawn"] == 0
    assert stats["active_pipeline_total"] == 0

    # API activity returns 6 zero-filled months
    activity = client.get("/api/dashboard/activity?months=6").get_json()["activity"]
    assert activity["months"] == 6
    assert len(activity["labels"]) == 6
    assert activity["values"] == [0, 0, 0, 0, 0, 0]

    # Recent applications empty
    recent = client.get("/api/dashboard/recent-applications").get_json()
    assert recent["count"] == 0
    assert recent["applications"] == []


def test_dashboard_stats_pipeline_and_rejected_exclusion(client, auth_helper):
    csrf = auth_helper["register_api"](name="Metrics User", email="metrics@example.com")["csrf"]
    today_iso = date.today().isoformat()

    statuses = ["Applied", "Applied", "Assessment", "Interview", "Offer", "Rejected", "Withdrawn"]
    for idx, status in enumerate(statuses):
        auth_helper["create_app_api"](
            csrf,
            company_name=f"Company {idx}",
            job_title=f"Role {idx}",
            status=status,
            application_date=today_iso,
        )

    stats = client.get("/api/dashboard/stats").get_json()["stats"]
    assert stats["is_empty"] is False
    assert stats["total"] == 7
    assert stats["applied"] == 2
    assert stats["assessments"] == 1
    assert stats["interviews"] == 1
    assert stats["offers"] == 1
    assert stats["rejected"] == 1
    assert stats["withdrawn"] == 1

    # Pipeline strictly excludes Rejected & Withdrawn
    assert stats["active_pipeline_total"] == 5
    assert stats["excluded_from_pipeline"] == 2
    pipeline_map = {s["stage"]: s["count"] for s in stats["pipeline"]}
    assert pipeline_map == {
        "Applied": 2,
        "Assessment": 1,
        "Interview": 1,
        "Offer": 1,
    }

    # Dashboard HTML contains real analytics canvases & chart JSON
    html = client.get("/dashboard").get_data(as_text=True)
    assert "statusDistributionChart" in html
    assert "activityOverTimeChart" in html
    assert "dashboardChartData" in html


def test_dashboard_activity_chart_over_6_months(client, auth_helper):
    csrf = auth_helper["register_api"](email="activity@example.com")["csrf"]
    today = date.today()
    last_month = (today.replace(day=1) - timedelta(days=1))
    two_months_ago = (last_month.replace(day=1) - timedelta(days=1))

    auth_helper["create_app_api"](csrf, company_name="Now Inc", application_date=today.isoformat())
    auth_helper["create_app_api"](csrf, company_name="Now 2 Inc", application_date=today.isoformat())
    auth_helper["create_app_api"](csrf, company_name="Prev Inc", application_date=last_month.isoformat())
    auth_helper["create_app_api"](csrf, company_name="Old Inc", application_date=two_months_ago.isoformat())

    activity = client.get("/api/dashboard/activity?months=6").get_json()["activity"]
    assert activity["months"] == 6
    assert activity["total_in_period"] == 4
    counts_by_key = dict(zip(activity["keys"], activity["values"]))
    assert counts_by_key[today.strftime("%Y-%m")] == 2
    assert counts_by_key[last_month.strftime("%Y-%m")] == 1
    assert counts_by_key[two_months_ago.strftime("%Y-%m")] == 1


def test_recent_applications_limited_to_5_and_ordered_newest_first(client, auth_helper):
    csrf = auth_helper["register_api"](email="recent@example.com")["csrf"]
    base = date.today()

    for i in range(7):
        auth_helper["create_app_api"](
            csrf,
            company_name=f"Corp {i}",
            application_date=(base - timedelta(days=i)).isoformat(),
        )

    resp = client.get("/api/dashboard/recent-applications")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 5
    names = [a["company_name"] for a in data["applications"]]
    assert names == ["Corp 0", "Corp 1", "Corp 2", "Corp 3", "Corp 4"]


def test_analytics_route_renders_dashboard_focus(client, auth_helper):
    auth_helper["register_api"](email="analytics@example.com")
    resp = client.get("/analytics")
    assert resp.status_code == 200
    assert 'data-focus-analytics="true"' in resp.get_data(as_text=True)
