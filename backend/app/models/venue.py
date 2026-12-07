from datetime import datetime, timezone
from app.extensions import db

VENUE_TYPES = [
    "Auditorium",
    "Conference Hall",
    "Seminar Hall",
    "Open Ground",
    "Banquet Hall",
    "Classroom",
    "Other",
]

VENUE_AVAILABILITY_STATUSES = ["Available", "Maintenance", "Unavailable"]


class Venue(db.Model):
    __tablename__ = "venues"

    id = db.Column(db.Integer, primary_key=True)
    venue_code = db.Column(db.String(20), unique=True, nullable=True, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    venue_type = db.Column(db.String(60), nullable=False, index=True)
    address = db.Column(db.String(300), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=True)
    availability_status = db.Column(
        db.String(40), nullable=False, default="Available", index=True
    )
    facilities = db.Column(db.Text, nullable=True)  # Comma-separated or JSON string
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    events = db.relationship("Event", back_populates="venue", lazy="dynamic")

    def to_dict(self):
        facilities_list = [
            f.strip() for f in (self.facilities or "").split(",") if f.strip()
        ]
        return {
            "id": self.id,
            "venue_code": self.venue_code or f"V{self.id:03d}",
            "name": self.name,
            "venue_type": self.venue_type,
            "address": self.address,
            "capacity": self.capacity,
            "description": self.description or "",
            "availability_status": self.availability_status,
            "facilities": facilities_list,
            "facilities_text": self.facilities or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

