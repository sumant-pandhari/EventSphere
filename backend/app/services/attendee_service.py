import base64
import io
import json
import secrets
from datetime import datetime, timezone
from typing import Optional
import qrcode
from sqlalchemy import or_
from app.extensions import db
from app.models.attendee import (
    ATTENDEE_CATEGORIES,
    Attendance,
    Attendee,
    Registration,
    Ticket,
)
from app.models.event import Event
from app.utils.errors import ServiceError
from app.utils.validators import validate_email, validate_phone


def generate_qr_png_bytes(payload_str: str) -> bytes:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(payload_str)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_qr_data_uri(payload_str: str) -> str:
    b64 = base64.b64encode(generate_qr_png_bytes(payload_str)).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _build_ticket_code(event_id: int) -> str:
    token = secrets.token_hex(3).upper()
    return f"TKT-{event_id:03d}-{token}"


def register_attendee(data: dict) -> dict:
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    organization = (data.get("organization") or "").strip() or None
    category = (data.get("category") or "General").strip()

    try:
        event_id = int(data.get("event_id"))
    except (TypeError, ValueError):
        raise ServiceError("A valid event_id is required.", 400)

    if not full_name or len(full_name) < 2:
        raise ServiceError("Full name is required.", 400)
    if not validate_email(email):
        raise ServiceError("A valid email address is required.", 400)
    if not validate_phone(phone):
        raise ServiceError("A valid phone number (7-20 digits) is required.", 400)
    if category not in ATTENDEE_CATEGORIES:
        raise ServiceError(
            f"Invalid attendee category. Allowed: {', '.join(ATTENDEE_CATEGORIES)}", 400
        )

    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)
    if event.status in ("Cancelled", "Completed"):
        raise ServiceError(
            f"Registration is closed because event status is '{event.status}'.", 400
        )

    effective_cap = event.max_capacity or (event.venue.capacity if event.venue else 0)
    confirmed_count = Registration.query.filter_by(
        event_id=event.id, status="Confirmed"
    ).count()
    if effective_cap > 0 and confirmed_count >= effective_cap:
        raise ServiceError(
            f"Event '{event.name}' has reached maximum capacity ({effective_cap}).", 409
        )

    try:
        attendee = Attendee.query.filter_by(email=email).first()
        if attendee:
            # Update latest contact info if provided
            attendee.full_name = full_name
            attendee.phone = phone
            if organization is not None:
                attendee.organization = organization
        else:
            attendee = Attendee(
                full_name=full_name,
                email=email,
                phone=phone,
                organization=organization,
            )
            db.session.add(attendee)
            db.session.flush()

        existing_reg = Registration.query.filter_by(
            attendee_id=attendee.id, event_id=event.id
        ).first()
        if existing_reg:
            if existing_reg.status == "Confirmed":
                raise ServiceError(
                    "This email is already registered for the selected event.", 409
                )
            # Reactivate previously cancelled registration with a fresh valid ticket
            existing_reg.status = "Confirmed"
            existing_reg.category = category
            existing_reg.cancelled_at = None
            existing_reg.registered_at = datetime.now(timezone.utc)
            reg = existing_reg
            if reg.ticket:
                reg.ticket.status = "Valid"
                ticket = reg.ticket
            else:
                code = _build_ticket_code(event.id)
                payload = json.dumps({"ticket_code": code, "event_id": event.id})
                ticket = Ticket(
                    ticket_code=code,
                    registration_id=reg.id,
                    event_id=event.id,
                    attendee_id=attendee.id,
                    qr_payload=payload,
                    status="Valid",
                )
                db.session.add(ticket)
        else:
            reg = Registration(
                attendee_id=attendee.id,
                event_id=event.id,
                category=category,
                status="Confirmed",
            )
            db.session.add(reg)
            db.session.flush()

            code = _build_ticket_code(event.id)
            while Ticket.query.filter_by(ticket_code=code).first() is not None:
                code = _build_ticket_code(event.id)

            payload = json.dumps({"ticket_code": code, "event_id": event.id})
            ticket = Ticket(
                ticket_code=code,
                registration_id=reg.id,
                event_id=event.id,
                attendee_id=attendee.id,
                qr_payload=payload,
                status="Valid",
            )
            db.session.add(ticket)

        db.session.commit()

        # Milestone 3 hook: generate in-app notification if Notification service is loaded
        try:
            from app.services.notification_service import notify_registration

            notify_registration(reg, ticket)
        except Exception:
            pass

        ticket_dict = ticket.to_dict()
        ticket_dict["qr_code_data_uri"] = generate_qr_data_uri(ticket.qr_payload)
        return {"registration": reg.to_dict(), "ticket": ticket_dict}
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Registration failed: {str(exc)}", 500)


