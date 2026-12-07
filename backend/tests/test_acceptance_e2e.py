from datetime import date, timedelta


def test_full_26_step_final_acceptance_workflow(client, auth_headers):
    # 1. Organizer logs in (register + login)
    client.post(
        "/api/auth/register",
        json={"full_name": "E2E Organizer", "email": "e2e@eventsphere.io", "password": "Password@123"},
    )
    login = client.post(
        "/api/auth/login",
        json={"email": "e2e@eventsphere.io", "password": "Password@123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.get_json()['access_token']}"}

    # 3. Create venue (capacity 300)
    v_id = client.post(
        "/api/venues",
        headers=headers,
        json={"name": "E2E Auditorium", "venue_type": "Auditorium", "address": "Main Wing", "capacity": 300},
    ).get_json()["venue"]["id"]

    res_id = client.post(
        "/api/resources",
        headers=headers,
        json={"name": "Projector", "resource_type": "Equipment", "total_quantity": 5},
    ).get_json()["resource"]["id"]

    ev_date = (date.today() + timedelta(days=1)).isoformat()

    # 4. Capacity check prevents oversized event
    oversized = client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "Too Big",
            "category": "Conference",
            "event_date": ev_date,
            "start_time": "10:00",
            "end_time": "12:00",
            "venue_id": v_id,
            "expected_attendees": 500,
            "max_capacity": 500,
            "status": "Draft",
        },
    )
    assert oversized.status_code == 409

    # 2 & 5. Organizer creates valid draft event
    ev_id = client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "E2E Annual Summit",
            "category": "Conference",
            "event_date": ev_date,
            "start_time": "10:00",
            "end_time": "13:00",
            "venue_id": v_id,
            "expected_attendees": 200,
            "max_capacity": 250,
            "status": "Draft",
            "budget": 100000,
        },
    ).get_json()["event"]["id"]

    # Create second historical event for forecasting
    client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "Prior Conference",
            "category": "Conference",
            "event_date": (date.today() - timedelta(days=30)).isoformat(),
            "start_time": "10:00",
            "end_time": "14:00",
            "venue_id": v_id,
            "expected_attendees": 180,
            "max_capacity": 250,
            "status": "Completed",
            "budget": 90000,
        },
    )

    # 7 & 8. Allocate resources and validate availability
    assert (
        client.post(
            "/api/resources/allocate",
            headers=headers,
            json={"event_id": ev_id, "resource_id": res_id, "quantity": 9},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/resources/allocate",
            headers=headers,
            json={"event_id": ev_id, "resource_id": res_id, "quantity": 2},
        ).status_code
        == 201
    )

    # 9. Confirm event
    assert client.post(f"/api/events/{ev_id}/confirm", headers=headers).status_code == 200

    # 6. Conflict detection blocks overlapping confirmed booking
    conflict = client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "Overlapping Event",
            "category": "Seminar",
            "event_date": ev_date,
            "start_time": "11:00",
            "end_time": "14:00",
            "venue_id": v_id,
            "expected_attendees": 100,
            "max_capacity": 120,
            "status": "Upcoming",
        },
    )
    assert conflict.status_code == 409

    # 10. Vendors assigned
    vendor_id = client.post(
        "/api/vendors",
        headers=headers,
        json={
            "vendor_name": "Suresh",
            "company_name": "Elite Catering",
            "email": "suresh@elite.in",
            "phone": "9876500111",
            "address": "Bengaluru",
            "service_category": "Catering",
            "approval_status": "Approved",
        },
    ).get_json()["vendor"]["id"]
    assert (
        client.post(
            "/api/vendors/assignments",
            headers=headers,
            json={"vendor_id": vendor_id, "event_id": ev_id, "agreed_amount": 30000},
        ).status_code
        == 201
    )

    # 11, 12, 13. Attendee registers, ticket & QR generated
    reg = client.post(
        "/api/attendees",
        headers=headers,
        json={
            "full_name": "Anjali Rao",
            "email": "anjali@example.com",
            "phone": "9876543210",
            "event_id": ev_id,
            "category": "VIP",
        },
    ).get_json()
    ticket_code = reg["ticket"]["ticket_code"]
    assert reg["ticket"]["qr_code_data_uri"].startswith("data:image/png;base64,")

    # 14 & 15. Verify QR & check in attendance
    assert client.post("/api/tickets/verify", json={"ticket_code": ticket_code}).status_code == 200
    assert (
        client.post(
            "/api/attendance/check-in",
            headers=headers,
            json={"ticket_code": ticket_code, "verification_method": "QR Scan"},
        ).status_code
        == 200
    )

    # 16 & 17. Track expenses & approve/reject
    exp_id = client.post(
        "/api/expenses",
        headers=headers,
        json={
            "event_id": ev_id,
            "title": "Catering Deposit",
            "category": "Catering",
            "amount": 30000,
            "expense_date": ev_date,
        },
    ).get_json()["expense"]["id"]
    assert (
        client.post(
            f"/api/expenses/{exp_id}/approve", headers=headers, json={"comments": "OK"}
        ).status_code
        == 200
    )

    # 18 & 19. Sponsor registered & confirmed revenue calculated
    assert (
        client.post(
            "/api/sponsors",
            headers=headers,
            json={
                "sponsor_name": "Rohan",
                "company": "FinCorp",
                "contact_info": "rohan@fincorp.com",
                "sponsorship_amount": 60000,
                "sponsorship_category": "Platinum",
                "event_id": ev_id,
                "payment_status": "Confirmed",
            },
        ).status_code
        == 201
    )

    # 20 & 21. Notifications generated & reminders scheduled
    assert (
        client.post(
            "/api/notifications/run-reminders", headers=headers, json={"days_ahead": 2}
        ).status_code
        == 200
    )
    assert client.get("/api/notifications", headers=headers).get_json()["unread_count"] >= 3

    # 22. Dashboard updated
    dash = client.get("/api/dashboard/organizer", headers=headers).get_json()["kpis"]
    assert dash["sponsorship_revenue"] == 60000.0
    assert dash["total_expenses"] == 30000.0

    # 23. Analytics updated
    assert client.get("/api/analytics/overview", headers=headers).status_code == 200

    # 24. PDF and CSV reports generated
    assert (
        client.get("/api/reports/export?report_type=budgets&format=pdf", headers=headers).status_code
        == 200
    )
    assert (
        client.get("/api/reports/export?report_type=attendees&format=csv", headers=headers).status_code
        == 200
    )

    # 25. Resource optimization recommendations displayed
    assert (
        client.get("/api/analytics/resource-optimization", headers=headers).status_code == 200
    )

    # 26. Forecasting estimates future requirements
    fc = client.get("/api/analytics/forecasting", headers=headers).get_json()
    assert fc["sufficient_history"] is True
    assert fc["forecast"]["predicted_attendees_moving_avg"] > 0

