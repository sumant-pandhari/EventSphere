from datetime import date
from typing import Optional
from sqlalchemy import func
from app.extensions import db
from app.models.attendee import Registration
from app.models.event import Event
from app.models.finance import (
    EXPENSE_CATEGORIES,
    SPONSORSHIP_CATEGORIES,
    SPONSOR_PAYMENT_STATUSES,
    ApprovalHistory,
    Budget,
    Expense,
    Sponsor,
)
from app.services.notification_service import notify_expense_decision
from app.utils.errors import ServiceError
from app.utils.validators import parse_date


def sync_event_budget(event_id: int, commit: bool = True) -> Budget:
    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)

    budget = Budget.query.filter_by(event_id=event.id).first()
    if not budget:
        budget = Budget(
            event_id=event.id,
            total_allocated_budget=float(event.budget or 0.0),
        )
        db.session.add(budget)
    else:
        budget.total_allocated_budget = float(event.budget or 0.0)

    approved_sum = (
        db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))
        .filter(Expense.event_id == event.id, Expense.status == "Approved")
        .scalar()
    )
    budget.recalculate(float(approved_sum or 0.0))
    if commit:
        db.session.commit()
    return budget


def list_budgets() -> dict:
    # Ensure every event has a synced Budget record
    events = Event.query.order_by(Event.event_date.asc()).all()
    budgets = []
    for ev in events:
        b = sync_event_budget(ev.id, commit=False)
        b_dict = b.to_dict()
        pending_amt = (
            db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))
            .filter(Expense.event_id == ev.id, Expense.status == "Pending")
            .scalar()
        )
        b_dict["pending_expenses"] = round(float(pending_amt or 0.0), 2)
        budgets.append(b_dict)
    db.session.commit()

    total_budget = sum(b["total_allocated_budget"] for b in budgets)
    total_expenses = sum(b["total_expenses"] for b in budgets)
    remaining_balance = total_budget - total_expenses
    utilization = round((total_expenses / total_budget) * 100.0, 2) if total_budget > 0 else 0.0

    return {
        "budgets": budgets,
        "summary": {
            "total_budget": round(total_budget, 2),
            "total_expenses": round(total_expenses, 2),
            "remaining_balance": round(remaining_balance, 2),
            "utilization_percentage": utilization,
        },
    }


def update_event_budget(event_id: int, total_budget: float, notes: str = "") -> Budget:
    if total_budget < 0:
        raise ServiceError("Budget cannot be negative.", 400)
    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)
    event.budget = round(float(total_budget), 2)
    budget = sync_event_budget(event.id, commit=False)
    if notes is not None:
        budget.notes = notes.strip()
    db.session.commit()
    return budget


