from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.vendor import (
    ASSIGNMENT_STATUSES,
    CONTRACT_STATUSES,
    VENDOR_APPROVAL_STATUSES,
    VENDOR_CATEGORIES,
)
from app.services.vendor_service import (
    approve_vendor,
    assign_vendor_to_event,
    create_vendor,
    delete_vendor,
    get_vendor,
    list_vendor_assignments,
    list_vendors,
    update_vendor,
    update_vendor_assignment,
)
from app.utils.validators import get_pagination_params, success_response

vendor_bp = Blueprint("vendors", __name__, url_prefix="/api/vendors")


@vendor_bp.get("")
@jwt_required()
def get_vendors():
    page, per_page = get_pagination_params(request.args)
    result = list_vendors(
        search=request.args.get("search", ""),
        service_category=request.args.get("service_category", ""),
        approval_status=request.args.get("approval_status", ""),
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "service_categories": VENDOR_CATEGORIES,
        "approval_statuses": VENDOR_APPROVAL_STATUSES,
        "contract_statuses": CONTRACT_STATUSES,
        "assignment_statuses": ASSIGNMENT_STATUSES,
    }
    return success_response(result)


@vendor_bp.post("")
@jwt_required()
def add_vendor():
    data = request.get_json(silent=True) or {}
    vendor = create_vendor(data)
    return success_response(
        {"vendor": vendor.to_dict()},
        message="Vendor onboarded successfully.",
        status_code=201,
    )


@vendor_bp.get("/<int:vendor_id>")
@jwt_required()
def vendor_detail(vendor_id: int):
    vendor = get_vendor(vendor_id)
    contracts = [c.to_dict() for c in vendor.contracts.all()]
    assignments = [a.to_dict() for a in vendor.assignments.all()]
    return success_response(
        {"vendor": vendor.to_dict(), "contracts": contracts, "assignments": assignments}
    )


@vendor_bp.put("/<int:vendor_id>")
@jwt_required()
def edit_vendor(vendor_id: int):
    data = request.get_json(silent=True) or {}
    vendor = update_vendor(vendor_id, data)
    return success_response({"vendor": vendor.to_dict()}, message="Vendor updated.")


@vendor_bp.post("/<int:vendor_id>/approve")
@jwt_required()
def approve_vendor_route(vendor_id: int):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "Approved")
    vendor = approve_vendor(vendor_id, status)
    return success_response(
        {"vendor": vendor.to_dict()}, message=f"Vendor {status.lower()}."
    )


@vendor_bp.delete("/<int:vendor_id>")
@jwt_required()
def remove_vendor(vendor_id: int):
    delete_vendor(vendor_id)
    return success_response(message="Vendor removed.")


@vendor_bp.get("/assignments")
@jwt_required()
def get_assignments():
    event_id = request.args.get("event_id", type=int)
    vendor_id = request.args.get("vendor_id", type=int)
    status = request.args.get("status", "")
    assignments = list_vendor_assignments(
        event_id=event_id, vendor_id=vendor_id, status=status
    )
    return success_response({"assignments": assignments})


@vendor_bp.post("/assignments")
@jwt_required()
def create_assignment():
    data = request.get_json(silent=True) or {}
    assignment = assign_vendor_to_event(data)
    return success_response(
        {"assignment": assignment.to_dict()},
        message="Vendor assigned to event.",
        status_code=201,
    )


@vendor_bp.put("/assignments/<int:assignment_id>")
@jwt_required()
def edit_assignment(assignment_id: int):
    data = request.get_json(silent=True) or {}
    assignment = update_vendor_assignment(assignment_id, data)
    return success_response(
        {"assignment": assignment.to_dict()},
        message="Vendor assignment updated.",
    )

