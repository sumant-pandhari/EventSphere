from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.venue import VENUE_AVAILABILITY_STATUSES, VENUE_TYPES
from app.services.venue_service import (
    check_venue_availability,
    create_venue,
    delete_venue,
    get_venue,
    list_venues,
    update_venue,
)
from app.utils.validators import get_pagination_params, success_response

venue_bp = Blueprint("venues", __name__, url_prefix="/api/venues")


@venue_bp.get("")
@jwt_required()
def get_venues():
    page, per_page = get_pagination_params(request.args)
    min_cap = request.args.get("min_capacity", type=int)
    result = list_venues(
        search=request.args.get("search", ""),
        venue_type=request.args.get("venue_type", ""),
        availability_status=request.args.get("availability_status", ""),
        min_capacity=min_cap,
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "venue_types": VENUE_TYPES,
        "availability_statuses": VENUE_AVAILABILITY_STATUSES,
    }
    return success_response(result)


@venue_bp.post("")
@jwt_required()
def add_venue():
    data = request.get_json(silent=True) or {}
    venue = create_venue(data)
    return success_response(
        {"venue": venue.to_dict()}, message="Venue created successfully.", status_code=201
    )


@venue_bp.get("/<int:venue_id>")
@jwt_required()
def venue_detail(venue_id: int):
    venue = get_venue(venue_id)
    return success_response({"venue": venue.to_dict()})


@venue_bp.put("/<int:venue_id>")
@jwt_required()
def edit_venue(venue_id: int):
    data = request.get_json(silent=True) or {}
    venue = update_venue(venue_id, data)
    return success_response({"venue": venue.to_dict()}, message="Venue updated successfully.")


@venue_bp.delete("/<int:venue_id>")
@jwt_required()
def remove_venue(venue_id: int):
    delete_venue(venue_id)
    return success_response(message="Venue deleted successfully.")


@venue_bp.post("/<int:venue_id>/check-availability")
@jwt_required()
def venue_availability_check(venue_id: int):
    data = request.get_json(silent=True) or {}
    result = check_venue_availability(
        venue_id=venue_id,
        event_date_val=data.get("event_date"),
        start_time_val=data.get("start_time"),
        end_time_val=data.get("end_time"),
        expected_attendees=data.get("expected_attendees"),
        exclude_event_id=data.get("exclude_event_id"),
    )
    return success_response(result)

