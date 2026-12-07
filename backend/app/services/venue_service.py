from datetime import date, time
from typing import Optional
from sqlalchemy import or_
from app.extensions import db
from app.models.event import Event
from app.models.venue import Venue, VENUE_AVAILABILITY_STATUSES, VENUE_TYPES
from app.utils.errors import ServiceError
from app.utils.validators import parse_date, parse_time, times_overlap


def list_venues(
    search: str = "",
    venue_type: str = "",
    availability_status: str = "",
    min_capacity: Optional[int] = None,
    page: int = 1,
    per_page: int = 20,
):
    query = Venue.query
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Venue.name.ilike(like),
                Venue.address.ilike(like),
                Venue.venue_code.ilike(like),
                Venue.facilities.ilike(like),
            )
        )
    if venue_type:
        query = query.filter(Venue.venue_type == venue_type)
    if availability_status:
        query = query.filter(Venue.availability_status == availability_status)
    if min_capacity is not None and min_capacity > 0:
        query = query.filter(Venue.capacity >= min_capacity)

    pagination = query.order_by(Venue.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "venues": [v.to_dict() for v in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def get_venue(venue_id: int) -> Venue:
    venue = db.session.get(Venue, venue_id)
    if not venue:
        raise ServiceError("Venue not found.", 404)
    return venue


def create_venue(data: dict) -> Venue:
    name = (data.get("name") or "").strip()
    venue_type = (data.get("venue_type") or "").strip()
    address = (data.get("address") or "").strip()
    description = (data.get("description") or "").strip()
    availability_status = (data.get("availability_status") or "Available").strip()
    facilities = data.get("facilities")
    if isinstance(facilities, list):
        facilities_str = ", ".join(str(f).strip() for f in facilities if str(f).strip())
    else:
        facilities_str = (facilities or "").strip()

    try:
        capacity = int(data.get("capacity", 0))
    except (TypeError, ValueError):
        raise ServiceError("Capacity must be a valid integer.", 400)

    if not name:
        raise ServiceError("Venue name is required.", 400)
    if venue_type not in VENUE_TYPES:
        raise ServiceError(f"Invalid venue type. Allowed: {', '.join(VENUE_TYPES)}", 400)
    if not address:
        raise ServiceError("Venue address/location is required.", 400)
    if capacity <= 0:
        raise ServiceError("Venue capacity must be greater than zero.", 400)
    if availability_status not in VENUE_AVAILABILITY_STATUSES:
        raise ServiceError(
            f"Invalid availability status. Allowed: {', '.join(VENUE_AVAILABILITY_STATUSES)}",
            400,
        )

    venue = Venue(
        name=name,
        venue_type=venue_type,
        address=address,
        capacity=capacity,
        description=description,
        availability_status=availability_status,
        facilities=facilities_str,
    )
    db.session.add(venue)
    db.session.flush()
    if not venue.venue_code:
        venue.venue_code = (data.get("venue_code") or f"V{venue.id:03d}").strip()
    db.session.commit()
    return venue


def update_venue(venue_id: int, data: dict) -> Venue:
    venue = get_venue(venue_id)
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            raise ServiceError("Venue name cannot be empty.", 400)
        venue.name = name
    if "venue_type" in data:
        vtype = (data["venue_type"] or "").strip()
        if vtype not in VENUE_TYPES:
            raise ServiceError(f"Invalid venue type. Allowed: {', '.join(VENUE_TYPES)}", 400)
        venue.venue_type = vtype
    if "address" in data:
        address = (data["address"] or "").strip()
        if not address:
            raise ServiceError("Address cannot be empty.", 400)
        venue.address = address
    if "capacity" in data:
        try:
            cap = int(data["capacity"])
        except (TypeError, ValueError):
            raise ServiceError("Capacity must be a valid integer.", 400)
        if cap <= 0:
            raise ServiceError("Capacity must be greater than zero.", 400)
        # Ensure active upcoming/ongoing events at this venue do not exceed new capacity
        oversized = Event.query.filter(
            Event.venue_id == venue.id,
            Event.status.in_(["Upcoming", "Ongoing"]),
            Event.expected_attendees > cap,
        ).first()
        if oversized:
            raise ServiceError(
                f"Cannot reduce capacity below {oversized.expected_attendees} due to active event '{oversized.name}'.",
                409,
            )
        venue.capacity = cap
    if "description" in data:
        venue.description = (data["description"] or "").strip()
    if "availability_status" in data:
        status = (data["availability_status"] or "").strip()
        if status not in VENUE_AVAILABILITY_STATUSES:
            raise ServiceError("Invalid availability status.", 400)
        venue.availability_status = status
    if "facilities" in data:
        facilities = data["facilities"]
        if isinstance(facilities, list):
            venue.facilities = ", ".join(str(f).strip() for f in facilities if str(f).strip())
        else:
            venue.facilities = (facilities or "").strip()

    db.session.commit()
    return venue


def delete_venue(venue_id: int) -> None:
    venue = get_venue(venue_id)
    linked_events = Event.query.filter(
        Event.venue_id == venue.id,
        Event.status.notin_(["Cancelled"]),
    ).count()
    if linked_events > 0:
        raise ServiceError(
            "Cannot delete venue because it is associated with existing events. Cancel or reassign those events first.",
            409,
        )
    db.session.delete(venue)
    db.session.commit()


def check_venue_availability(
    venue_id: int,
    event_date_val,
    start_time_val,
    end_time_val,
    expected_attendees: Optional[int] = None,
    exclude_event_id: Optional[int] = None,
) -> dict:
    venue = get_venue(venue_id)
    parsed_date = parse_date(event_date_val) if not isinstance(event_date_val, date) else event_date_val
    parsed_start = parse_time(start_time_val) if not isinstance(start_time_val, time) else start_time_val
    parsed_end = parse_time(end_time_val) if not isinstance(end_time_val, time) else end_time_val

    if not parsed_date:
        raise ServiceError("Invalid event date.", 400)
    if not parsed_start or not parsed_end or parsed_start >= parsed_end:
        raise ServiceError("Invalid start/end time. End time must be after start time.", 400)

    issues = []
    if venue.availability_status != "Available":
        issues.append(f"Venue is currently marked as '{venue.availability_status}'.")
    if expected_attendees is not None and expected_attendees > venue.capacity:
        issues.append(
            f"Expected attendees ({expected_attendees}) exceed venue capacity ({venue.capacity})."
        )

    query = Event.query.filter(
        Event.venue_id == venue.id,
        Event.event_date == parsed_date,
        Event.status.in_(["Upcoming", "Ongoing"]),
    )
    if exclude_event_id:
        query = query.filter(Event.id != exclude_event_id)

    conflicts = []
    for existing in query.all():
        if times_overlap(parsed_start, parsed_end, existing.start_time, existing.end_time):
            conflicts.append(
                {
                    "event_id": existing.id,
                    "event_code": existing.event_code or f"EVT-{existing.id:03d}",
                    "name": existing.name,
                    "start_time": existing.start_time.strftime("%H:%M"),
                    "end_time": existing.end_time.strftime("%H:%M"),
                    "status": existing.status,
                }
            )

    if conflicts:
        issues.append(
            f"Venue has {len(conflicts)} conflicting booking(s) during this time slot."
        )

    return {
        "venue_id": venue.id,
        "venue_name": venue.name,
        "capacity": venue.capacity,
        "availability_status": venue.availability_status,
        "is_available": len(issues) == 0,
        "conflicts": conflicts,
        "issues": issues,
    }

