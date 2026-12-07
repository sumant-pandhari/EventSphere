from datetime import datetime, timezone
from app.extensions import db

ATTENDEE_CATEGORIES = [
    "VIP",
    "Guest",
    "Speaker",
    "Sponsor",
    "Volunteer",
    "General",
]

REGISTRATION_STATUSES = ["Confirmed", "Cancelled"]


class Attendee(db.Model):
    __tablename__ = "attendees"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(140), nullable=False, index=True)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    organization = db.Column(db.String(160), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    registrations = db.relationship(
        "Registration", back_populates="attendee", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "organization": self.organization or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    attendee_id = db.Column(
        db.Integer, db.ForeignKey("attendees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category = db.Column(db.String(40), nullable=False, default="General", index=True)
    status = db.Column(db.String(30), nullable=False, default="Confirmed", index=True)
    registered_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    cancelled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    attendee = db.relationship("Attendee", back_populates="registrations")
    event = db.relationship("Event", backref=db.backref("registrations", lazy="dynamic"))
    ticket = db.relationship(
        "Ticket", back_populates="registration", uselist=False, cascade="all, delete-orphan"
    )
    attendance = db.relationship(
        "Attendance", back_populates="registration", uselist=False, cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.UniqueConstraint("attendee_id", "event_id", name="uq_reg_attendee_event"),
        db.Index("ix_reg_event_status", "event_id", "status"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "attendee_id": self.attendee_id,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_code": self.event.event_code if self.event else None,
            "event_date": self.event.event_date.isoformat() if self.event and self.event.event_date else None,
            "full_name": self.attendee.full_name if self.attendee else None,
            "email": self.attendee.email if self.attendee else None,
            "phone": self.attendee.phone if self.attendee else None,
            "organization": self.attendee.organization if self.attendee else "",
            "category": self.category,
            "status": self.status,
            "ticket_code": self.ticket.ticket_code if self.ticket else None,
            "ticket_status": self.ticket.status if self.ticket else None,
            "checked_in": bool(self.attendance),
            "checked_in_at": (
                self.attendance.checked_in_at.isoformat() if self.attendance else None
            ),
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
        }


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    ticket_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    registration_id = db.Column(
        db.Integer,
        db.ForeignKey("registrations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    attendee_id = db.Column(
        db.Integer, db.ForeignKey("attendees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    qr_payload = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Valid", index=True)
    issued_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    registration = db.relationship("Registration", back_populates="ticket")
    event = db.relationship("Event")
    attendee = db.relationship("Attendee")

    def to_dict(self):
        return {
            "id": self.id,
            "ticket_code": self.ticket_code,
            "registration_id": self.registration_id,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_code": self.event.event_code if self.event else None,
            "event_date": self.event.event_date.isoformat() if self.event and self.event.event_date else None,
            "start_time": self.event.start_time.strftime("%H:%M") if self.event and self.event.start_time else None,
            "end_time": self.event.end_time.strftime("%H:%M") if self.event and self.event.end_time else None,
            "venue_name": self.event.venue.name if self.event and self.event.venue else None,
            "venue_address": self.event.venue.address if self.event and self.event.venue else None,
            "attendee_id": self.attendee_id,
            "attendee_name": self.attendee.full_name if self.attendee else None,
            "attendee_email": self.attendee.email if self.attendee else None,
            "attendee_phone": self.attendee.phone if self.attendee else None,
            "attendee_category": self.registration.category if self.registration else None,
            "registration_status": self.registration.status if self.registration else None,
            "status": self.status,
            "checked_in": bool(self.registration and self.registration.attendance),
            "checked_in_at": (
                self.registration.attendance.checked_in_at.isoformat()
                if self.registration and self.registration.attendance
                else None
            ),
            "qr_payload": self.qr_payload,
            "issued_at": self.issued_at.isoformat() if self.issued_at else None,
        }


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(
        db.Integer,
        db.ForeignKey("registrations.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    ticket_id = db.Column(
        db.Integer,
        db.ForeignKey("tickets.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    attendee_id = db.Column(
        db.Integer, db.ForeignKey("attendees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    check_in_status = db.Column(db.String(30), nullable=False, default="Present")
    verification_method = db.Column(db.String(30), nullable=False, default="QR Scan")
    checked_in_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    checked_in_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    registration = db.relationship("Registration", back_populates="attendance")
    ticket = db.relationship("Ticket")
    event = db.relationship("Event")
    attendee = db.relationship("Attendee")

    def to_dict(self):
        return {
            "id": self.id,
            "registration_id": self.registration_id,
            "ticket_id": self.ticket_id,
            "ticket_code": self.ticket.ticket_code if self.ticket else None,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "attendee_id": self.attendee_id,
            "attendee_name": self.attendee.full_name if self.attendee else None,
            "attendee_email": self.attendee.email if self.attendee else None,
            "category": self.registration.category if self.registration else None,
            "check_in_status": self.check_in_status,
            "verification_method": self.verification_method,
            "checked_in_at": self.checked_in_at.isoformat() if self.checked_in_at else None,
        }

