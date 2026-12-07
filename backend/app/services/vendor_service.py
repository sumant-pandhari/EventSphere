from typing import Optional
from sqlalchemy import or_
from app.extensions import db
from app.models.event import Event
from app.models.vendor import (
    ASSIGNMENT_STATUSES,
    CONTRACT_STATUSES,
    VENDOR_APPROVAL_STATUSES,
    VENDOR_CATEGORIES,
    Contract,
    Vendor,
    VendorAssignment,
)
from app.utils.errors import ServiceError
from app.utils.validators import parse_date, validate_email, validate_phone


def list_vendors(
    search: str = "",
    service_category: str = "",
    approval_status: str = "",
    page: int = 1,
    per_page: int = 20,
):
    query = Vendor.query
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Vendor.vendor_name.ilike(like),
                Vendor.company_name.ilike(like),
                Vendor.email.ilike(like),
                Vendor.vendor_code.ilike(like),
            )
        )
    if service_category:
        query = query.filter(Vendor.service_category == service_category)
    if approval_status:
        query = query.filter(Vendor.approval_status == approval_status)

    pagination = query.order_by(Vendor.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "vendors": [v.to_dict() for v in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def get_vendor(vendor_id: int) -> Vendor:
    vendor = db.session.get(Vendor, vendor_id)
    if not vendor:
        raise ServiceError("Vendor not found.", 404)
    return vendor


def create_vendor(data: dict) -> Vendor:
    vendor_name = (data.get("vendor_name") or "").strip()
    company_name = (data.get("company_name") or "").strip()
    contact_person = (data.get("contact_person") or vendor_name).strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()
    service_category = (data.get("service_category") or "").strip()
    approval_status = (data.get("approval_status") or "Pending").strip()
    notes = (data.get("notes") or "").strip()

    if not vendor_name:
        raise ServiceError("Vendor name is required.", 400)
    if not company_name:
        raise ServiceError("Company name is required.", 400)
    if not validate_email(email):
        raise ServiceError("Valid email address is required.", 400)
    if not validate_phone(phone):
        raise ServiceError("Valid phone number is required.", 400)
    if not address:
        raise ServiceError("Vendor address is required.", 400)
    if service_category not in VENDOR_CATEGORIES:
        raise ServiceError(
            f"Invalid service category. Allowed: {', '.join(VENDOR_CATEGORIES)}", 400
        )
    if approval_status not in VENDOR_APPROVAL_STATUSES:
        raise ServiceError("Invalid approval status.", 400)

    vendor = Vendor(
        vendor_name=vendor_name,
        company_name=company_name,
        contact_person=contact_person,
        email=email,
        phone=phone,
        address=address,
        service_category=service_category,
        approval_status=approval_status,
        notes=notes,
    )
    db.session.add(vendor)
    db.session.flush()
    vendor.vendor_code = (data.get("vendor_code") or f"VND-{vendor.id:03d}").strip()

    # Create initial contract record if contract fields provided
    c_status = (data.get("contract_status") or "Draft").strip()
    if c_status not in CONTRACT_STATUSES:
        c_status = "Draft"
    start_date = parse_date(data.get("contract_start_date")) if data.get("contract_start_date") else None
    end_date = parse_date(data.get("contract_end_date")) if data.get("contract_end_date") else None
    if start_date and end_date and end_date < start_date:
        raise ServiceError("Contract end date cannot be before start date.", 400)

    contract = Contract(
        vendor_id=vendor.id,
        contract_status=c_status,
        start_date=start_date,
        end_date=end_date,
        payment_terms=(data.get("payment_terms") or "Net 30").strip(),
        contract_value=float(data.get("contract_value") or 0),
    )
    db.session.add(contract)
    db.session.flush()
    contract.contract_code = f"CNT-{contract.id:03d}"

    db.session.commit()
    return vendor


def update_vendor(vendor_id: int, data: dict) -> Vendor:
    vendor = get_vendor(vendor_id)
    if "vendor_name" in data and data["vendor_name"]:
        vendor.vendor_name = data["vendor_name"].strip()
    if "company_name" in data and data["company_name"]:
        vendor.company_name = data["company_name"].strip()
    if "contact_person" in data:
        vendor.contact_person = (data["contact_person"] or "").strip()
    if "email" in data:
        em = (data["email"] or "").strip().lower()
        if not validate_email(em):
            raise ServiceError("Valid email address is required.", 400)
        vendor.email = em
    if "phone" in data:
        ph = (data["phone"] or "").strip()
        if not validate_phone(ph):
            raise ServiceError("Valid phone number is required.", 400)
        vendor.phone = ph
    if "address" in data and data["address"]:
        vendor.address = data["address"].strip()
    if "service_category" in data:
        cat = (data["service_category"] or "").strip()
        if cat not in VENDOR_CATEGORIES:
            raise ServiceError("Invalid service category.", 400)
        vendor.service_category = cat
    if "approval_status" in data:
        st = (data["approval_status"] or "").strip()
        if st not in VENDOR_APPROVAL_STATUSES:
            raise ServiceError("Invalid approval status.", 400)
        vendor.approval_status = st
    if "notes" in data:
        vendor.notes = (data["notes"] or "").strip()

    # Update latest contract if contract fields provided
    latest_contract = vendor.contracts.order_by(Contract.id.desc()).first()
    if any(
        k in data
        for k in (
            "contract_status",
            "contract_start_date",
            "contract_end_date",
            "payment_terms",
            "contract_value",
        )
    ):
        if not latest_contract:
            latest_contract = Contract(vendor_id=vendor.id)
            db.session.add(latest_contract)
            db.session.flush()
            latest_contract.contract_code = f"CNT-{latest_contract.id:03d}"

        if "contract_status" in data and data["contract_status"] in CONTRACT_STATUSES:
            latest_contract.contract_status = data["contract_status"]
        if "contract_start_date" in data:
            latest_contract.start_date = (
                parse_date(data["contract_start_date"])
                if data["contract_start_date"]
                else None
            )
        if "contract_end_date" in data:
            latest_contract.end_date = (
                parse_date(data["contract_end_date"]) if data["contract_end_date"] else None
            )
        if (
            latest_contract.start_date
            and latest_contract.end_date
            and latest_contract.end_date < latest_contract.start_date
        ):
            raise ServiceError("Contract end date cannot be before start date.", 400)
        if "payment_terms" in data:
            latest_contract.payment_terms = (data["payment_terms"] or "").strip()
        if "contract_value" in data:
            latest_contract.contract_value = float(data["contract_value"] or 0)

    db.session.commit()
    return vendor


def approve_vendor(vendor_id: int, status: str) -> Vendor:
    if status not in ("Approved", "Rejected"):
        raise ServiceError("Status must be 'Approved' or 'Rejected'.", 400)
    vendor = get_vendor(vendor_id)
    vendor.approval_status = status
    if status == "Approved":
        latest_contract = vendor.contracts.order_by(Contract.id.desc()).first()
        if latest_contract and latest_contract.contract_status == "Draft":
            latest_contract.contract_status = "Active"
    db.session.commit()
    return vendor


def delete_vendor(vendor_id: int) -> None:
    vendor = get_vendor(vendor_id)
    db.session.delete(vendor)
    db.session.commit()


def assign_vendor_to_event(data: dict) -> VendorAssignment:
    try:
        vendor_id = int(data.get("vendor_id"))
        event_id = int(data.get("event_id"))
    except (TypeError, ValueError):
        raise ServiceError("Valid vendor_id and event_id are required.", 400)

    vendor = get_vendor(vendor_id)
    if vendor.approval_status == "Rejected":
        raise ServiceError("Cannot assign a rejected vendor to an event.", 400)

    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)
    if event.status == "Cancelled":
        raise ServiceError("Cannot assign vendors to a cancelled event.", 400)

    status = (data.get("assignment_status") or "Assigned").strip()
    if status not in ASSIGNMENT_STATUSES:
        raise ServiceError("Invalid assignment status.", 400)

    try:
        agreed_amount = float(data.get("agreed_amount") or 0)
    except (TypeError, ValueError):
        raise ServiceError("agreed_amount must be a number.", 400)

    assignment = VendorAssignment(
        vendor_id=vendor.id,
        event_id=event.id,
        service_description=(data.get("service_description") or "").strip(),
        assignment_status=status,
        agreed_amount=max(0.0, agreed_amount),
        communication_log=(data.get("communication_log") or "").strip(),
    )
    db.session.add(assignment)
    db.session.commit()

    # Milestone 3 hook: trigger notification if available
    try:
        from app.services.notification_service import notify_vendor_assignment

        notify_vendor_assignment(assignment)
    except Exception:
        pass

    return assignment


def list_vendor_assignments(
    event_id: Optional[int] = None,
    vendor_id: Optional[int] = None,
    status: str = "",
):
    query = VendorAssignment.query
    if event_id:
        query = query.filter(VendorAssignment.event_id == event_id)
    if vendor_id:
        query = query.filter(VendorAssignment.vendor_id == vendor_id)
    if status:
        query = query.filter(VendorAssignment.assignment_status == status)
    return [a.to_dict() for a in query.order_by(VendorAssignment.id.desc()).all()]


def update_vendor_assignment(assignment_id: int, data: dict) -> VendorAssignment:
    assignment = db.session.get(VendorAssignment, assignment_id)
    if not assignment:
        raise ServiceError("Vendor assignment not found.", 404)

    if "assignment_status" in data:
        st = (data["assignment_status"] or "").strip()
        if st not in ASSIGNMENT_STATUSES:
            raise ServiceError("Invalid assignment status.", 400)
        assignment.assignment_status = st
    if "service_description" in data:
        assignment.service_description = (data["service_description"] or "").strip()
    if "agreed_amount" in data:
        assignment.agreed_amount = max(0.0, float(data["agreed_amount"] or 0))
    if "communication_message" in data and data["communication_message"]:
        msg = data["communication_message"].strip()
        existing = assignment.communication_log or ""
        assignment.communication_log = f"{existing}\n{msg}".strip() if existing else msg
    elif "communication_log" in data:
        assignment.communication_log = (data["communication_log"] or "").strip()

    db.session.commit()
    return assignment