def list_expenses(
    event_id: Optional[int] = None,
    category: str = "",
    status: str = "",
    page: int = 1,
    per_page: int = 50,
):
    query = Expense.query
    if event_id:
        query = query.filter(Expense.event_id == event_id)
    if category:
        query = query.filter(Expense.category == category)
    if status:
        query = query.filter(Expense.status == status)

    pagination = query.order_by(Expense.expense_date.desc(), Expense.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "expenses": [e.to_dict() for e in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def create_expense(data: dict, user_id: Optional[int] = None) -> Expense:
    title = (data.get("title") or "").strip()
    category = (data.get("category") or "").strip()
    description = (data.get("description") or "").strip()

    try:
        event_id = int(data.get("event_id"))
        amount = float(data.get("amount", 0))
    except (TypeError, ValueError):
        raise ServiceError("Valid event_id and numeric amount are required.", 400)

    if not title:
        raise ServiceError("Expense title is required.", 400)
    if category not in EXPENSE_CATEGORIES:
        raise ServiceError(
            f"Invalid expense category. Allowed: {', '.join(EXPENSE_CATEGORIES)}", 400
        )
    if amount <= 0:
        raise ServiceError("Expense amount must be greater than zero.", 400)

    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)

    exp_date = parse_date(data.get("expense_date")) if data.get("expense_date") else date.today()
    if not exp_date:
        raise ServiceError("Invalid expense_date.", 400)

    vendor_id = data.get("vendor_id")
    if vendor_id in ("", None):
        vendor_id = None
    else:
        vendor_id = int(vendor_id)

    try:
        expense = Expense(
            event_id=event.id,
            title=title,
            category=category,
            amount=round(amount, 2),
            expense_date=exp_date,
            vendor_id=vendor_id,
            description=description,
            status="Pending",
            submitted_by=user_id,
        )
        db.session.add(expense)
        db.session.flush()
        expense.expense_code = f"EXP-{expense.id:03d}"
        sync_event_budget(event.id, commit=False)
        db.session.commit()
        return expense
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to create expense: {str(exc)}", 500)


def update_expense(expense_id: int, data: dict) -> Expense:
    expense = db.session.get(Expense, expense_id)
    if not expense:
        raise ServiceError("Expense not found.", 404)

    old_event_id = expense.event_id
    if "title" in data and data["title"]:
        expense.title = data["title"].strip()
    if "category" in data:
        cat = (data["category"] or "").strip()
        if cat not in EXPENSE_CATEGORIES:
            raise ServiceError("Invalid expense category.", 400)
        expense.category = cat
    if "amount" in data:
        amt = float(data["amount"])
        if amt <= 0:
            raise ServiceError("Amount must be greater than zero.", 400)
        expense.amount = round(amt, 2)
    if "expense_date" in data and data["expense_date"]:
        ed = parse_date(data["expense_date"])
        if not ed:
            raise ServiceError("Invalid expense date.", 400)
        expense.expense_date = ed
    if "event_id" in data and data["event_id"]:
        new_ev_id = int(data["event_id"])
        if not db.session.get(Event, new_ev_id):
            raise ServiceError("Target event not found.", 404)
        expense.event_id = new_ev_id
    if "description" in data:
        expense.description = (data["description"] or "").strip()

    db.session.flush()
    sync_event_budget(old_event_id, commit=False)
    if expense.event_id != old_event_id:
        sync_event_budget(expense.event_id, commit=False)
    db.session.commit()
    return expense


def delete_expense(expense_id: int) -> None:
    expense = db.session.get(Expense, expense_id)
    if not expense:
        raise ServiceError("Expense not found.", 404)
    ev_id = expense.event_id
    db.session.delete(expense)
    db.session.flush()
    sync_event_budget(ev_id, commit=False)
    db.session.commit()


def process_expense_decision(
    expense_id: int, decision: str, user_id: Optional[int] = None, comments: str = ""
) -> Expense:
    if decision not in ("Approved", "Rejected"):
        raise ServiceError("Decision must be 'Approved' or 'Rejected'.", 400)

    try:
        expense = db.session.get(Expense, expense_id)
        if not expense:
            raise ServiceError("Expense not found.", 404)
        if expense.status == decision:
            return expense

        expense.status = decision
        history = ApprovalHistory(
            expense_id=expense.id,
            decision=decision,
            comments=(comments or "").strip(),
            decided_by=user_id,
        )
        db.session.add(history)
        db.session.flush()
        sync_event_budget(expense.event_id, commit=False)
        db.session.commit()

        notify_expense_decision(expense, decision, comments or "")
        return expense
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to process approval: {str(exc)}", 500)


def list_approval_data() -> dict:
    pending = Expense.query.filter_by(status="Pending").order_by(Expense.created_at.desc()).all()
    history = ApprovalHistory.query.order_by(ApprovalHistory.decided_at.desc()).limit(100).all()
    return {
        "pending": [e.to_dict() for e in pending],
        "history": [h.to_dict() for h in history],
    }


def list_sponsors(event_id: Optional[int] = None, payment_status: str = "") -> dict:
    query = Sponsor.query
    if event_id:
        query = query.filter(Sponsor.event_id == event_id)
    if payment_status:
        query = query.filter(Sponsor.payment_status == payment_status)
    sponsors = query.order_by(Sponsor.id.desc()).all()

    confirmed_total = sum(
        s.sponsorship_amount for s in sponsors if s.payment_status == "Confirmed"
    )
    pending_total = sum(
        s.sponsorship_amount for s in sponsors if s.payment_status == "Pending"
    )

    by_event = {}
    for s in sponsors:
        if s.payment_status == "Confirmed":
            ev_name = s.event.name if s.event else f"Event #{s.event_id}"
            by_event[ev_name] = by_event.get(ev_name, 0.0) + float(s.sponsorship_amount)

    return {
        "sponsors": [s.to_dict() for s in sponsors],
        "summary": {
            "confirmed_revenue": round(confirmed_total, 2),
            "pending_revenue": round(pending_total, 2),
            "total_sponsors": len(sponsors),
            "event_wise_revenue": [
                {"event_name": k, "revenue": round(v, 2)} for k, v in by_event.items()
            ],
        },
        "meta": {
            "categories": SPONSORSHIP_CATEGORIES,
            "payment_statuses": SPONSOR_PAYMENT_STATUSES,
        },
    }


def create_sponsor(data: dict) -> Sponsor:
    sponsor_name = (data.get("sponsor_name") or "").strip()
    company = (data.get("company") or "").strip()
    contact_info = (data.get("contact_info") or data.get("email") or "").strip()
    category = (data.get("sponsorship_category") or "Gold").strip()
    payment_status = (data.get("payment_status") or "Pending").strip()

    try:
        event_id = int(data.get("event_id"))
        amount = float(data.get("sponsorship_amount", 0))
    except (TypeError, ValueError):
        raise ServiceError("Valid event_id and sponsorship_amount are required.", 400)

    if not sponsor_name or not company:
        raise ServiceError("Sponsor name and company are required.", 400)
    if not contact_info:
        raise ServiceError("Contact information is required.", 400)
    if amount <= 0:
        raise ServiceError("Sponsorship amount must be greater than zero.", 400)
    if category not in SPONSORSHIP_CATEGORIES:
        raise ServiceError("Invalid sponsorship category.", 400)
    if payment_status not in SPONSOR_PAYMENT_STATUSES:
        raise ServiceError("Invalid payment status.", 400)
    if not db.session.get(Event, event_id):
        raise ServiceError("Associated event not found.", 404)

    sponsor = Sponsor(
        sponsor_name=sponsor_name,
        company=company,
        contact_info=contact_info,
        email=(data.get("email") or "").strip() or None,
        phone=(data.get("phone") or "").strip() or None,
        sponsorship_amount=round(amount, 2),
        sponsorship_category=category,
        event_id=event_id,
        payment_status=payment_status,
        notes=(data.get("notes") or "").strip(),
    )
    db.session.add(sponsor)
    db.session.flush()
    sponsor.sponsor_code = f"SPN-{sponsor.id:03d}"
    db.session.commit()
    return sponsor


def update_sponsor(sponsor_id: int, data: dict) -> Sponsor:
    sponsor = db.session.get(Sponsor, sponsor_id)
    if not sponsor:
        raise ServiceError("Sponsor not found.", 404)

    for field in ("sponsor_name", "company", "contact_info", "email", "phone", "notes"):
        if field in data and data[field] is not None:
            setattr(sponsor, field, str(data[field]).strip())

    if "sponsorship_amount" in data:
        amt = float(data["sponsorship_amount"])
        if amt <= 0:
            raise ServiceError("Sponsorship amount must be positive.", 400)
        sponsor.sponsorship_amount = round(amt, 2)
    if "sponsorship_category" in data:
        if data["sponsorship_category"] not in SPONSORSHIP_CATEGORIES:
            raise ServiceError("Invalid sponsorship category.", 400)
        sponsor.sponsorship_category = data["sponsorship_category"]
    if "payment_status" in data:
        if data["payment_status"] not in SPONSOR_PAYMENT_STATUSES:
            raise ServiceError("Invalid payment status.", 400)
        sponsor.payment_status = data["payment_status"]
    if "event_id" in data and data["event_id"]:
        ev_id = int(data["event_id"])
        if not db.session.get(Event, ev_id):
            raise ServiceError("Event not found.", 404)
        sponsor.event_id = ev_id

    db.session.commit()
    return sponsor


def delete_sponsor(sponsor_id: int) -> None:
    sponsor = db.session.get(Sponsor, sponsor_id)
    if not sponsor:
        raise ServiceError("Sponsor not found.", 404)
    db.session.delete(sponsor)
    db.session.commit()


def get_organizer_dashboard_stats() -> dict:
    """Real database KPIs and interactive chart datasets for Milestone 3 Organizer Dashboard."""
    events = Event.query.order_by(Event.event_date.asc()).all()
    total_events = len(events)
    upcoming_events = sum(1 for e in events if e.status in ("Upcoming", "Ongoing"))
    completed_events = sum(1 for e in events if e.status == "Completed")

    registered_attendees = Registration.query.filter_by(status="Confirmed").count()

    budget_data = list_budgets()
    total_budget = budget_data["summary"]["total_budget"]
    total_expenses = budget_data["summary"]["total_expenses"]
    remaining_balance = budget_data["summary"]["remaining_balance"]

    pending_expenses = Expense.query.filter_by(status="Pending").count()
    approved_expenses = Expense.query.filter_by(status="Approved").count()

    sponsorship_revenue = float(
        db.session.query(func.coalesce(func.sum(Sponsor.sponsorship_amount), 0.0))
        .filter(Sponsor.payment_status == "Confirmed")
        .scalar()
        or 0.0
    )

    # Chart 1: Event statistics by status
    status_counts = {}
    for e in events:
        status_counts[e.status] = status_counts.get(e.status, 0) + 1
    event_stats_chart = [{"status": k, "count": v} for k, v in status_counts.items()]

    # Chart 2: Attendee registrations by event
    reg_rows = (
        db.session.query(Event.name, func.count(Registration.id))
        .outerjoin(
            Registration,
            (Registration.event_id == Event.id) & (Registration.status == "Confirmed"),
        )
        .group_by(Event.id, Event.name)
        .order_by(Event.event_date.asc())
        .limit(10)
        .all()
    )
    registrations_chart = [
        {"event": name[:22], "attendees": count} for name, count in reg_rows
    ]

    # Chart 3: Budget utilization per event
    budget_chart = [
        {
            "event": (b["event_name"] or "")[:20],
            "budget": b["total_allocated_budget"],
            "expenses": b["total_expenses"],
            "utilization": b["utilization_percentage"],
        }
        for b in budget_data["budgets"][:10]
    ]

    # Chart 4: Sponsorship revenue by event
    sponsor_rows = (
        db.session.query(Event.name, func.coalesce(func.sum(Sponsor.sponsorship_amount), 0.0))
        .join(Sponsor, Sponsor.event_id == Event.id)
        .filter(Sponsor.payment_status == "Confirmed")
        .group_by(Event.id, Event.name)
        .all()
    )
    sponsorship_chart = [
        {"event": name[:20], "revenue": round(float(rev), 2)} for name, rev in sponsor_rows
    ]

    return {
        "kpis": {
            "total_events": total_events,
            "registered_attendees": registered_attendees,
            "upcoming_events": upcoming_events,
            "completed_events": completed_events,
            "total_budget": round(total_budget, 2),
            "total_expenses": round(total_expenses, 2),
            "remaining_balance": round(remaining_balance, 2),
            "sponsorship_revenue": round(sponsorship_revenue, 2),
            "pending_expenses": pending_expenses,
            "approved_expenses": approved_expenses,
        },
        "charts": {
            "event_statistics": event_stats_chart,
            "attendee_registrations": registrations_chart,
            "budget_utilization": budget_chart,
            "sponsorship_revenue": sponsorship_chart,
        },
        "upcoming_list": [
            e.to_dict() for e in events if e.status in ("Upcoming", "Ongoing")
        ][:6],
    }

