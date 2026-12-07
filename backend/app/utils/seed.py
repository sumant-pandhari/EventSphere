from datetime import date, time, timedelta
import json
from app.extensions import db
from app.models.attendee import Attendance, Attendee, Registration, Ticket
from app.models.event import Event
from app.models.finance import ApprovalHistory, Budget, Expense, Sponsor
from app.models.notification import Notification
from app.models.resource import Resource, ResourceAllocation
from app.models.user import User
from app.models.vendor import Contract, Vendor, VendorAssignment
from app.models.venue import Venue


def seed_milestone1_data():
    """Populate realistic starter data across all modules if database is empty."""
    if User.query.first() is not None:
        return

    organizer = User(
        full_name="Aarav Sharma",
        email="organizer@eventsphere.io",
        role="organizer",
        organization="Infosys Springboard Events",
        phone="+91-9876543210",
    )
    organizer.set_password("Organizer@123")

    admin = User(
        full_name="Priya Nair",
        email="admin@eventsphere.io",
        role="admin",
        organization="EventSphere HQ",
        phone="+91-9876500001",
    )
    admin.set_password("Admin@123")

    db.session.add_all([organizer, admin])
    db.session.flush()

    venues = [
        Venue(
            venue_code="V001",
            name="Auditorium A",
            venue_type="Auditorium",
            address="Block A, Main Innovation Campus, Bengaluru",
            capacity=500,
            description="Flagship tiered auditorium with acoustic treatment and 4K projection.",
            availability_status="Available",
            facilities="Stage Lighting, 4K Projector, Green Room, High-Speed Wi-Fi, HVAC",
        ),
        Venue(
            venue_code="V002",
            name="Summit Conference Hall",
            venue_type="Conference Hall",
            address="Floor 3, Tech Park Tower 2, Bengaluru",
            capacity=250,
            description="Modular executive hall suitable for keynotes, panels, and corporate summits.",
            availability_status="Available",
            facilities="Video Conferencing, Dual Screens, Podium, Wi-Fi, Catering Pantry",
        ),
        Venue(
            venue_code="V003",
            name="Knowledge Seminar Hall",
            venue_type="Seminar Hall",
            address="Academic Wing B, Room 204",
            capacity=120,
            description="Interactive seminar room optimized for workshops and training sessions.",
            availability_status="Available",
            facilities="Smartboard, PA System, Movable Desks, Wi-Fi",
        ),
        Venue(
            venue_code="V004",
            name="Horizon Open Ground",
            venue_type="Open Ground",
            address="East Lawn, Central Campus",
            capacity=1200,
            description="Expansive landscaped outdoor arena for exhibitions, fests, and sports events.",
            availability_status="Available",
            facilities="Power Backup, Floodlights, Entry Gates, First Aid Tent",
        ),
        Venue(
            venue_code="V005",
            name="Sapphire Banquet Hall",
            venue_type="Banquet Hall",
            address="Hospitality Pavilion, Ground Floor",
            capacity=300,
            description="Elegant banquet hall for galas, award nights, and sponsor dinners.",
            availability_status="Available",
            facilities="Chandeliers, Buffet Zone, Stage, Valet Access",
        ),
    ]
    db.session.add_all(venues)
    db.session.flush()

    resources = [
        Resource(
            resource_code="R001",
            name="Projector",
            resource_type="Equipment",
            total_quantity=10,
            available_quantity=8,
            status="Available",
            description="High-lumen laser projectors with HDMI/USB-C adapters.",
        ),
        Resource(
            resource_code="R002",
            name="Microphone",
            resource_type="Equipment",
            total_quantity=20,
            available_quantity=16,
            status="Available",
            description="Wireless handheld and lapel microphone kits.",
        ),
        Resource(
            resource_code="R003",
            name="Security Staff",
            resource_type="Staff",
            total_quantity=30,
            available_quantity=24,
            status="Available",
            description="Trained campus and perimeter event security personnel.",
        ),
        Resource(
            resource_code="R004",
            name="Transport Bus",
            resource_type="Transportation",
            total_quantity=5,
            available_quantity=4,
            status="Available",
            description="45-seater shuttle buses for guest and speaker transit.",
        ),
        Resource(
            resource_code="R005",
            name="Sound System",
            resource_type="Equipment",
            total_quantity=6,
            available_quantity=5,
            status="Available",
            description="Line-array PA speaker system with digital mixer.",
        ),
        Resource(
            resource_code="R006",
            name="Laptop Workstation",
            resource_type="Technology",
            total_quantity=25,
            available_quantity=25,
            status="Available",
            description="Registration desk and workshop presentation laptops.",
        ),
        Resource(
            resource_code="R007",
            name="Banquet Chair Set (10x)",
            resource_type="Furniture",
            total_quantity=40,
            available_quantity=40,
            status="Available",
            description="Stackable cushioned seating bundles (10 chairs per unit).",
        ),
        Resource(
            resource_code="R008",
            name="Stage Lighting Rig",
            resource_type="Equipment",
            total_quantity=8,
            available_quantity=8,
            status="Available",
            description="DMX-controlled LED par and spotlight trusses.",
        ),
    ]
    db.session.add_all(resources)
    db.session.flush()

    today = date.today()
    e1 = Event(
        event_code="EVT-001",
        name="Springboard AI & Cloud Summit 2026",
        description="Annual flagship technology conference featuring industry keynotes and live demos.",
        category="Conference",
        event_date=today + timedelta(days=2),
        start_time=time(10, 0),
        end_time=time(13, 0),
        venue_id=venues[0].id,
        expected_attendees=350,
        max_capacity=450,
        status="Upcoming",
        budget=250000.0,
        created_by=organizer.id,
    )
    e2 = Event(
        event_code="EVT-002",
        name="Full-Stack Python & React Workshop",
        description="Hands-on engineering bootcamp for final-year interns.",
        category="Workshop",
        event_date=today + timedelta(days=12),
        start_time=time(9, 30),
        end_time=time(16, 30),
        venue_id=venues[2].id,
        expected_attendees=90,
        max_capacity=110,
        status="Upcoming",
        budget=65000.0,
        created_by=organizer.id,
    )
    e3 = Event(
        event_code="EVT-003",
        name="Enterprise Leadership Conclave",
        description="Quarterly corporate alignment and product roadmap briefing.",
        category="Corporate Event",
        event_date=today - timedelta(days=15),
        start_time=time(14, 0),
        end_time=time(18, 0),
        venue_id=venues[1].id,
        expected_attendees=180,
        max_capacity=220,
        status="Completed",
        budget=140000.0,
        created_by=organizer.id,
    )
    e4 = Event(
        event_code="EVT-004",
        name="Campus Innovation Expo",
        description="Draft exhibition showcase for student startups and prototypes.",
        category="Exhibition",
        event_date=today + timedelta(days=21),
        start_time=time(10, 0),
        end_time=time(17, 0),
        venue_id=venues[3].id,
        expected_attendees=600,
        max_capacity=900,
        status="Draft",
        budget=180000.0,
        created_by=organizer.id,
    )
    e5 = Event(
        event_code="EVT-005",
        name="Cloud Security Seminar",
        description="Deep-dive seminar on zero-trust architecture and compliance.",
        category="Seminar",
        event_date=today - timedelta(days=40),
        start_time=time(10, 0),
        end_time=time(13, 0),
        venue_id=venues[2].id,
        expected_attendees=95,
        max_capacity=120,
        status="Completed",
        budget=45000.0,
        created_by=organizer.id,
    )
    db.session.add_all([e1, e2, e3, e4, e5])
    db.session.flush()

    allocs = [
        ResourceAllocation(
            event_id=e1.id, resource_id=resources[0].id, quantity_allocated=2, status="Allocated"
        ),
        ResourceAllocation(
            event_id=e1.id, resource_id=resources[1].id, quantity_allocated=4, status="Allocated"
        ),
        ResourceAllocation(
            event_id=e1.id, resource_id=resources[2].id, quantity_allocated=6, status="Allocated"
        ),
        ResourceAllocation(
            event_id=e1.id, resource_id=resources[3].id, quantity_allocated=1, status="Allocated"
        ),
        ResourceAllocation(
            event_id=e1.id, resource_id=resources[4].id, quantity_allocated=1, status="Allocated"
        ),
        ResourceAllocation(
            event_id=e3.id, resource_id=resources[0].id, quantity_allocated=1, status="Released"
        ),
        ResourceAllocation(
            event_id=e5.id, resource_id=resources[1].id, quantity_allocated=3, status="Released"
        ),
    ]
    db.session.add_all(allocs)

    # Seed Milestone 2 Attendees, Registrations, Tickets & Attendance
    sample_attendees = [
        ("Ananya Deshmukh", "ananya.d@example.com", "+91-9820112233", "TechNova", e1, "VIP", True),
        ("Rohan Kulkarni", "rohan.k@example.com", "+91-9820112244", "Infosys", e1, "Speaker", True),
        ("Sneha Reddy", "sneha.r@example.com", "+91-9820112255", "CloudGrid", e1, "General", False),
        ("Karthik Rao", "karthik.r@example.com", "+91-9820112266", "Springboard", e2, "Volunteer", False),
        ("Divya Menon", "divya.m@example.com", "+91-9820112277", "NextGen Labs", e3, "Guest", True),
    ]
    for idx, (name, email, phone, org, ev, cat, checked_in) in enumerate(sample_attendees, start=1):
        att = Attendee(full_name=name, email=email, phone=phone, organization=org)
        db.session.add(att)
        db.session.flush()
        reg = Registration(attendee_id=att.id, event_id=ev.id, category=cat, status="Confirmed")
        db.session.add(reg)
        db.session.flush()
        t_code = f"TKT-{ev.id:03d}-SEED{idx:02d}"
        tkt = Ticket(
            ticket_code=t_code,
            registration_id=reg.id,
            event_id=ev.id,
            attendee_id=att.id,
            qr_payload=json.dumps({"ticket_code": t_code, "event_id": ev.id}),
            status="Valid",
        )
        db.session.add(tkt)
        db.session.flush()
        if checked_in:
            db.session.add(
                Attendance(
                    registration_id=reg.id,
                    ticket_id=tkt.id,
                    event_id=ev.id,
                    attendee_id=att.id,
                    check_in_status="Present",
                    verification_method="QR Scan",
                    checked_in_by=organizer.id,
                )
            )

    # Seed Vendors & Contracts
    v1 = Vendor(
        vendor_code="VND-001",
        vendor_name="Vikram Seth",
        company_name="Royal Feast Hospitality",
        contact_person="Vikram Seth",
        email="vikram@royalfeast.in",
        phone="+91-9845011122",
        address="Indiranagar, Bengaluru",
        service_category="Catering",
        approval_status="Approved",
    )
    v2 = Vendor(
        vendor_code="VND-002",
        vendor_name="Meera Krishnan",
        company_name="Lumina Stage & AV",
        contact_person="Meera Krishnan",
        email="meera@luminaav.in",
        phone="+91-9845033344",
        address="Koramangala, Bengaluru",
        service_category="Sound systems",
        approval_status="Approved",
    )
    db.session.add_all([v1, v2])
    db.session.flush()
    db.session.add_all([
        Contract(
            contract_code="CNT-001",
            vendor_id=v1.id,
            contract_status="Active",
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=180),
            payment_terms="50% Advance, 50% Net 15",
            contract_value=120000.0,
        ),
        Contract(
            contract_code="CNT-002",
            vendor_id=v2.id,
            contract_status="Active",
            start_date=today - timedelta(days=15),
            end_date=today + timedelta(days=120),
            payment_terms="Net 30",
            contract_value=85000.0,
        ),
        VendorAssignment(
            vendor_id=v1.id,
            event_id=e1.id,
            service_description="Summit Keynote Breakfast & Buffet Lunch",
            assignment_status="Confirmed",
            agreed_amount=75000.0,
            communication_log="Confirmed menu for 350 delegates.",
        ),
    ])

    # Seed Milestone 3 Budgets, Expenses, Approvals, Sponsors & Notifications
    exp1 = Expense(
        expense_code="EXP-001",
        event_id=e1.id,
        title="Summit Delegate Catering Advance",
        category="Catering",
        amount=75000.0,
        expense_date=today,
        vendor_id=v1.id,
        description="50% advance for keynote breakfast and lunch.",
        status="Approved",
        submitted_by=organizer.id,
    )
    exp2 = Expense(
        expense_code="EXP-002",
        event_id=e1.id,
        title="Stage LED Backdrop & Audio Rental",
        category="Equipment",
        amount=42000.0,
        expense_date=today,
        vendor_id=v2.id,
        description="Stage AV rig for Auditorium A.",
        status="Pending",
        submitted_by=organizer.id,
    )
    exp3 = Expense(
        expense_code="EXP-003",
        event_id=e3.id,
        title="Executive Conclave Venue & AV",
        category="Venue",
        amount=62000.0,
        expense_date=today - timedelta(days=15),
        description="Completed conclave operational settlement.",
        status="Approved",
        submitted_by=organizer.id,
    )
    db.session.add_all([exp1, exp2, exp3])
    db.session.flush()

    db.session.add_all([
        ApprovalHistory(
            expense_id=exp1.id,
            decision="Approved",
            comments="Approved against approved catering contract CNT-001.",
            decided_by=admin.id,
        ),
        ApprovalHistory(
            expense_id=exp3.id,
            decision="Approved",
            comments="Settled on invoice verification.",
            decided_by=admin.id,
        ),
        Budget(
            event_id=e1.id,
            total_allocated_budget=250000.0,
            total_expenses=75000.0,
            remaining_balance=175000.0,
            utilization_percentage=30.0,
        ),
        Budget(
            event_id=e2.id,
            total_allocated_budget=65000.0,
            total_expenses=0.0,
            remaining_balance=65000.0,
            utilization_percentage=0.0,
        ),
        Budget(
            event_id=e3.id,
            total_allocated_budget=140000.0,
            total_expenses=62000.0,
            remaining_balance=78000.0,
            utilization_percentage=44.29,
        ),
        Sponsor(
            sponsor_code="SPN-001",
            sponsor_name="Vikash Agrawal",
            company="Nimbus Cloud Systems",
            contact_info="vikash@nimbuscloud.io",
            email="vikash@nimbuscloud.io",
            sponsorship_amount=150000.0,
            sponsorship_category="Title",
            event_id=e1.id,
            payment_status="Confirmed",
        ),
        Sponsor(
            sponsor_code="SPN-002",
            sponsor_name="Nandini Joshi",
            company="Apex DevTools",
            contact_info="nandini@apexdevtools.com",
            email="nandini@apexdevtools.com",
            sponsorship_amount=60000.0,
            sponsorship_category="Gold",
            event_id=e2.id,
            payment_status="Pending",
        ),
        Notification(
            user_id=organizer.id,
            event_id=e1.id,
            notification_type="Event Reminder",
            title="Upcoming Event: Springboard AI & Cloud Summit 2026",
            message="Summit begins in 2 days at Auditorium A. Check vendor readiness and pending expense EXP-002.",
            channel="In-App",
            delivery_status="Delivered",
        ),
    ])

    db.session.commit()
