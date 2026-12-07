from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.attendee import ATTENDEE_CATEGORIES, REGISTRATION_STATUSES
from app.services.attendee_service import (
    cancel_registration,
    get_registration,
    list_registrations,
    register_attendee,
    update_registration,
)
from app.utils.validators import get_pagination_params, success_response

attendee_bp = Blueprint("attendees", __name__, url_prefix="/api/attendees")


@attendee_bp.get("")
@jwt_required()
def get_attendees():
    page, per_page = get_pagination_params(request.args)
    event_id = request.args.get("event_id", type=int)
    result = list_registrations(
        search=request.args.get("search", ""),
        event_id=event_id,
        category=request.args.get("category", ""),
        status=request.args.get("status", ""),
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "categories": ATTENDEE_CATEGORIES,
        "statuses": REGISTRATION_STATUSES,
    }
    return success_response(result)


@attendee_bp.post("")
@jwt_required()
def create_registration():
    data = request.get_json(silent=True) or {}
    result = register_attendee(data)
    return success_response(
        result,
        message="Attendee registered and digital ticket generated.",
        status_code=201,
    )


@attendee_bp.get("/<int:registration_id>")
@jwt_required()
def registration_detail(registration_id: int):
    reg = get_registration(registration_id)
    return success_response({"registration": reg.to_dict()})


@attendee_bp.put("/<int:registration_id>")
@jwt_required()
def edit_registration(registration_id: int):
    data = request.get_json(silent=True) or {}
    reg = update_registration(registration_id, data)
    return success_response(
        {"registration": reg.to_dict()}, message="Attendee details updated."
    )


@attendee_bp.delete("/<int:registration_id>")
@attendee_bp.post("/<int:registration_id>/cancel")
@jwt_required()
def cancel_reg(registration_id: int):
    reg = cancel_registration(registration_id)
    return success_response(
        {"registration": reg.to_dict()}, message="Registration cancelled successfully."
    )

