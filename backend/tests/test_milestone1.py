def test_auth_flow_and_protected_routes(client):
    # Protected endpoint fails without JWT
    assert client.get("/api/events").status_code == 401

    # Register
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Organizer",
            "email": "alice@eventsphere.io",
            "password": "Secret@123",
        },
    )
    assert reg.status_code == 201
    data = reg.get_json()
    assert "access_token" in data
    assert data["user"]["email"] == "alice@eventsphere.io"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice 2",
            "email": "alice@eventsphere.io",
            "password": "Secret@123",
        },
    )
    assert dup.status_code == 409

    # Login
    login = client.post(
        "/api/auth/login",
        json={"email": "alice@eventsphere.io", "password": "Secret@123"},
    )
    assert login.status_code == 200
    token = login.get_json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["user"]["full_name"] == "Alice Organizer"


def test_venue_crud_and_capacity_validation(client, auth_headers):
    v_res = client.post(
        "/api/venues",
        headers=auth_headers,
        json={
            "name": "Auditorium A",
            "venue_type": "Auditorium",
            "address": "Main Campus",
            "capacity": 100,
            "availability_status": "Available",
            "facilities": "Projector, AC",
        },
    )
    assert v_res.status_code == 201
    venue = v_res.get_json()["venue"]
    assert venue["capacity"] == 100

    # List & filter
    listed = client.get("/api/venues?venue_type=Auditorium&search=Auditorium", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.get_json()["total"] == 1

    # Update
    upd = client.put(
        f"/api/venues/{venue['id']}",
        headers=auth_headers,
        json={"capacity": 150},
    )
    assert upd.status_code == 200
    assert upd.get_json()["venue"]["capacity"] == 150

    # Oversized event rejected
    bad_ev = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Mega Fest",
            "category": "Conference",
            "event_date": "2026-12-20",
            "start_time": "10:00",
            "end_time": "12:00",
            "venue_id": venue["id"],
            "expected_attendees": 300,
            "max_capacity": 300,
            "status": "Draft",
        },
    )
    assert bad_ev.status_code == 409


def test_venue_conflict_detection_and_adjacent_slots(client, auth_headers):
    v_id = client.post(
        "/api/venues",
        headers=auth_headers,
        json={
            "name": "Auditorium A",
            "venue_type": "Auditorium",
            "address": "Block A",
            "capacity": 300,
        },
    ).get_json()["venue"]["id"]

    # Event A: 10:00 - 12:00 confirmed
    ev_a = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Event A",
            "category": "Conference",
            "event_date": "2026-12-22",
            "start_time": "10:00",
            "end_time": "12:00",
            "venue_id": v_id,
            "expected_attendees": 100,
            "max_capacity": 150,
            "status": "Upcoming",
        },
    )
    assert ev_a.status_code == 201

    # Event B: 11:00 - 13:00 overlaps -> rejected!
    ev_b = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Event B",
            "category": "Seminar",
            "event_date": "2026-12-22",
            "start_time": "11:00",
            "end_time": "13:00",
            "venue_id": v_id,
            "expected_attendees": 80,
            "max_capacity": 100,
            "status": "Upcoming",
        },
    )
    assert ev_b.status_code == 409

    # Event C: 13:00 - 15:00 non-overlapping -> allowed!
    ev_c = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Event C",
            "category": "Workshop",
            "event_date": "2026-12-22",
            "start_time": "13:00",
            "end_time": "15:00",
            "venue_id": v_id,
            "expected_attendees": 80,
            "max_capacity": 100,
            "status": "Upcoming",
        },
    )
    assert ev_c.status_code == 201


def test_resource_allocation_conflict_and_release(client, auth_headers):
    v1 = client.post(
        "/api/venues",
        headers=auth_headers,
        json={"name": "Hall 1", "venue_type": "Seminar Hall", "address": "A", "capacity": 200},
    ).get_json()["venue"]["id"]
    v2 = client.post(
        "/api/venues",
        headers=auth_headers,
        json={"name": "Hall 2", "venue_type": "Seminar Hall", "address": "B", "capacity": 200},
    ).get_json()["venue"]["id"]

    proj = client.post(
        "/api/resources",
        headers=auth_headers,
        json={
            "name": "Projector",
            "resource_type": "Equipment",
            "total_quantity": 10,
            "available_quantity": 10,
        },
    ).get_json()["resource"]

    ev1 = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Morning Session",
            "category": "Workshop",
            "event_date": "2026-12-25",
            "start_time": "10:00",
            "end_time": "12:00",
            "venue_id": v1,
            "expected_attendees": 50,
            "max_capacity": 60,
            "status": "Draft",
        },
    ).get_json()["event"]

    ev2 = client.post(
        "/api/events",
        headers=auth_headers,
        json={
            "name": "Overlapping Session",
            "category": "Seminar",
            "event_date": "2026-12-25",
            "start_time": "11:00",
            "end_time": "13:00",
            "venue_id": v2,
            "expected_attendees": 50,
            "max_capacity": 60,
            "status": "Draft",
        },
    ).get_json()["event"]

    # Allocate 7 projectors to ev1 -> 3 remaining for overlapping slot
    alloc1 = client.post(
        "/api/resources/allocate",
        headers=auth_headers,
        json={"event_id": ev1["id"], "resource_id": proj["id"], "quantity": 7},
    )
    assert alloc1.status_code == 201
    alloc1_id = alloc1.get_json()["allocation"]["id"]

    res_check = client.get(f"/api/resources/{proj['id']}", headers=auth_headers).get_json()["resource"]
    assert res_check["available_quantity"] == 3

    # Requesting 5 projectors for overlapping ev2 -> rejected!
    alloc2_bad = client.post(
        "/api/resources/allocate",
        headers=auth_headers,
        json={"event_id": ev2["id"], "resource_id": proj["id"], "quantity": 5},
    )
    assert alloc2_bad.status_code == 409

    # Confirm ev1
    conf = client.post(f"/api/events/{ev1['id']}/confirm", headers=auth_headers)
    assert conf.status_code == 200
    assert conf.get_json()["event"]["status"] == "Upcoming"

    # Release ev1's allocation -> available restores to 10, now ev2 can allocate 5
    rel = client.post(f"/api/resources/allocations/{alloc1_id}/release", headers=auth_headers)
    assert rel.status_code == 200

    alloc2_ok = client.post(
        "/api/resources/allocate",
        headers=auth_headers,
        json={"event_id": ev2["id"], "resource_id": proj["id"], "quantity": 5},
    )
    assert alloc2_ok.status_code == 201

    # Milestone 1 foundation reports
    rep = client.get("/api/reports/foundation", headers=auth_headers)
    assert rep.status_code == 200
    rep_data = rep.get_json()
    assert len(rep_data["all_events"]) == 2
    assert len(rep_data["upcoming_events"]) == 1

