import io
from typing import Optional
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from app.extensions import db
from app.models.attendee import Attendance, Attendee, Registration, Ticket
from app.models.event import Event
from app.models.finance import Budget, Expense
from app.models.resource import Resource, ResourceAllocation
from app.models.vendor import Vendor, VendorAssignment
from app.utils.errors import ServiceError
from app.utils.validators import parse_date


def _apply_event_date_filters(query, event_id: Optional[int], date_from: str, date_to: str):
    if event_id:
        query = query.filter(Event.id == event_id)
    if date_from:
        df = parse_date(date_from)
        if df:
            query = query.filter(Event.event_date >= df)
    if date_to:
        dt = parse_date(date_to)
        if dt:
            query = query.filter(Event.event_date <= dt)
    return query


def build_report_data(
    report_type: str,
    event_id: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
) -> dict:
    if report_type == "attendees":
        q = (
            db.session.query(Registration, Attendee, Event, Ticket)
            .join(Attendee, Registration.attendee_id == Attendee.id)
            .join(Event, Registration.event_id == Event.id)
            .outerjoin(Ticket, Ticket.registration_id == Registration.id)
        )
        q = _apply_event_date_filters(q, event_id, date_from, date_to)
        rows = [
            {
                "Event": ev.name,
                "Event Date": ev.event_date.isoformat(),
                "Attendee": att.full_name,
                "Email": att.email,
                "Phone": att.phone,
                "Category": reg.category,
                "Ticket ID": tkt.ticket_code if tkt else "—",
                "Status": reg.status,
            }
            for reg, att, ev, tkt in q.order_by(Registration.id.desc()).all()
        ]
        return {"title": "Attendee Registration Report", "rows": rows}

    if report_type == "budgets":
        q = db.session.query(Event).outerjoin(Budget, Budget.event_id == Event.id)
        q = _apply_event_date_filters(q, event_id, date_from, date_to)
        events = q.order_by(Event.event_date.asc()).all()
        exp_sums = dict(
            db.session.query(Expense.event_id, func.coalesce(func.sum(Expense.amount), 0.0))
            .filter(Expense.status == "Approved")
            .group_by(Expense.event_id)
            .all()
        )
        rows = []
        for ev in events:
            alloc = float(ev.budget or 0.0)
            spent = float(exp_sums.get(ev.id, 0.0))
            rem = alloc - spent
            util = round((spent / alloc) * 100.0, 2) if alloc > 0 else 0.0
            rows.append(
                {
                    "Event Code": ev.event_code,
                    "Event Name": ev.name,
                    "Date": ev.event_date.isoformat(),
                    "Allocated Budget": round(alloc, 2),
                    "Approved Expenses": round(spent, 2),
                    "Remaining Balance": round(rem, 2),
                    "Utilization (%)": util,
                }
            )
        return {"title": "Event-wise Budget Report", "rows": rows}

    if report_type == "vendors":
        q = (
            db.session.query(VendorAssignment, Vendor, Event)
            .join(Vendor, VendorAssignment.vendor_id == Vendor.id)
            .join(Event, VendorAssignment.event_id == Event.id)
        )
        q = _apply_event_date_filters(q, event_id, date_from, date_to)
        rows = [
            {
                "Vendor Code": v.vendor_code,
                "Company": v.company_name,
                "Category": v.service_category,
                "Approval": v.approval_status,
                "Event": ev.name,
                "Event Date": ev.event_date.isoformat(),
                "Assignment Status": a.assignment_status,
                "Agreed Amount": round(float(a.agreed_amount or 0.0), 2),
            }
            for a, v, ev in q.order_by(VendorAssignment.id.desc()).all()
        ]
        return {"title": "Vendor Performance Report", "rows": rows}

    if report_type == "attendance":
        q = db.session.query(Event)
        q = _apply_event_date_filters(q, event_id, date_from, date_to)
        events = q.order_by(Event.event_date.asc()).all()
        rows = []
        for ev in events:
            conf = Registration.query.filter_by(event_id=ev.id, status="Confirmed").count()
            canc = Registration.query.filter_by(event_id=ev.id, status="Cancelled").count()
            pres = (
                Attendance.query.join(Registration, Attendance.registration_id == Registration.id)
                .filter(Attendance.event_id == ev.id, Registration.status == "Confirmed")
                .count()
            )
            pct = round((pres / conf) * 100.0, 2) if conf > 0 else 0.0
            rows.append(
                {
                    "Event Code": ev.event_code,
                    "Event Name": ev.name,
                    "Date": ev.event_date.isoformat(),
                    "Registered": conf,
                    "Present": pres,
                    "Absent": max(0, conf - pres),
                    "Cancelled": canc,
                    "Attendance (%)": pct,
                }
            )
        return {"title": "Event Attendance Report", "rows": rows}

    if report_type == "resources":
        resources = Resource.query.order_by(Resource.id.asc()).all()
        rows = []
        for r in resources:
            q = ResourceAllocation.query.join(Event, ResourceAllocation.event_id == Event.id).filter(
                ResourceAllocation.resource_id == r.id
            )
            q = _apply_event_date_filters(q, event_id, date_from, date_to)
            allocs = q.all()
            total_qty_alloc = sum(a.quantity_allocated for a in allocs if a.status == "Allocated")
            util = round((total_qty_alloc / r.total_quantity) * 100.0, 2) if r.total_quantity > 0 else 0.0
            rows.append(
                {
                    "Code": r.resource_code,
                    "Resource Name": r.name,
                    "Category": r.resource_type,
                    "Total Qty": r.total_quantity,
                    "Available Qty": r.available_quantity,
                    "Active Allocated": total_qty_alloc,
                    "Utilization (%)": util,
                    "Status": r.status,
                }
            )
        return {"title": "Resource Utilization Report", "rows": rows}

    raise ServiceError(
        "Invalid report_type. Allowed: attendees, budgets, vendors, attendance, resources.",
        400,
    )


def export_report_csv(
    report_type: str,
    event_id: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
) -> bytes:
    report = build_report_data(report_type, event_id=event_id, date_from=date_from, date_to=date_to)
    df = pd.DataFrame(report["rows"])
    return df.to_csv(index=False).encode("utf-8")


def export_report_pdf(
    report_type: str,
    event_id: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
) -> bytes:
    report = build_report_data(report_type, event_id=event_id, date_from=date_from, date_to=date_to)
    rows = report["rows"]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(letter), topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"EventSphere — {report['title']}", styles["Title"]),
        Spacer(1, 10),
    ]

    if not rows:
        elements.append(Paragraph("No records match the selected filters.", styles["Normal"]))
    else:
        headers = list(rows[0].keys())
        table_data = [headers] + [[str(r.get(h, "")) for h in headers] for r in rows[:200]]
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(table)

    doc.build(elements)
    return buf.getvalue()