def list_registrations(
    search: str = "",
    event_id: Optional[int] = None,
    category: str = "",
    status: str = "",
    page: int = 1,
    per_page: int = 20,
):
    query = Registration.query.join(Attendee, Registration.attendee_id == Attendee.id)
    if search:
        like = f"%{search.strip()}%"
        query = query.outerjoin(Ticket, Ticket.registration_id == Registration.id).filter(
            or_(
                Attendee.full_name.ilike(like),
                Attendee.email.ilike(like),
                Attendee.phone.ilike(like),
                Ticket.ticket_code.ilike(like),
            )
        )
    if event_id:
        query = query.filter(Registration.event_id == event_id)
    if category:
        query = query.filter(Registration.category == category)
    if status:
        query = query.filter(Registration.status == status)

    pagination = query.order_by(Registration.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "registrations": [r.to_dict() for r in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def get_registration(registration_id: int) -> Registration:
    reg = db.session.get(Registration, registration_id)
    if not reg:
        raise ServiceError("Registration not found.", 404)
    return reg


def update_registration(registration_id: int, data: dict) -> Registration:
    reg = get_registration(registration_id)
    attendee = reg.attendee

    if "full_name" in data:
        fn = (data["full_name"] or "").strip()
        if len(fn) < 2:
            raise ServiceError("Full name must be at least 2 characters.", 400)
        attendee.full_name = fn
    if "email" in data:
        em = (data["email"] or "").strip().lower()
        if not validate_email(em):
            raise ServiceError("Invalid email address.", 400)
        other = Attendee.query.filter(Attendee.email == em, Attendee.id != attendee.id).first()
        if other:
            raise ServiceError("Another attendee already uses this email address.", 409)
        attendee.email = em
    if "phone" in data:
        ph = (data["phone"] or "").strip()
        if not validate_phone(ph):
            raise ServiceError("Invalid phone number.", 400)
        attendee.phone = ph
    if "organization" in data:
        attendee.organization = (data["organization"] or "").strip() or None
    if "category" in data:
        cat = (data["category"] or "").strip()
        if cat not in ATTENDEE_CATEGORIES:
            raise ServiceError("Invalid attendee category.", 400)
        reg.category = cat

    db.session.commit()
    return reg


def cancel_registration(registration_id: int) -> Registration:
    reg = get_registration(registration_id)
    if reg.status == "Cancelled":
        return reg
    reg.status = "Cancelled"
    reg.cancelled_at = datetime.now(timezone.utc)
    if reg.ticket:
        reg.ticket.status = "Cancelled"
    db.session.commit()
    return reg


def _extract_ticket_code(raw_input: str) -> str:
    cleaned = (raw_input or "").strip()
    if cleaned.startswith("{"):
        try:
            parsed = json.loads(cleaned)
            return str(parsed.get("ticket_code") or "").strip()
        except json.JSONDecodeError:
            return cleaned
    return cleaned


def get_ticket_by_code(ticket_code: str, include_qr: bool = True) -> dict:
    code = _extract_ticket_code(ticket_code)
    ticket = Ticket.query.filter_by(ticket_code=code).first()
    if not ticket:
        raise ServiceError("Ticket not found or invalid ticket ID.", 404)
    data = ticket.to_dict()
    if include_qr:
        data["qr_code_data_uri"] = generate_qr_data_uri(ticket.qr_payload)
    return data


def verify_ticket(ticket_input: str) -> dict:
    code = _extract_ticket_code(ticket_input)
    if not code:
        return {"valid": False, "reason": "Ticket ID or QR payload is required."}

    ticket = Ticket.query.filter_by(ticket_code=code).first()
    if not ticket:
        return {"valid": False, "reason": "Invalid ticket ID. No matching ticket exists."}

    reg = ticket.registration
    if not reg or reg.status == "Cancelled" or ticket.status == "Cancelled":
        return {
            "valid": False,
            "reason": "This ticket has been cancelled and is no longer valid.",
            "ticket": ticket.to_dict(),
        }
    if ticket.event and ticket.event.status == "Cancelled":
        return {
            "valid": False,
            "reason": "The associated event has been cancelled.",
            "ticket": ticket.to_dict(),
        }

    return {
        "valid": True,
        "already_checked_in": bool(reg.attendance),
        "reason": (
            "Ticket is valid (already checked in)."
            if reg.attendance
            else "Ticket is valid and ready for check-in."
        ),
        "ticket": ticket.to_dict(),
    }


def check_in_attendee(
    ticket_input: str,
    user_id: Optional[int] = None,
    verification_method: str = "QR Scan",
) -> dict:
    code = _extract_ticket_code(ticket_input)
    if not code:
        raise ServiceError("Ticket ID or QR payload is required.", 400)

    ticket = Ticket.query.filter_by(ticket_code=code).first()
    if not ticket:
        raise ServiceError("Invalid ticket ID. Ticket does not exist.", 404)

    reg = ticket.registration
    if not reg or reg.status == "Cancelled" or ticket.status == "Cancelled":
        raise ServiceError(
            "Check-in rejected: this registration/ticket has been cancelled.", 400
        )

    if ticket.event and ticket.event.status == "Cancelled":
        raise ServiceError("Check-in rejected: the event has been cancelled.", 400)

    existing_att = Attendance.query.filter_by(registration_id=reg.id).first()
    if existing_att:
        raise ServiceError(
            f"Duplicate check-in rejected: attendee already checked in at {existing_att.checked_in_at.strftime('%Y-%m-%d %H:%M:%S UTC')}.",
            409,
        )

    att = Attendance(
        registration_id=reg.id,
        ticket_id=ticket.id,
        event_id=reg.event_id,
        attendee_id=reg.attendee_id,
        check_in_status="Present",
        verification_method=verification_method,
        checked_in_by=user_id,
    )
    db.session.add(att)
    db.session.commit()
    return {"attendance": att.to_dict(), "ticket": ticket.to_dict()}


def get_attendance_summary(event_id: Optional[int] = None) -> dict:
    reg_q = Registration.query
    att_q = Attendance.query
    if event_id:
        reg_q = reg_q.filter(Registration.event_id == event_id)
        att_q = att_q.filter(Attendance.event_id == event_id)

    total_registered = reg_q.filter(Registration.status == "Confirmed").count()
    total_cancelled = reg_q.filter(Registration.status == "Cancelled").count()
    total_present = (
        att_q.join(Registration, Attendance.registration_id == Registration.id)
        .filter(Registration.status == "Confirmed")
        .count()
    )
    total_absent = max(0, total_registered - total_present)
    attendance_percentage = (
        round((total_present / total_registered) * 100, 2) if total_registered > 0 else 0.0
    )

    records = [a.to_dict() for a in att_q.order_by(Attendance.checked_in_at.desc()).limit(200).all()]
    return {
        "summary": {
            "total_registered": total_registered,
            "total_present": total_present,
            "total_absent": total_absent,
            "total_cancelled": total_cancelled,
            "attendance_percentage": attendance_percentage,
        },
        "records": records,
    }

