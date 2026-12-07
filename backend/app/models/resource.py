from datetime import datetime, timezone
from app.extensions import db

RESOURCE_CATEGORIES = [
    "Equipment",
    "Staff",
    "Transportation",
    "Furniture",
    "Security",
    "Technology",
    "Other",
]

RESOURCE_STATUSES = ["Available", "Low Stock", "Depleted", "Maintenance"]


class Resource(db.Model):
    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    resource_code = db.Column(db.String(20), unique=True, nullable=True, index=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    resource_type = db.Column(db.String(60), nullable=False, index=True)
    total_quantity = db.Column(db.Integer, nullable=False, default=0)
    available_quantity = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(40), nullable=False, default="Available", index=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    allocations = db.relationship(
        "ResourceAllocation",
        back_populates="resource",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def sync_status(self):
        if self.status == "Maintenance":
            return
        if self.available_quantity <= 0:
            self.status = "Depleted"
        elif self.total_quantity > 0 and self.available_quantity <= max(1, int(self.total_quantity * 0.2)):
            self.status = "Low Stock"
        else:
            self.status = "Available"

    def to_dict(self):
        return {
            "id": self.id,
            "resource_code": self.resource_code or f"R{self.id:03d}",
            "name": self.name,
            "resource_type": self.resource_type,
            "total_quantity": self.total_quantity,
            "available_quantity": self.available_quantity,
            "allocated_quantity": max(0, self.total_quantity - self.available_quantity),
            "status": self.status,
            "description": self.description or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ResourceAllocation(db.Model):
    __tablename__ = "resource_allocations"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity_allocated = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Allocated", index=True)
    notes = db.Column(db.String(255), nullable=True)
    allocated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    released_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    event = db.relationship("Event", back_populates="resource_allocations")
    resource = db.relationship("Resource", back_populates="allocations")

    __table_args__ = (
        db.Index("ix_res_alloc_event_resource", "event_id", "resource_id"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_date": self.event.event_date.isoformat() if self.event and self.event.event_date else None,
            "start_time": self.event.start_time.strftime("%H:%M") if self.event and self.event.start_time else None,
            "end_time": self.event.end_time.strftime("%H:%M") if self.event and self.event.end_time else None,
            "resource_id": self.resource_id,
            "resource_code": self.resource.resource_code or f"R{self.resource_id:03d}" if self.resource else None,
            "resource_name": self.resource.name if self.resource else None,
            "resource_type": self.resource.resource_type if self.resource else None,
            "quantity_allocated": self.quantity_allocated,
            "status": self.status,
            "notes": self.notes or "",
            "allocated_at": self.allocated_at.isoformat() if self.allocated_at else None,
            "released_at": self.released_at.isoformat() if self.released_at else None,
        }


class ResourceUtilization(db.Model):
    __tablename__ = "resource_utilization"

    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(
        db.Integer, db.ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=True, index=True
    )
    utilization_percentage = db.Column(db.Float, nullable=False, default=0.0)
    peak_allocated = db.Column(db.Integer, nullable=False, default=0)
    total_quantity = db.Column(db.Integer, nullable=False, default=0)
    is_overbooked = db.Column(db.Boolean, nullable=False, default=False)
    is_unused = db.Column(db.Boolean, nullable=False, default=False)
    recommendation = db.Column(db.String(300), nullable=True)
    analyzed_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    resource = db.relationship("Resource")
    event = db.relationship("Event")

    def to_dict(self):
        return {
            "id": self.id,
            "resource_id": self.resource_id,
            "resource_name": self.resource.name if self.resource else None,
            "event_id": self.event_id,
            "utilization_percentage": round(float(self.utilization_percentage), 2),
            "peak_allocated": self.peak_allocated,
            "total_quantity": self.total_quantity,
            "is_overbooked": self.is_overbooked,
            "is_unused": self.is_unused,
            "recommendation": self.recommendation or "",
            "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None,
        }

