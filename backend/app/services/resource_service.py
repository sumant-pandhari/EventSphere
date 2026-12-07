from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import or_
from app.extensions import db
from app.models.event import Event
from app.models.resource import (
    RESOURCE_CATEGORIES,
    RESOURCE_STATUSES,
    Resource,
    ResourceAllocation,
)
from app.utils.errors import ServiceError
from app.utils.validators import times_overlap


def _compute_peak_allocated(resource_id: int) -> int:
    """Calculate the maximum concurrent allocated quantity across active events."""
    allocations = (
        ResourceAllocation.query.join(Event, ResourceAllocation.event_id == Event.id)
        .filter(
            ResourceAllocation.resource_id == resource_id,
            ResourceAllocation.status == "Allocated",
            Event.status.notin_(["Cancelled", "Completed"]),
        )
        .all()
    )
    if not allocations:
        return 0

    # Sweep-line per date to find peak concurrent quantity
    by_date = {}
    for alloc in allocations:
        ev = alloc.event
        by_date.setdefault(ev.event_date, []).append((ev.start_time, ev.end_time, alloc.quantity_allocated))

    peak = 0
    for slots in by_date.values():
        points = []
        for s, e, qty in slots:
            points.append((s, 1, qty))
            points.append((e, 0, -qty))  # end (0) processed before start (1) at same timestamp
        points.sort(key=lambda x: (x[0], x[1]))
        current = 0
        for _, _, delta in points:
            current += delta
            if current > peak:
                peak = current
    return peak


def recompute_resource_availability(resource: Resource) -> None:
    peak = _compute_peak_allocated(resource.id)
    resource.available_quantity = max(0, resource.total_quantity - peak)
    resource.sync_status()


def get_slot_available_quantity(
    resource: Resource,
    event: Event,
    exclude_allocation_id: Optional[int] = None,
) -> int:
    """Return available quantity of `resource` during `event`'s date/time window."""
    if resource.status == "Maintenance":
        return 0

    allocs = (
        ResourceAllocation.query.join(Event, ResourceAllocation.event_id == Event.id)
        .filter(
            ResourceAllocation.resource_id == resource.id,
            ResourceAllocation.status == "Allocated",
            Event.event_date == event.event_date,
            Event.status.notin_(["Cancelled", "Completed"]),
        )
        .all()
    )

    overlapping_qty = 0
    for alloc in allocs:
        if exclude_allocation_id and alloc.id == exclude_allocation_id:
            continue
        if alloc.event_id == event.id:
            continue
        if times_overlap(
            event.start_time, event.end_time, alloc.event.start_time, alloc.event.end_time
        ):
            overlapping_qty += alloc.quantity_allocated

    return max(0, resource.total_quantity - overlapping_qty)


