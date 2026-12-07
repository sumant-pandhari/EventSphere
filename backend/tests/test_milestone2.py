def test_milestone2_registration_ticketing_attendance_and_vendors(client, auth_headers):
    # 1. Create Venue & Event
    v_id = client.post(
        "/api/venues",
        headers=auth_headers,
        json={"name": "Tech Hall", "venue_type": "Conference Hall", "address": "Campus", "capacity": 50},
    ).get_json()["venue"]["id"]

    ev_id = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Dev Con 2026",
            "category": "Conference",
            "event_date": "2026-12-28",
            "start_time": "10:00",
            "end_time": "17:00",
            "venue_id": v_id,
            "expected_attendees": 2,
            "max_capacity": 2,
            "status": "Upcoming",
        },
    ).get_json()["event"]["id"]

    # 2. Invalid email/phone rejected
    bad_reg = client.post(
        "/api/attendees",
        headers=auth_headers,
        json={"full_name": "Bad User", "email": "not-an-email", "phone": "123", "event_id": ev_id},
    )
    assert bad_reg.status_code == 400

    # 3. Register attendee 1
    reg1 = client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Riya Patel",
            "email": "riya@example.com",
            "phone": "+91-9876543210",
            "event_id": ev_id,
            "category": "VIP",
        },
    )
    assert reg1.status_code == 201
    r1_data = reg1.get_json()
    t1_code = r1_data["ticket"]["ticket_code"]
    assert r1_data["ticket"]["qr_code_data_uri"].startswith("data:image/png;base64,")

    # QR PNG image endpoint works
    qr_png = client.get(f"/api/tickets/{t1_code}/qr")
    assert qr_png.status_code == 200
    assert qr_png.mimetype == "image/png"

    # 4. Duplicate registration prevented
    dup = client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Riya Patel",
            "email": "riya@example.com",
            "phone": "+91-9876543210",
            "event_id": ev_id,
            "category": "General",
        },
    )
    assert dup.status_code == 409

    # 5. Register attendee 2, then capacity (2) is full -> attendee 3 rejected
    reg2 = client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Karan Mehta",
            "email": "karan@example.com",
            "phone": "9876501234",
            "event_id": ev_id,
            "category": "Speaker",
        },
    )
    assert reg2.status_code == 201
    r2_id = reg2.get_json()["registration"]["id"]
    t2_code = reg2.get_json()["ticket"]["ticket_code"]

    reg3 = client.post(
        "/api/attendees",
        headers=auth_headers,
        json={
            "full_name": "Overflow Guest",
            "email": "overflow@example.com",
            "phone": "9876509999",
            "event_id": ev_id,
        },
    )
    assert reg3.status_code == 409

    # 6. Verify ticket & check-in
    ver_ok = client.post("/api/tickets/verify", json={"ticket_code": t1_code})
    assert ver_ok.status_code == 200
    assert ver_ok.get_json()["valid"] is True

    ver_bad = client.post("/api/tickets/verify", json={"ticket_code": "TKT-FAKE-999"})
    assert ver_bad.status_code == 400
    assert ver_bad.get_json()["valid"] is False

    ci_ok = client.post(
        "/api/attendance/check-in",
        headers=auth_headers,
        json={"ticket_code": t1_code, "verification_method": "Manual"},
    )
    assert ci_ok.status_code == 200

    # Duplicate check-in rejected
    ci_dup = client.post(
        "/api/attendance/check-in",
        headers=auth_headers,
        json={"ticket_code": t1_code},
    )
    assert ci_dup.status_code == 409

    # 7. Cancel registration 2 -> cancelled ticket rejected
    cancel = client.post(f"/api/attendees/{r2_id}/cancel", headers=auth_headers)
    assert cancel.status_code == 200
    assert cancel.get_json()["registration"]["status"] == "Cancelled"

    ver_cancelled = client.post("/api/tickets/verify", json={"ticket_code": t2_code})
    assert ver_cancelled.status_code == 400

    ci_cancelled = client.post(
        "/api/attendance/check-in",
        headers=auth_headers,
        json={"ticket_code": t2_code},
    )
    assert ci_cancelled.status_code == 400

    # Summary check
    summary = client.get(f"/api/attendance/summary?event_id={ev_id}", headers=auth_headers).get_json()["summary"]
    assert summary["total_registered"] == 1
    assert summary["total_present"] == 1
    assert summary["total_cancelled"] == 1
    assert summary["attendance_percentage"] == 100.0

    # 8. Vendor onboarding, approval, assignment, communication
    v_create = client.post(
        "/api/vendors",
        headers=auth_headers,
        json={
            "vendor_name": "Vikram Catering",
            "company_name": "Royal Feast Foods",
            "email": "vikram@royalfeast.in",
            "phone": "+91-9811122233",
            "address": "MG Road, Bengaluru",
            "service_category": "Catering",
            "contract_start_date": "2026-12-01",
            "contract_end_date": "2027-01-31",
            "payment_terms": "50% advance, 50% post-event",
        },
    )
    assert v_create.status_code == 201
    vendor_id = v_create.get_json()["vendor"]["id"]

    v_app = client.post(
        f"/api/vendors/{vendor_id}/approve",
        headers=auth_headers,
        json={"status": "Approved"},
    )
    assert v_app.status_code == 200
    assert v_app.get_json()["vendor"]["approval_status"] == "Approved"

    assign = client.post(
        "/api/vendors/assignments",
        headers=auth_headers,
        json={
            "vendor_id": vendor_id,
            "event_id": ev_id,
            "service_description": "Lunch & High Tea for attendees",
            "agreed_amount": 45000,
        },
    )
    assert assign.status_code == 201
    assign_id = assign.get_json()["assignment"]["id"]

    upd_assign = client.put(
        f"/api/vendors/assignments/{assign_id}",
        headers=auth_headers,
        json={
            "assignment_status": "Confirmed",
            "communication_message": "Menu finalized with organizer.",
        },
    )
    assert upd_assign.status_code == 200
    assert upd_assign.get_json()["assignment"]["assignment_status"] == "Confirmed"

