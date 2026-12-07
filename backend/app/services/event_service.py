from datetime import date, datetime, timezone
from typing import List, Optional
from sqlalchemy import or_
from app.extensions import db
from app.models.event import EVENT_CATEGORIES, EVENT_STATUSES, Event
from app.models.resource import Resource, ResourceAllocation
from app.models.venue import Venue
from app.services.resource_service import (
    get_slot_available_quantity,
    recompute_resource_availability,
    release_event_resources,
)
from app.services.venue_service import check_venue_availability
from app.utils.errors import ServiceError
from app.utils.validators import parse_date, parse_time, times_overlap


def _validate_event_fields(data: dict, partial: bool = False):
    parsed = {}
    if not partial or "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            raise ServiceError("Event name is required.", 400)
        parsed["name"] = name

    if not partial or "category" in data:
        cat = (data.get("category") or "").strip()
        if cat not in EVENT_CATEGORIES:
            raise ServiceError(f"Invalid category. Allowed: {', '.join(EVENT_CATEGORIES)}", 400)
        parsed["category"] = cat

    if not partial or "event_date" in data:
        ev_date = parse_date(data.get("event_date"))
        if not ev_date:
            raise ServiceError("Valid event_date (YYYY-MM-DD) is required.", 400)
        parsed["event_date"] = ev_date

    if not partial or "start_time" in data:
        st = parse_time(data.get("start_time"))
        if not st:
            raise ServiceError("Valid start_time (HH:MM) is required.", 400)
        parsed["start_time"] = st

    if not partial or "end_time" in data:
        et = parse_time(data.get("end_time"))
        if not et:
            raise ServiceError("Valid end_time (HH:MM) is required.", 400)
        parsed["end_time"] = et

    if not partial or "venue_id" in data:
        try:
            vid = int(data.get("venue_id"))
        except (TypeError, ValueError):
            raise ServiceError("A valid venue_id is required.", 400)
        venue = db.session.get(Venue, vid)
        if not venue:
            raise ServiceError("Selected venue does not exist.", 404)
        parsed["venue_id"] = vid

    if not partial or "expected_attendees" in data:
        try:
            exp = int(data.get("expected_attendees", 0))
        except (TypeError, ValueError):
            raise ServiceError("expected_attendees must be an integer.", 400)
        if exp < 0:
            raise ServiceError("expected_attendees cannot be negative.", 400)
        parsed["expected_attendees"] = exp

    if not partial or "max_capacity" in data:
        raw_max = data.get("max_capacity")
        if raw_max is None or raw_max == "":
            parsed["max_capacity"] = parsed.get("expected_attendees", 0)
        else:
            try:
                mc = int(raw_max)
            except (TypeError, ValueError):
                raise ServiceError("max_capacity must be an integer.", 400)
            if mc < 0:
                raise ServiceError("max_capacity cannot be negative.", 400)
            parsed["max_capacity"] = mc

    if "budget" in data:
        try:
            b = float(data.get("budget") or 0)
        except (TypeError, ValueError):
            raise ServiceError("budget must be a valid number.", 400)
        if b < 0:
            raise ServiceError("budget cannot be negative.", 400)
        parsed["budget"] = b

    if "description" in data:
        parsed["description"] = (data.get("description") or "").strip()

    if "status" in data:
        st_val = (data.get("status") or "").strip()
        if st_val not in EVENT_STATUSES:
            raise ServiceError(f"Invalid status. Allowed: {', '.join(EVENT_STATUSES)}", 400)
        parsed["status"] = st_val

    return parsed


def _validate_schedule_and_capacity(
    venue_id: int,
    ev_date: date,
    start_time,
    end_time,
    expected_attendees: int,
    max_capacity: int,
    target_status: str,
    exclude_event_id: Optional[int] = None,
) -> None:
    if start_time >= end_time:
        raise ServiceError("Event end time must be strictly after start time.", 400)
    if max_capacity > 0 and expected_attendees > max_capacity:
        raise ServiceError(
            "Expected attendees cannot exceed event maximum capacity.", 400
        )

    venue = db.session.get(Venue, venue_id)
    if not venue:
        raise ServiceError("Selected venue not found.", 404)
    if expected_attendees > venue.capacity:
        raise ServiceError(
            f"Venue '{venue.name}' capacity ({venue.capacity}) cannot accommodate {expected_attendees} expected attendees.",
            409,
        )
    if max_capacity > venue.capacity:
        raise ServiceError(
            f"Event maximum capacity ({max_capacity}) exceeds venue '{venue.name}' capacity ({venue.capacity}).",
            409,
        )

    # For confirmed/active statuses, check venue availability and time-slot conflicts
    if target_status in ("Upcoming", "Ongoing"):
        availability = check_venue_availability(
            venue_id=venue_id,
            event_date_val=ev_date,
            start_time_val=start_time,
            end_time_val=end_time,
            expected_attendees=expected_attendees,
            exclude_event_id=exclude_event_id,
        )
        if not availability["is_available"]:
            raise ServiceError(
                " ".join(availability["issues"]),
                409,
                details={"conflicts": availability["conflicts"]},
            )


