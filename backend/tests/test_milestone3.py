from datetime import date, timedelta


def test_milestone3_budgets_expenses_approvals_sponsors_notifications_dashboard(client, auth_headers):
    # Setup venue and upcoming event tomorrow (within reminder window)
    v_id = client.post(
        "/api/venues",
        headers=auth_headers,
        json={"name": "Main Hall", "venue_type": "Auditorium", "address": "Block C", "capacity": 400},
    ).get_json()["venue"]["id"]

    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    ev_id = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "FinTech Summit",
            "category": "Conference",
            "event_date": tomorrow,
            "start_time": "09:00",
            "end_time": "17:00",
            "venue_id": v_id,
            "expected_attendees": 200,
            "max_capacity": 300,
            "status": "Upcoming",
            "budget": 100000,
        },
    ).get_json()["event"]["id"]

    # Register attendee -> generates notification
    client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Neha Verma",
            "email": "neha@example.com",
            "phone": "9876543210",
            "event_id": ev_id,
        },
    )

    # Add two expenses (Pending initially)
    e1 = client.post(
        "/api/expenses",
        headers=auth_headers,
        json={
            "event_id": ev_id,
            "title": "Main Stage Audio",
            "category": "Equipment",
            "amount": 25000,
            "expense_date": tomorrow,
        },
    )
    assert e1.status_code == 201
    e1_id = e1.get_json()["expense"]["id"]

    e2 = client.post(
        "/api/expenses",
        headers=auth_headers,
        json={
            "event_id": ev_id,
            "title": "Luxury Banners",
            "category": "Marketing",
            "amount": 15000,
            "expense_date": tomorrow,
        },
    )
    assert e2.status_code == 201
    e2_id = e2.get_json()["expense"]["id"]

    # Pending approvals list should have 2
    approvals_before = client.get("/api/approvals", headers=auth_headers).get_json()
    assert len(approvals_before["pending"]) == 2

    # Approve e1 -> updates budget & creates approval history + notification
    app_res = client.post(
        f"/api/expenses/{e1_id}/approve",
        headers=auth_headers,
        json={"comments": "Approved per AV quote"},
    )
    assert app_res.status_code == 200
    assert app_res.get_json()["expense"]["status"] == "Approved"

    # Reject e2 -> excluded from approved budget expenses
    rej_res = client.post(
        f"/api/expenses/{e2_id}/reject",
        headers=auth_headers,
        json={"comments": "Use standard digital signage instead"},
    )
    assert rej_res.status_code == 200
    assert rej_res.get_json()["expense"]["status"] == "Rejected"

    # Check Budget math: 100000 - 25000 = 75000, utilization = 25.0%
    budgets = client.get("/api/budgets", headers=auth_headers).get_json()
    b = budgets["budgets"][0]
    assert b["total_allocated_budget"] == 100000.0
    assert b["total_expenses"] == 25000.0
    assert b["remaining_balance"] == 75000.0
    assert b["utilization_percentage"] == 25.0

    # Sponsors: 1 Confirmed (50000), 1 Pending (30000) -> only 50000 counted
    s1 = client.post(
        "/api/sponsors",
        headers=auth_headers,
        json={
            "sponsor_name": "Rajesh Gupta",
            "company": "CloudScale Corp",
            "contact_info": "rajesh@cloudscale.io",
            "sponsorship_amount": 50000,
            "sponsorship_category": "Platinum",
            "event_id": ev_id,
            "payment_status": "Confirmed",
        },
    )
    assert s1.status_code == 201

    s2 = client.post(
        "/api/sponsors",
        headers=auth_headers,
        json={
            "sponsor_name": "Meera Iyer",
            "company": "ByteLabs",
            "contact_info": "meera@bytelabs.io",
            "sponsorship_amount": 30000,
            "sponsorship_category": "Gold",
            "event_id": ev_id,
            "payment_status": "Pending",
        },
    )
    assert s2.status_code == 201

    sp_summary = client.get("/api/sponsors", headers=auth_headers).get_json()["summary"]
    assert sp_summary["confirmed_revenue"] == 50000.0
    assert sp_summary["pending_revenue"] == 30000.0

    # Scheduled reminders trigger
    rem = client.post("/api/notifications/run-reminders", headers=auth_headers, json={"days_ahead": 2})
    assert rem.status_code == 200
    assert rem.get_json()["reminders_created"] == 1

    notifs = client.get("/api/notifications", headers=auth_headers).get_json()
    types = {n["notification_type"] for n in notifs["notifications"]}
    assert "Registration" in types
    assert "Expense Approved" in types
    assert "Expense Rejected" in types
    assert "Event Reminder" in types

    # Organizer Dashboard reflects real DB stats
    dash = client.get("/api/dashboard/organizer", headers=auth_headers).get_json()
    k = dash["kpis"]
    assert k["total_events"] == 1
    assert k["registered_attendees"] == 1
    assert k["total_budget"] == 100000.0
    assert k["total_expenses"] == 25000.0
    assert k["remaining_balance"] == 75000.0
    assert k["sponsorship_revenue"] == 50000.0
    assert k["approved_expenses"] == 1
    assert k["pending_expenses"] == 0

