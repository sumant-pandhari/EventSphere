import smtplib
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional
from flask import current_app
from app.extensions import db
from app.models.event import Event
from app.models.notification import Notification
from app.utils.errors import ServiceError


def _try_send_email(recipient: str, subject: str, body: str) -> str:
    """Attempt SMTP email delivery if credentials are configured; fallback gracefully."""
    try:
        cfg = current_app.config
        server = cfg.get("MAIL_SERVER")
        username = cfg.get("MAIL_USERNAME")
        password = cfg.get("MAIL_PASSWORD")
        if not server or not username or not password or not recipient:
            return "In-App Only (Email credentials not configured)"

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = cfg.get("MAIL_FROM", username)
        msg["To"] = recipient
        msg.set_content(body)

        with smtplib.SMTP(server, int(cfg.get("MAIL_PORT", 587)), timeout=5) as smtp:
            smtp.starttls()
            smtp.login(username, password)
            smtp.send_message(msg)
        return "Delivered (In-App + Email)"
    except Exception:
        return "In-App Only (Email fallback)"


def create_notification(
    notification_type: str,
    title: str,
    message: str,
    user_id: Optional[int] = None,
    event_id: Optional[int] = None,
    recipient_email: Optional[str] = None,
) -> Notification:
    delivery_status = "Delivered"
    channel = "In-App"
    if recipient_email:
        delivery_status = _try_send_email(recipient_email, f"[EventSphere] {title}", message)
        if "Email)" in delivery_status:
            channel = "Both"

    notif = Notification(
        user_id=user_id,
        event_id=event_id,
        notification_type=notification_type,
        title=title,
        message=message,
        channel=channel,
        delivery_status=delivery_status,
        is_read=False,
    )
    db.session.add(notif)
    db.session.commit()
    return notif


def notify_registration(registration, ticket) -> Notification:
    attendee_name = registration.attendee.full_name if registration.attendee else "Attendee"
    attendee_email = registration.attendee.email if registration.attendee else None
    event_name = registration.event.name if registration.event else "Event"
    return create_notification(
        notification_type="Registration",
        title=f"Ticket Issued: {ticket.ticket_code}",
        message=f"{attendee_name} registered for '{event_name}'. Digital QR ticket {ticket.ticket_code} generated.",
        event_id=registration.event_id,
        recipient_email=attendee_email,
    )


def notify_event_update(event: Event, summary: str) -> Notification:
    return create_notification(
        notification_type="Event Update",
        title=f"Event Updated: {event.name}",
        message=summary,
        user_id=event.created_by,
        event_id=event.id,
    )


def notify_vendor_assignment(assignment) -> Notification:
    vendor_name = assignment.vendor.company_name if assignment.vendor else "Vendor"
    event_name = assignment.event.name if assignment.event else "Event"
    vendor_email = assignment.vendor.email if assignment.vendor else None
    return create_notification(
        notification_type="Vendor Assignment",
        title=f"Vendor Assigned: {vendor_name}",
        message=f"Vendor '{vendor_name}' was assigned to '{event_name}' ({assignment.service_description or 'Event Services'}).",
        event_id=assignment.event_id,
        recipient_email=vendor_email,
    )


def notify_expense_decision(expense, decision: str, comments: str = "") -> Notification:
    event_name = expense.event.name if expense.event else "Event"
    note_suffix = f" Note: {comments}" if comments else ""
    return create_notification(
        notification_type=f"Expense {decision}",
        title=f"Expense {decision}: {expense.title}",
        message=f"Expense '{expense.title}' (₹{expense.amount:,.2f}) for '{event_name}' was {decision.lower()}.{note_suffix}",
        user_id=expense.submitted_by,
        event_id=expense.event_id,
    )


def run_scheduled_event_reminders(days_ahead: int = 2) -> int:
    """Create upcoming event reminder notifications for events occurring within `days_ahead` days."""
    today = date.today()
    horizon = today + timedelta(days=days_ahead)
    upcoming = Event.query.filter(
        Event.status.in_(["Upcoming", "Ongoing"]),
        Event.event_date >= today,
        Event.event_date <= horizon,
    ).all()

    created_count = 0
    for ev in upcoming:
        existing = Notification.query.filter(
            Notification.event_id == ev.id,
            Notification.notification_type == "Event Reminder",
            Notification.created_at >= datetime.now(timezone.utc) - timedelta(hours=24),
        ).first()
        if existing:
            continue
        days_left = (ev.event_date - today).days
        when_label = "today" if days_left == 0 else f"in {days_left} day(s)"
        create_notification(
            notification_type="Event Reminder",
            title=f"Upcoming Event Reminder: {ev.name}",
            message=f"'{ev.name}' is scheduled {when_label} on {ev.event_date.isoformat()} at {ev.start_time.strftime('%H:%M')} ({ev.venue.name if ev.venue else 'Venue TBA'}).",
            user_id=ev.created_by,
            event_id=ev.id,
        )
        created_count += 1
    return created_count


def list_notifications(unread_only: bool = False, limit: int = 50) -> dict:
    query = Notification.query
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    items = query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit).all()
    unread_count = Notification.query.filter(Notification.is_read.is_(False)).count()
    return {
        "notifications": [n.to_dict() for n in items],
        "unread_count": unread_count,
    }


def mark_notification_read(notification_id: int) -> Notification:
    notif = db.session.get(Notification, notification_id)
    if not notif:
        raise ServiceError("Notification not found.", 404)
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.session.commit()
    return notif


def mark_all_notifications_read() -> int:
    now = datetime.now(timezone.utc)
    unread = Notification.query.filter(Notification.is_read.is_(False)).all()
    for n in unread:
        n.is_read = True
        n.read_at = now
    db.session.commit()
    return len(unread)