def list_events(
    search: str = "",
    category: str = "",
    status: str = "",
    venue_id: Optional[int] = None,
    date_from: str = "",
    date_to: str = "",
    page: int = 1,
    per_page: int = 20,
):
    query = Event.query
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Event.name.ilike(like),
                Event.description.ilike(like),
                Event.event_code.ilike(like),
            )
        )
    if category:
        query = query.filter(Event.category == category)
    if status:
        query = query.filter(Event.status == status)
    if venue_id:
        query = query.filter(Event.venue_id == venue_id)
    if date_from:
        df = parse_date(date_from)
        if df:
            query = query.filter(Event.event_date >= df)
    if date_to:
        dt = parse_date(date_to)
        if dt:
            query = query.filter(Event.event_date <= dt)

    pagination = query.order_by(Event.event_date.asc(), Event.start_time.asc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "events": [e.to_dict() for e in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def get_event(event_id: int) -> Event:
    event = db.session.get(Event, event_id)
    if not event:
        raise ServiceError("Event not found.", 404)
    return event


def create_event(data: dict, user_id: Optional[int] = None) -> Event:
    parsed = _validate_event_fields(data, partial=False)
    status = parsed.get("status", "Draft")
    max_capacity = parsed["max_capacity"] or parsed["expected_attendees"]

    _validate_schedule_and_capacity(
        venue_id=parsed["venue_id"],
        ev_date=parsed["event_date"],
        start_time=parsed["start_time"],
        end_time=parsed["end_time"],
        expected_attendees=parsed["expected_attendees"],
        max_capacity=max_capacity,
        target_status=status,
    )

    # Optional inline resource allocations during creation: [{"resource_id": 1, "quantity": 2}]
    requested_resources: List[dict] = data.get("resources") or []

    try:
        event = Event(
            name=parsed["name"],
            description=parsed.get("description", ""),
            category=parsed["category"],
            event_date=parsed["event_date"],
            start_time=parsed["start_time"],
            end_time=parsed["end_time"],
            venue_id=parsed["venue_id"],
            expected_attendees=parsed["expected_attendees"],
            max_capacity=max_capacity,
            status=status,
            budget=parsed.get("budget", 0.0),
            created_by=user_id,
        )
        db.session.add(event)
        db.session.flush()
        event.event_code = (data.get("event_code") or f"EVT-{event.id:03d}").strip()

        for item in requested_resources:
            rid = int(item.get("resource_id"))
            qty = int(item.get("quantity", 0))
            if qty <= 0:
                continue
            resource = db.session.get(Resource, rid)
            if not resource:
                raise ServiceError(f"Resource {rid} not found.", 404)
            avail = get_slot_available_quantity(resource, event)
            if qty > avail:
                raise ServiceError(
                    f"Insufficient '{resource.name}' availability. Requested {qty}, available {avail}.",
                    409,
                )
            alloc = ResourceAllocation(
                event_id=event.id,
                resource_id=resource.id,
                quantity_allocated=qty,
                status="Allocated",
            )
            db.session.add(alloc)
            db.session.flush()
            recompute_resource_availability(resource)

        db.session.commit()

        try:
            from app.services.finance_service import sync_event_budget
            from app.services.notification_service import notify_event_update

            sync_event_budget(event.id)
            notify_event_update(event, f"New event '{event.name}' created for {event.event_date.isoformat()}.")
        except Exception:
            pass

        return event
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to create event: {str(exc)}", 500)


def update_event(event_id: int, data: dict) -> Event:
    event = get_event(event_id)
    parsed = _validate_event_fields(data, partial=True)

    new_venue_id = parsed.get("venue_id", event.venue_id)
    new_date = parsed.get("event_date", event.event_date)
    new_start = parsed.get("start_time", event.start_time)
    new_end = parsed.get("end_time", event.end_time)
    new_expected = parsed.get("expected_attendees", event.expected_attendees)
    new_max_cap = parsed.get("max_capacity", event.max_capacity)
    new_status = parsed.get("status", event.status)

    _validate_schedule_and_capacity(
        venue_id=new_venue_id,
        ev_date=new_date,
        start_time=new_start,
        end_time=new_end,
        expected_attendees=new_expected,
        max_capacity=new_max_cap,
        target_status=new_status,
        exclude_event_id=event.id,
    )

    try:
        for field in (
            "name",
            "description",
            "category",
            "event_date",
            "start_time",
            "end_time",
            "venue_id",
            "expected_attendees",
            "max_capacity",
            "status",
            "budget",
        ):
            if field in parsed:
                setattr(event, field, parsed[field])

        db.session.flush()

        # Re-validate existing resource allocations if schedule changed and event is active
        if new_status in ("Upcoming", "Ongoing"):
            for alloc in event.resource_allocations.filter_by(status="Allocated").all():
                res = db.session.get(Resource, alloc.resource_id)
                avail = get_slot_available_quantity(
                    res, event, exclude_allocation_id=alloc.id
                )
                if alloc.quantity_allocated > avail:
                    raise ServiceError(
                        f"Rescheduling causes resource conflict for '{res.name}': needs {alloc.quantity_allocated}, only {avail} available.",
                        409,
                    )
                recompute_resource_availability(res)
        elif new_status in ("Completed", "Cancelled"):
            release_event_resources(event.id)

        db.session.commit()

        try:
            from app.services.finance_service import sync_event_budget
            from app.services.notification_service import notify_event_update

            sync_event_budget(event.id)
            notify_event_update(
                event,
                f"Event '{event.name}' updated (Status: {event.status}, Date: {event.event_date.isoformat()}).",
            )
        except Exception:
            pass

        return event
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to update event: {str(exc)}", 500)


def confirm_event(event_id: int) -> Event:
    """Confirm an event after full validation: details, venue availability, capacity, schedule, conflicts, resources."""
    event = get_event(event_id)
    if event.status == "Cancelled":
        raise ServiceError("Cancelled events cannot be confirmed.", 400)
    if event.status == "Completed":
        raise ServiceError("Completed events cannot be confirmed again.", 400)

    try:
        # 1-5: Validate details, venue availability, capacity, schedule, no venue conflicts
        _validate_schedule_and_capacity(
            venue_id=event.venue_id,
            ev_date=event.event_date,
            start_time=event.start_time,
            end_time=event.end_time,
            expected_attendees=event.expected_attendees,
            max_capacity=event.max_capacity or event.expected_attendees,
            target_status="Upcoming",
            exclude_event_id=event.id,
        )

        # 6: Validate all resource allocations
        allocations = event.resource_allocations.filter_by(status="Allocated").all()
        for alloc in allocations:
            resource = db.session.get(Resource, alloc.resource_id)
            if not resource or resource.status == "Maintenance":
                raise ServiceError(
                    f"Resource '{resource.name if resource else alloc.resource_id}' is unavailable.",
                    409,
                )
            avail = get_slot_available_quantity(
                resource, event, exclude_allocation_id=alloc.id
            )
            if alloc.quantity_allocated > avail:
                raise ServiceError(
                    f"Cannot confirm event: '{resource.name}' requires {alloc.quantity_allocated} units, but only {avail} are available.",
                    409,
                )

        event.status = "Upcoming"
        db.session.flush()
        for alloc in allocations:
            res = db.session.get(Resource, alloc.resource_id)
            if res:
                recompute_resource_availability(res)
        db.session.commit()

        try:
            from app.services.finance_service import sync_event_budget
            from app.services.notification_service import notify_event_update

            sync_event_budget(event.id)
            notify_event_update(
                event,
                f"Event '{event.name}' has been confirmed for {event.event_date.isoformat()}.",
            )
        except Exception:
            pass

        return event
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to confirm event: {str(exc)}", 500)


def delete_event(event_id: int) -> None:
    event = get_event(event_id)
    try:
        release_event_resources(event.id)
        db.session.delete(event)
        db.session.commit()
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to delete event: {str(exc)}", 500)


def get_milestone1_reports() -> dict:
    """Return Milestone 1 basic reports: all events, schedules, venue/resource availability, allocations, upcoming events."""
    today = date.today()
    all_events = Event.query.order_by(Event.event_date.asc(), Event.start_time.asc()).all()
    upcoming_events = (
        Event.query.filter(
            Event.status.in_(["Upcoming", "Ongoing"]),
            Event.event_date >= today,
        )
        .order_by(Event.event_date.asc(), Event.start_time.asc())
        .all()
    )
    venues = Venue.query.order_by(Venue.name.asc()).all()
    resources = Resource.query.order_by(Resource.name.asc()).all()
    allocations = ResourceAllocation.query.order_by(ResourceAllocation.id.desc()).all()

    return {
        "all_events": [e.to_dict() for e in all_events],
        "event_schedules": [
            {
                "event_id": e.id,
                "event_code": e.event_code or f"EVT-{e.id:03d}",
                "name": e.name,
                "event_date": e.event_date.isoformat(),
                "start_time": e.start_time.strftime("%H:%M"),
                "end_time": e.end_time.strftime("%H:%M"),
                "venue_name": e.venue.name if e.venue else None,
                "status": e.status,
            }
            for e in all_events
            if e.status != "Cancelled"
        ],
        "venue_availability": [v.to_dict() for v in venues],
        "resource_availability": [r.to_dict() for r in resources],
        "resource_allocations": [a.to_dict() for a in allocations],
        "upcoming_events": [e.to_dict() for e in upcoming_events],
    }
