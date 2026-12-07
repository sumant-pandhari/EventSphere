from datetime import datetime, timezone
from app.extensions import db

EVENT_CATEGORIES = [
    "Conference",
    "Seminar",
    "Workshop",
    "College Event",
    "Corporate Event",
    "Exhibition",
    "Sports Event",
    "Other",
]

EVENT_STATUSES = [
    "Draft",
    "Upcoming",
    "Ongoing",
    "Completed",
    "Cancelled",
]


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    event_code = db.Column(db.String(20), unique=True, nullable=True, index=True)
    name = db.Column(db.String(180), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(60), nullable=False, index=True)
    event_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    expected_attendees = db.Column(db.Integer, nullable=False, default=0)
    max_capacity = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(40), nullable=False, default="Draft", index=True)
    budget = db.Column(db.Float, nullable=False, default=0.0)
    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    venue = db.relationship("Venue", back_populates="events")
    organizer = db.relationship("User", back_populates="events")
    resource_allocations = db.relationship(
        "ResourceAllocation",
        back_populates="event",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    __table_args__ = (
        db.Index("ix_events_venue_date", "venue_id", "event_date"),
        db.Index("ix_events_status_date", "status", "event_date"),
    )

    def to_dict(self, include_details: bool = False):
        data = {
            "id": self.id,
            "event_code": self.event_code or f"EVT-{self.id:03d}",
            "name": self.name,
            "description": self.description or "",
            "category": self.category,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "start_time": self.start_time.strftime("%H:%M") if self.start_time else None,
            "end_time": self.end_time.strftime("%H:%M") if self.end_time else None,
            "venue_id": self.venue_id,
            "venue_name": self.venue.name if self.venue else None,
            "venue_capacity": self.venue.capacity if self.venue else None,
            "expected_attendees": self.expected_attendees,
            "max_capacity": self.max_capacity,
            "status": self.status,
            "budget": round(float(self.budget or 0.0), 2),
            "created_by": self.created_by,
            "organizer_name": self.organizer.full_name if self.organizer else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_details:
            data["venue"] = self.venue.to_dict() if self.venue else None
            data["resource_allocations"] = [
                alloc.to_dict() for alloc in self.resource_allocations.all()
            ]
        return data

