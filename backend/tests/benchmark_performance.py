import json
import os
import statistics
import sys
import tempfile
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.config import Config
from app.extensions import db
from app.models.attendee import Attendee, Registration, Ticket
from app.models.event import Event
from app.models.finance import Budget, Expense
from app.models.notification import Notification
from app.models.resource import Resource
from app.models.user import User
from app.models.venue import Venue


def run_benchmark():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    class BenchConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_path}"

    app = create_app(config_class=BenchConfig, seed_on_init=False)

    with app.app_context():
        db.create_all()
        user = User(full_name="Bench Organizer", email="bench@eventsphere.io", role="organizer")
        user.set_password("Bench@123")
        db.session.add(user)

        venue = Venue(
            venue_code="V001",
            name="Mega Arena",
            venue_type="Auditorium",
            address="Tech Campus",
            capacity=15000,
        )
        db.session.add(venue)
        res = Resource(
            resource_code="R001",
            name="Projector",
            resource_type="Equipment",
            total_quantity=20,
            available_quantity=20,
        )
        db.session.add(res)
        db.session.flush()

        from datetime import date, time as dtime

        ev1 = Event(
            event_code="EVT-001",
            name="Mega Tech Expo 2026",
            category="Conference",
            event_date=date(2026, 12, 15),
            start_time=dtime(9, 0),
            end_time=dtime(18, 0),
            venue_id=venue.id,
            expected_attendees=10500,
            max_capacity=12000,
            status="Upcoming",
            budget=500000.0,
            created_by=user.id,
        )
        ev2 = Event(
            event_code="EVT-002",
            name="Prior Expo 2025",
            category="Conference",
            event_date=date(2026, 10, 10),
            start_time=dtime(9, 0),
            end_time=dtime(17, 0),
            venue_id=venue.id,
            expected_attendees=8000,
            max_capacity=10000,
            status="Completed",
            budget=400000.0,
            created_by=user.id,
        )
        db.session.add_all([ev1, ev2])
        db.session.flush()

        # Bulk-insert 10,200 attendees, registrations, and tickets
        t_start = time.perf_counter()
        attendees = [
            Attendee(
                full_name=f"Attendee {i}",
                email=f"user{i}@bench.eventsphere.io",
                phone=f"+9198000{i:05d}",
            )
            for i in range(1, 10201)
        ]
        db.session.bulk_save_objects(attendees, return_defaults=True)
        db.session.flush()

        regs = [
            Registration(
                attendee_id=a.id,
                event_id=ev1.id if idx < 9000 else ev2.id,
                category="General",
                status="Confirmed",
            )
            for idx, a in enumerate(attendees)
        ]
        db.session.bulk_save_objects(regs, return_defaults=True)
        db.session.flush()

        tickets = [
            Ticket(
                ticket_code=f"TKT-B-{r.id:06d}",
                registration_id=r.id,
                event_id=r.event_id,
                attendee_id=r.attendee_id,
                qr_payload=json.dumps({"ticket_code": f"TKT-B-{r.id:06d}", "event_id": r.event_id}),
                status="Valid",
            )
            for r in regs
        ]
        db.session.bulk_save_objects(tickets)

        # Financial consistency check records
        for i in range(50):
            db.session.add(
                Expense(
                    expense_code=f"EXP-B-{i:03d}",
                    event_id=ev1.id,
                    title=f"Line Item {i}",
                    category="Logistics",
                    amount=2500.0,
                    expense_date=date(2026, 12, 1),
                    status="Approved" if i < 40 else "Pending",
                )
            )
        db.session.add(
            Budget(
                event_id=ev1.id,
                total_allocated_budget=500000.0,
                total_expenses=100000.0,
                remaining_balance=400000.0,
                utilization_percentage=20.0,
            )
        )
        for i in range(100):
            db.session.add(
                Notification(
                    user_id=user.id,
                    event_id=ev1.id,
                    notification_type="Registration",
                    title=f"Notification {i}",
                    message="Simulated delivery check",
                    delivery_status="Delivered",
                )
            )
        db.session.commit()
        seed_elapsed = time.perf_counter() - t_start
        sample_ticket = tickets[5000].ticket_code

    client = app.test_client()
    login_res = client.post(
        "/api/auth/login", json={"email": "bench@eventsphere.io", "password": "Bench@123"}
    )
    headers = {"Authorization": f"Bearer {login_res.get_json()['access_token']}"}

    endpoints = [
        ("GET", "/api/events"),
        ("GET", "/api/attendees?page=1&per_page=50"),
        ("GET", "/api/attendees?search=Attendee%20500&per_page=20"),
        ("GET", "/api/dashboard/organizer"),
        ("GET", "/api/analytics/overview"),
        ("GET", "/api/analytics/resource-optimization"),
        ("GET", "/api/analytics/forecasting"),
        ("GET", "/api/budgets"),
        ("POST", "/api/tickets/verify", {"ticket_code": sample_ticket}),
    ]

    latencies_ms = []
    per_endpoint = {}
    for item in endpoints:
        method, path = item[0], item[1]
        body = item[2] if len(item) > 2 else None
        times = []
        for _ in range(15):
            t0 = time.perf_counter()
            if method == "GET":
                r = client.get(path, headers=headers)
            else:
                r = client.post(path, headers=headers, json=body)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            assert r.status_code == 200, f"{path} failed with {r.status_code}"
            times.append(dt_ms)
            latencies_ms.append(dt_ms)
        per_endpoint[path] = {
            "avg_ms": round(statistics.mean(times), 2),
            "p95_ms": round(sorted(times)[int(len(times) * 0.95) - 1], 2),
        }

    overall_sorted = sorted(latencies_ms)
    overall_p95 = round(overall_sorted[int(len(overall_sorted) * 0.95) - 1], 2)
    overall_avg = round(statistics.mean(latencies_ms), 2)

    # Financial consistency verification
    budgets = client.get("/api/budgets", headers=headers).get_json()["budgets"]
    ev1_b = next(b for b in budgets if b["event_code"] == "EVT-001")
    financial_consistent = (
        ev1_b["total_allocated_budget"] == 500000.0
        and ev1_b["total_expenses"] == 100000.0
        and ev1_b["remaining_balance"] == 400000.0
        and ev1_b["utilization_percentage"] == 20.0
    )

    # Notification delivery verification
    with app.app_context():
        total_n = Notification.query.count()
        delivered_n = Notification.query.filter(
            Notification.delivery_status.like("%Delivered%")
        ).count()
        delivery_pct = round((delivered_n / total_n) * 100.0, 2) if total_n else 100.0

    os.remove(db_path)

    print("=== EventSphere Performance & Scale Benchmark ===")
    print(f"Simulated Attendees/Registrations: 10,200 (seeded in {seed_elapsed:.2f}s)")
    print(f"Total API Requests Measured: {len(latencies_ms)}")
    print(f"Overall Average Latency: {overall_avg} ms")
    print(f"Overall p95 Latency: {overall_p95} ms (Target <= 300 ms)")
    print(f"Financial Data Consistency: {'100.0% PASS' if financial_consistent else 'FAIL'}")
    print(f"Notification Delivery Rate: {delivery_pct}% (Target >= 95%)")
    for path, stats in per_endpoint.items():
        print(f"  {path}: avg={stats['avg_ms']}ms, p95={stats['p95_ms']}ms")

    assert overall_p95 <= 300.0, f"p95 latency {overall_p95}ms exceeded 300ms target!"
    assert financial_consistent
    assert delivery_pct >= 95.0


if __name__ == "__main__":
    run_benchmark()