def list_resources(
    search: str = "",
    resource_type: str = "",
    status: str = "",
    page: int = 1,
    per_page: int = 20,
):
    query = Resource.query
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Resource.name.ilike(like),
                Resource.resource_code.ilike(like),
                Resource.description.ilike(like),
            )
        )
    if resource_type:
        query = query.filter(Resource.resource_type == resource_type)
    if status:
        query = query.filter(Resource.status == status)

    pagination = query.order_by(Resource.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return {
        "resources": [r.to_dict() for r in pagination.items],
        "total": pagination.total,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "pages": pagination.pages,
    }


def get_resource(resource_id: int) -> Resource:
    resource = db.session.get(Resource, resource_id)
    if not resource:
        raise ServiceError("Resource not found.", 404)
    return resource


def create_resource(data: dict) -> Resource:
    name = (data.get("name") or "").strip()
    resource_type = (data.get("resource_type") or "").strip()
    description = (data.get("description") or "").strip()
    status = (data.get("status") or "Available").strip()

    try:
        total_quantity = int(data.get("total_quantity", 0))
    except (TypeError, ValueError):
        raise ServiceError("Total quantity must be a valid integer.", 400)

    available_raw = data.get("available_quantity", total_quantity)
    try:
        available_quantity = int(available_raw)
    except (TypeError, ValueError):
        raise ServiceError("Available quantity must be a valid integer.", 400)

    if not name:
        raise ServiceError("Resource name is required.", 400)
    if resource_type not in RESOURCE_CATEGORIES:
        raise ServiceError(
            f"Invalid resource type. Allowed: {', '.join(RESOURCE_CATEGORIES)}", 400
        )
    if total_quantity < 0:
        raise ServiceError("Total quantity cannot be negative.", 400)
    if available_quantity < 0 or available_quantity > total_quantity:
        raise ServiceError(
            "Available quantity must be between 0 and total quantity.", 400
        )
    if status not in RESOURCE_STATUSES:
        raise ServiceError(f"Invalid resource status. Allowed: {', '.join(RESOURCE_STATUSES)}", 400)

    resource = Resource(
        name=name,
        resource_type=resource_type,
        total_quantity=total_quantity,
        available_quantity=available_quantity,
        status=status,
        description=description,
    )
    if status != "Maintenance":
        resource.sync_status()
    db.session.add(resource)
    db.session.flush()
    if not resource.resource_code:
        resource.resource_code = (data.get("resource_code") or f"R{resource.id:03d}").strip()
    db.session.commit()
    return resource


def update_resource(resource_id: int, data: dict) -> Resource:
    resource = get_resource(resource_id)
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            raise ServiceError("Resource name cannot be empty.", 400)
        resource.name = name
    if "resource_type" in data:
        rtype = (data["resource_type"] or "").strip()
        if rtype not in RESOURCE_CATEGORIES:
            raise ServiceError("Invalid resource category.", 400)
        resource.resource_type = rtype
    if "total_quantity" in data:
        try:
            new_total = int(data["total_quantity"])
        except (TypeError, ValueError):
            raise ServiceError("Total quantity must be an integer.", 400)
        if new_total < 0:
            raise ServiceError("Total quantity cannot be negative.", 400)
        peak = _compute_peak_allocated(resource.id)
        if new_total < peak:
            raise ServiceError(
                f"Cannot reduce total quantity below peak allocated quantity ({peak}).",
                409,
            )
        resource.total_quantity = new_total
    if "status" in data:
        status = (data["status"] or "").strip()
        if status not in RESOURCE_STATUSES:
            raise ServiceError("Invalid resource status.", 400)
        resource.status = status
    if "description" in data:
        resource.description = (data["description"] or "").strip()

    recompute_resource_availability(resource)
    db.session.commit()
    return resource


def delete_resource(resource_id: int) -> None:
    resource = get_resource(resource_id)
    active_allocs = ResourceAllocation.query.filter_by(
        resource_id=resource.id, status="Allocated"
    ).count()
    if active_allocs > 0:
        raise ServiceError(
            "Cannot delete resource while it has active allocations. Release allocations first.",
            409,
        )
    db.session.delete(resource)
    db.session.commit()


def allocate_resource_to_event(event_id: int, resource_id: int, quantity: int, notes: str = "") -> ResourceAllocation:
    """Allocate a resource quantity to an event inside an atomic DB transaction."""
    if quantity <= 0:
        raise ServiceError("Allocation quantity must be greater than zero.", 400)

    try:
        event = db.session.get(Event, event_id)
        if not event:
            raise ServiceError("Event not found.", 404)
        if event.status in ("Cancelled", "Completed"):
            raise ServiceError(
                f"Cannot allocate resources to a '{event.status}' event.", 400
            )

        resource = db.session.get(Resource, resource_id)
        if not resource:
            raise ServiceError("Resource not found.", 404)
        if resource.status == "Maintenance":
            raise ServiceError(
                f"Resource '{resource.name}' is currently under Maintenance.", 409
            )

        existing = ResourceAllocation.query.filter_by(
            event_id=event.id, resource_id=resource.id, status="Allocated"
        ).first()

        available_for_slot = get_slot_available_quantity(
            resource, event, exclude_allocation_id=existing.id if existing else None
        )
        if quantity > available_for_slot:
            raise ServiceError(
                f"Insufficient '{resource.name}' availability for this time slot. Requested {quantity}, only {available_for_slot} available.",
                409,
            )

        if existing:
            existing.quantity_allocated = quantity
            if notes:
                existing.notes = notes.strip()
            allocation = existing
        else:
            allocation = ResourceAllocation(
                event_id=event.id,
                resource_id=resource.id,
                quantity_allocated=quantity,
                status="Allocated",
                notes=notes.strip() if notes else None,
            )
            db.session.add(allocation)

        db.session.flush()
        recompute_resource_availability(resource)
        db.session.commit()
        return allocation
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to allocate resource: {str(exc)}", 500)


def release_allocation(allocation_id: int) -> ResourceAllocation:
    try:
        allocation = db.session.get(ResourceAllocation, allocation_id)
        if not allocation:
            raise ServiceError("Resource allocation not found.", 404)
        if allocation.status == "Released":
            return allocation

        allocation.status = "Released"
        allocation.released_at = datetime.now(timezone.utc)
        db.session.flush()

        resource = db.session.get(Resource, allocation.resource_id)
        if resource:
            recompute_resource_availability(resource)

        db.session.commit()
        return allocation
    except ServiceError:
        db.session.rollback()
        raise
    except Exception as exc:
        db.session.rollback()
        raise ServiceError(f"Failed to release allocation: {str(exc)}", 500)


def release_event_resources(event_id: int) -> int:
    """Release all allocated resources for an event (used on completion/cancellation)."""
    allocations = ResourceAllocation.query.filter_by(
        event_id=event_id, status="Allocated"
    ).all()
    count = 0
    touched_resources = set()
    now = datetime.now(timezone.utc)
    for alloc in allocations:
        alloc.status = "Released"
        alloc.released_at = now
        touched_resources.add(alloc.resource_id)
        count += 1
    db.session.flush()
    for rid in touched_resources:
        res = db.session.get(Resource, rid)
        if res:
            recompute_resource_availability(res)
    return count


def list_allocations(event_id: Optional[int] = None, resource_id: Optional[int] = None, status: str = ""):
    query = ResourceAllocation.query
    if event_id:
        query = query.filter(ResourceAllocation.event_id == event_id)
    if resource_id:
        query = query.filter(ResourceAllocation.resource_id == resource_id)
    if status:
        query = query.filter(ResourceAllocation.status == status)
    return [a.to_dict() for a in query.order_by(ResourceAllocation.id.desc()).all()]

