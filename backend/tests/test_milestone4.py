from datetime import date, timedelta


def test_milestone4_analytics_reports_optimization_forecasting(client, auth_headers):
    # Setup venue & 2 events so forecasting has >= 2 historical events
    v_id = client.post(
        "/api/venues",
        headers=auth_headers,
        json={"name": "Analytics Hall", "venue_type": "Auditorium", "address": "Campus", "capacity": 500},
    ).get_json()["venue"]["id"]

    res_id = client.post(
        "/api/resources",
        headers=auth_headers,
        json={"name": "Projector", "resource_type": "Equipment", "total_quantity": 10},
    ).get_json()["resource"]["id"]

    # Check insufficient history before 2 events exist
    fc_empty = client.get("/api/analytics/forecasting", headers=auth_headers).get_json()
    assert fc_empty["sufficient_history"] is False
    assert fc_empty["forecast"] is None

    ev1_id = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Past Tech Summit",
            "category": "Conference",
            "event_date": (date.today() - timedelta(days=20)).isoformat(),
            "start_time": "10:00",
            "end_time": "15:00",
            "venue_id": v_id,
            "expected_attendees": 200,
            "max_capacity": 300,
            "status": "Completed",
            "budget": 120000,
        },
    ).get_json()["event"]["id"]

    ev2_id = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Upcoming Cloud Expo",
            "category": "Conference",
            "event_date": (date.today() + timedelta(days=5)).isoformat(),
            "start_time": "10:00",
            "end_time": "16:00",
            "venue_id": v_id,
            "expected_attendees": 250,
            "max_capacity": 350,
            "status": "Upcoming",
            "budget": 150000,
        },
    ).get_json()["event"]["id"]

    client.post(
        "/api/resources/allocate",
        headers=auth_headers,
        json={"event_id": ev2_id, "resource_id": res_id, "quantity": 2},
    )

    client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Siddharth Rao",
            "email": "sid@example.com",
            "phone": "9876543210",
            "event_id": ev2_id,
        },
    )

    # 1. Analytics Overview
    an = client.get("/api/analytics/overview", headers=auth_headers)
    assert an.status_code == 200
    an_data = an.get_json()
    assert an_data["summary"]["total_events"] == 2
    assert an_data["summary"]["completed_events"] == 1
    assert an_data["summary"]["upcoming_events"] == 1

    # 2. Resource Optimization
    opt = client.get("/api/analytics/resource-optimization", headers=auth_headers)
    assert opt.status_code == 200
    opt_data = opt.get_json()
    assert len(opt_data["resource_analysis"]) == 1
    assert opt_data["resource_analysis"][0]["utilization_percentage"] == 20.0
    assert len(opt_data["recommendations"]) >= 1

    # 3. Forecasting with sufficient history (>= 2 events)
    fc = client.get("/api/analytics/forecasting", headers=auth_headers)
    assert fc.status_code == 200
    fc_data = fc.get_json()
    assert fc_data["sufficient_history"] is True
    assert fc_data["forecast"]["is_predicted"] is True
    assert fc_data["actual_series"][0]["is_predicted"] is False

    # 4. Performance reports + CSV & PDF exports
    for rtype in ("attendees", "budgets", "vendors", "attendance", "resources"):
        rep = client.get(f"/api/reports/performance?report_type={rtype}", headers=auth_headers)
        assert rep.status_code == 200

        csv_res = client.get(
            f"/api/reports/export?report_type={rtype}&format=csv", headers=auth_headers
        )
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.mimetype

        pdf_res = client.get(
            f"/api/reports/export?report_type={rtype}&format=pdf", headers=auth_headers
        )
        assert pdf_res.status_code == 200
        assert pdf_res.mimetype == "application/pdf"
        assert pdf_res.data[:4] == b"%PDF"

