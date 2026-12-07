from datetime import datetime, timezone
from app.extensions import db

VENDOR_CATEGORIES = [
    "Catering",
    "Decoration",
    "Photography",
    "Videography",
    "Sound systems",
    "Lighting",
    "Transportation",
    "Venue",
    "Equipment",
    "Other",
]

VENDOR_APPROVAL_STATUSES = ["Pending", "Approved", "Rejected"]
CONTRACT_STATUSES = ["Draft", "Active", "Pending", "Completed", "Terminated"]
ASSIGNMENT_STATUSES = ["Assigned", "Confirmed", "In Progress", "Completed", "Cancelled"]


class Vendor(db.Model):
    __tablename__ = "vendors"

    id = db.Column(db.Integer, primary_key=True)
    vendor_code = db.Column(db.String(20), unique=True, nullable=True, index=True)
    vendor_name = db.Column(db.String(140), nullable=False, index=True)
    company_name = db.Column(db.String(160), nullable=False, index=True)
    contact_person = db.Column(db.String(140), nullable=True)
    email = db.Column(db.String(160), nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.String(300), nullable=False)
    service_category = db.Column(db.String(60), nullable=False, index=True)
    approval_status = db.Column(
        db.String(30), nullable=False, default="Pending", index=True
    )
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    contracts = db.relationship(
        "Contract", back_populates="vendor", cascade="all, delete-orphan", lazy="dynamic"
    )
    assignments = db.relationship(
        "VendorAssignment", back_populates="vendor", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self):
        latest_contract = self.contracts.order_by(Contract.id.desc()).first()
        return {
            "id": self.id,
            "vendor_code": self.vendor_code or f"VND-{self.id:03d}",
            "vendor_name": self.vendor_name,
            "company_name": self.company_name,
            "contact_person": self.contact_person or self.vendor_name,
            "email": self.email,
            "phone": self.phone,
            "address": self.address,
            "service_category": self.service_category,
            "approval_status": self.approval_status,
            "contract_status": latest_contract.contract_status if latest_contract else "Draft",
            "contract_start_date": (
                latest_contract.start_date.isoformat()
                if latest_contract and latest_contract.start_date
                else None
            ),
            "contract_end_date": (
                latest_contract.end_date.isoformat()
                if latest_contract and latest_contract.end_date
                else None
            ),
            "payment_terms": latest_contract.payment_terms if latest_contract else "",
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Contract(db.Model):
    __tablename__ = "contracts"

    id = db.Column(db.Integer, primary_key=True)
    contract_code = db.Column(db.String(30), unique=True, nullable=True, index=True)
    vendor_id = db.Column(
        db.Integer, db.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contract_status = db.Column(db.String(30), nullable=False, default="Draft", index=True)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    payment_terms = db.Column(db.String(200), nullable=True)
    contract_value = db.Column(db.Float, nullable=False, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    vendor = db.relationship("Vendor", back_populates="contracts")

    def to_dict(self):
        return {
            "id": self.id,
            "contract_code": self.contract_code or f"CNT-{self.id:03d}",
            "vendor_id": self.vendor_id,
            "vendor_name": self.vendor.vendor_name if self.vendor else None,
            "company_name": self.vendor.company_name if self.vendor else None,
            "contract_status": self.contract_status,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "payment_terms": self.payment_terms or "",
            "contract_value": round(float(self.contract_value or 0.0), 2),
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class VendorAssignment(db.Model):
    __tablename__ = "vendor_assignments"

    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(
        db.Integer, db.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    service_description = db.Column(db.String(255), nullable=True)
    assignment_status = db.Column(
        db.String(30), nullable=False, default="Assigned", index=True
    )
    agreed_amount = db.Column(db.Float, nullable=False, default=0.0)
    communication_log = db.Column(db.Text, nullable=True)
    assigned_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    vendor = db.relationship("Vendor", back_populates="assignments")
    event = db.relationship("Event", backref=db.backref("vendor_assignments", lazy="dynamic"))

    __table_args__ = (
        db.Index("ix_vendor_assign_event_vendor", "event_id", "vendor_id"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "vendor_id": self.vendor_id,
            "vendor_code": self.vendor.vendor_code if self.vendor else None,
            "vendor_name": self.vendor.vendor_name if self.vendor else None,
            "company_name": self.vendor.company_name if self.vendor else None,
            "service_category": self.vendor.service_category if self.vendor else None,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_date": self.event.event_date.isoformat() if self.event and self.event.event_date else None,
            "service_description": self.service_description or "",
            "assignment_status": self.assignment_status,
            "agreed_amount": round(float(self.agreed_amount or 0.0), 2),
            "communication_log": self.communication_log or "",
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

