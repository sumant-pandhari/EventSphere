from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.models.event import EVENT_CATEGORIES, EVENT_STATUSES
from app.services.event_service import (
    confirm_event,
    create_event,
    delete_event,
    get_event,
    list_events,
    update_event,
)
from app.utils.validators import get_pagination_params, success_response

event_bp = Blueprint("events", __name__, url_prefix="/api/events")


@event_bp.get("")
@jwt_required()
def get_events():
    page, per_page = get_pagination_params(request.args)
    venue_id = request.args.get("venue_id", type=int)
    result = list_events(
        search=request.args.get("search", ""),
        category=request.args.get("category", ""),
        status=request.args.get("status", ""),
        venue_id=venue_id,
        date_from=request.args.get("date_from", ""),
        date_to=request.args.get("date_to", ""),
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "categories": EVENT_CATEGORIES,
        "statuses": EVENT_STATUSES,
    }
    return success_response(result)


@event_bp.post("")
@jwt_required()
def add_event():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    event = create_event(data, user_id=user_id)
    return success_response(
        {"event": event.to_dict(include_details=True)},
        message="Event created successfully.",
        status_code=201,
    )


@event_bp.get("/<int:event_id>")
@jwt_required()
def event_detail(event_id: int):
    event = get_event(event_id)
    return success_response({"event": event.to_dict(include_details=True)})


@event_bp.put("/<int:event_id>")
@jwt_required()
def edit_event(event_id: int):
    data = request.get_json(silent=True) or {}
    event = update_event(event_id, data)
    return success_response(
        {"event": event.to_dict(include_details=True)},
        message="Event updated successfully.",
    )


@event_bp.post("/<int:event_id>/confirm")
@jwt_required()
def confirm(event_id: int):
    event = confirm_event(event_id)
    return success_response(
        {"event": event.to_dict(include_details=True)},
        message="Event confirmed successfully.",
    )


@event_bp.delete("/<int:event_id>")
@jwt_required()
def remove_event(event_id: int):
    delete_event(event_id)
    return success_response(message="Event deleted successfully.")

