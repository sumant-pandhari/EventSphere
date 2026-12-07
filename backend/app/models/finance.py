from datetime import datetime, timezone
from app.extensions import db

EXPENSE_CATEGORIES = [
    "Venue",
    "Catering",
    "Staffing",
    "Marketing",
    "Logistics",
    "Equipment",
    "Transportation",
    "Other",
]

EXPENSE_STATUSES = ["Pending", "Approved", "Rejected"]

SPONSORSHIP_CATEGORIES = [
    "Title",
    "Platinum",
    "Gold",
    "Silver",
    "Bronze",
    "Media",
    "Community",
    "Other",
]

SPONSOR_PAYMENT_STATUSES = ["Pending", "Confirmed", "Cancelled"]


class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer,
        db.ForeignKey("events.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    total_allocated_budget = db.Column(db.Float, nullable=False, default=0.0)
    total_expenses = db.Column(db.Float, nullable=False, default=0.0)
    remaining_balance = db.Column(db.Float, nullable=False, default=0.0)
    utilization_percentage = db.Column(db.Float, nullable=False, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    event = db.relationship(
        "Event", backref=db.backref("budget_record", uselist=False, cascade="all, delete-orphan")
    )

    def recalculate(self, approved_total: float) -> None:
        self.total_expenses = round(float(approved_total), 2)
        self.remaining_balance = round(
            float(self.total_allocated_budget or 0.0) - self.total_expenses, 2
        )
        if self.total_allocated_budget and self.total_allocated_budget > 0:
            self.utilization_percentage = round(
                (self.total_expenses / float(self.total_allocated_budget)) * 100.0, 2
            )
        else:
            self.utilization_percentage = 0.0

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "event_code": self.event.event_code if self.event else None,
            "event_date": (
                self.event.event_date.isoformat()
                if self.event and self.event.event_date
                else None
            ),
            "total_allocated_budget": round(float(self.total_allocated_budget or 0.0), 2),
            "total_expenses": round(float(self.total_expenses or 0.0), 2),
            "remaining_balance": round(float(self.remaining_balance or 0.0), 2),
            "utilization_percentage": round(float(self.utilization_percentage or 0.0), 2),
            "notes": self.notes or "",
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    expense_code = db.Column(db.String(30), unique=True, nullable=True, index=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(60), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    expense_date = db.Column(db.Date, nullable=False, index=True)
    vendor_id = db.Column(
        db.Integer, db.ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True
    )
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    submitted_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    event = db.relationship("Event", backref=db.backref("expenses", lazy="dynamic"))
    vendor = db.relationship("Vendor")
    approvals = db.relationship(
        "ApprovalHistory",
        back_populates="expense",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    __table_args__ = (db.Index("ix_expenses_event_status", "event_id", "status"),)

    def to_dict(self):
        latest_approval = self.approvals.order_by(ApprovalHistory.id.desc()).first()
        return {
            "id": self.id,
            "expense_code": self.expense_code or f"EXP-{self.id:03d}",
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "title": self.title,
            "category": self.category,
            "amount": round(float(self.amount or 0.0), 2),
            "expense_date": self.expense_date.isoformat() if self.expense_date else None,
            "vendor_id": self.vendor_id,
            "vendor_name": self.vendor.company_name if self.vendor else None,
            "description": self.description or "",
            "status": self.status,
            "latest_comment": latest_approval.comments if latest_approval else "",
            "decided_at": (
                latest_approval.decided_at.isoformat()
                if latest_approval and latest_approval.decided_at
                else None
            ),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ApprovalHistory(db.Model):
    __tablename__ = "approval_history"

    id = db.Column(db.Integer, primary_key=True)
    expense_id = db.Column(
        db.Integer, db.ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision = db.Column(db.String(30), nullable=False, index=True)
    comments = db.Column(db.Text, nullable=True)
    decided_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    expense = db.relationship("Expense", back_populates="approvals")
    decider = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "expense_id": self.expense_id,
            "expense_code": self.expense.expense_code if self.expense else None,
            "expense_title": self.expense.title if self.expense else None,
            "amount": round(float(self.expense.amount), 2) if self.expense else 0.0,
            "event_id": self.expense.event_id if self.expense else None,
            "event_name": (
                self.expense.event.name if self.expense and self.expense.event else None
            ),
            "decision": self.decision,
            "comments": self.comments or "",
            "decided_by": self.decided_by,
            "decider_name": self.decider.full_name if self.decider else "Organizer",
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
        }


class Sponsor(db.Model):
    __tablename__ = "sponsors"

    id = db.Column(db.Integer, primary_key=True)
    sponsor_code = db.Column(db.String(30), unique=True, nullable=True, index=True)
    sponsor_name = db.Column(db.String(140), nullable=False)
    company = db.Column(db.String(160), nullable=False, index=True)
    contact_info = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(160), nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    sponsorship_amount = db.Column(db.Float, nullable=False, default=0.0)
    sponsorship_category = db.Column(db.String(60), nullable=False, index=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    payment_status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    event = db.relationship("Event", backref=db.backref("sponsors", lazy="dynamic"))

    def to_dict(self):
        return {
            "id": self.id,
            "sponsor_code": self.sponsor_code or f"SPN-{self.id:03d}",
            "sponsor_name": self.sponsor_name,
            "company": self.company,
            "contact_info": self.contact_info,
            "email": self.email or "",
            "phone": self.phone or "",
            "sponsorship_amount": round(float(self.sponsorship_amount or 0.0), 2),
            "sponsorship_category": self.sponsorship_category,
            "event_id": self.event_id,
            "event_name": self.event.name if self.event else None,
            "payment_status": self.payment_status,
            "notes": self.notes or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

