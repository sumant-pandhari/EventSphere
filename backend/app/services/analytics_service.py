from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import func
from app.extensions import db
from app.models.attendee import Attendance, Registration
from app.models.event import Event
from app.models.finance import Budget, Expense, Sponsor
from app.models.resource import Resource, ResourceAllocation, ResourceUtilization
from app.models.venue import Venue
from app.services.resource_service import _compute_peak_allocated
from app.utils.validators import times_overlap


def get_advanced_analytics() -> dict:
    events = Event.query.order_by(Event.event_date.asc()).all()
    total_events = len(events)
    completed_events = sum(1 for e in events if e.status == "Completed")
    upcoming_events = sum(1 for e in events if e.status in ("Upcoming", "Ongoing"))

    total_registered_attendees = Registration.query.filter_by(status="Confirmed").count()

    total_budget = sum(float(e.budget or 0.0) for e in events)
    total_expenses = float(
        db.session.query(func.coalesce(func.sum(Expense.amount), 0.0))
        .filter(Expense.status == "Approved")
        .scalar()
        or 0.0
    )
    total_sponsorship = float(
        db.session.query(func.coalesce(func.sum(Sponsor.sponsorship_amount), 0.0))
        .filter(Sponsor.payment_status == "Confirmed")
        .scalar()
        or 0.0
    )

    # Event statistics by status
    status_map = defaultdict(int)
    category_map = defaultdict(int)
    for e in events:
        status_map[e.status] += 1
        category_map[e.category] += 1

    event_statistics = [{"status": k, "count": v} for k, v in status_map.items()]
    category_distribution = [{"category": k, "count": v} for k, v in category_map.items()]

    # Attendee registration trends (by event date)
    reg_counts = dict(
        db.session.query(Registration.event_id, func.count(Registration.id))
        .filter(Registration.status == "Confirmed")
        .group_by(Registration.event_id)
        .all()
    )
    att_counts = dict(
        db.session.query(Attendance.event_id, func.count(Attendance.id))
        .group_by(Attendance.event_id)
        .all()
    )

    registration_trends = []
    for e in events:
        reg_c = reg_counts.get(e.id, 0)
        att_c = att_counts.get(e.id, 0)
        registration_trends.append(
            {
                "event_id": e.id,
                "event_name": e.name[:20],
                "event_date": e.event_date.isoformat(),
                "expected": e.expected_attendees,
                "registered": reg_c,
                "attended": att_c,
            }
        )

    # Budget utilization
    approved_by_event = dict(
        db.session.query(Expense.event_id, func.coalesce(func.sum(Expense.amount), 0.0))
        .filter(Expense.status == "Approved")
        .group_by(Expense.event_id)
        .all()
    )
    budget_utilization = []
    for e in events:
        alloc_b = float(e.budget or 0.0)
        spent = float(approved_by_event.get(e.id, 0.0))
        util = round((spent / alloc_b) * 100, 2) if alloc_b > 0 else 0.0
        budget_utilization.append(
            {
                "event_name": e.name[:20],
                "budget": round(alloc_b, 2),
                "expenses": round(spent, 2),
                "remaining": round(alloc_b - spent, 2),
                "utilization_pct": util,
            }
        )

    return {
        "summary": {
            "total_events": total_events,
            "total_registered_attendees": total_registered_attendees,
            "completed_events": completed_events,
            "upcoming_events": upcoming_events,
            "total_budget": round(total_budget, 2),
            "total_expenses": round(total_expenses, 2),
            "remaining_budget": round(total_budget - total_expenses, 2),
            "sponsorship_revenue": round(total_sponsorship, 2),
        },
        "charts": {
            "event_statistics": event_statistics,
            "category_distribution": category_distribution,
            "registration_trends": registration_trends,
            "budget_utilization": budget_utilization,
        },
    }


def get_resource_optimization_analysis() -> dict:
    """Analyze venue availability, resource utilization %, unused/overbooked resources, and rule-based recommendations."""
    resources = Resource.query.order_by(Resource.id.asc()).all()
    venues = Venue.query.order_by(Venue.id.asc()).all()
    active_events = Event.query.filter(Event.status.notin_(["Cancelled"])).all()

    # Clear previous snapshot and record fresh analysis
    ResourceUtilization.query.delete()

    resource_analysis = []
    unused_resources = []
    overbooked_resources = []
    recommendations = []

    for r in resources:
        total_alloc_events = (
            ResourceAllocation.query.filter_by(resource_id=r.id)
            .filter(ResourceAllocation.status.in_(["Allocated", "Released"]))
            .count()
        )
        active_allocs = (
            ResourceAllocation.query.join(Event, ResourceAllocation.event_id == Event.id)
            .filter(
                ResourceAllocation.resource_id == r.id,
                ResourceAllocation.status == "Allocated",
                Event.status.notin_(["Cancelled", "Completed"]),
            )
            .all()
        )

        peak = _compute_peak_allocated(r.id)
        util_pct = round((peak / r.total_quantity) * 100.0, 2) if r.total_quantity > 0 else 0.0
        is_unused = total_alloc_events == 0
        is_overbooked = False

        # Detect any overlapping slot exceeding total_quantity or >= 85% saturation
        by_date = defaultdict(list)
        for alloc in active_allocs:
            by_date[alloc.event.event_date].append(alloc)

        for ev_date, slot_allocs in by_date.items():
            for a1 in slot_allocs:
                overlap_sum = sum(
                    a2.quantity_allocated
                    for a2 in slot_allocs
                    if times_overlap(
                        a1.event.start_time,
                        a1.event.end_time,
                        a2.event.start_time,
                        a2.event.end_time,
                    )
                )
                if overlap_sum > r.total_quantity:
                    is_overbooked = True

        if util_pct >= 85.0 or is_overbooked:
            overbooked_resources.append(
                {
                    "resource_id": r.id,
                    "resource_code": r.resource_code,
                    "name": r.name,
                    "utilization_percentage": util_pct,
                    "peak_allocated": peak,
                    "total_quantity": r.total_quantity,
                    "status": "Overbooked" if is_overbooked else "High Demand",
                }
            )
            rec_text = f"High load ({util_pct}%): Consider procuring additional {r.name} units or staggering overlapping event times."
        elif is_unused:
            unused_resources.append(
                {
                    "resource_id": r.id,
                    "resource_code": r.resource_code,
                    "name": r.name,
                    "resource_type": r.resource_type,
                    "total_quantity": r.total_quantity,
                }
            )
            rec_text = f"Unused inventory: {r.name} ({r.total_quantity} units) has 0 historical/active allocations; promote for upcoming workshops or expos."
        else:
            rec_text = f"Healthy utilization ({util_pct}%): {r.available_quantity} unit(s) available for upcoming bookings."

        snap = ResourceUtilization(
            resource_id=r.id,
            utilization_percentage=util_pct,
            peak_allocated=peak,
            total_quantity=r.total_quantity,
            is_overbooked=is_overbooked,
            is_unused=is_unused,
            recommendation=rec_text,
        )
        db.session.add(snap)

        resource_analysis.append(
            {
                "id": r.id,
                "resource_code": r.resource_code,
                "name": r.name,
                "resource_type": r.resource_type,
                "total_quantity": r.total_quantity,
                "available_quantity": r.available_quantity,
                "peak_allocated": peak,
                "utilization_percentage": util_pct,
                "is_unused": is_unused,
                "is_overbooked": is_overbooked,
                "recommendation": rec_text,
            }
        )

    # Rule-based Event-specific Allocation Recommendations
    upcoming = [e for e in active_events if e.status in ("Draft", "Upcoming", "Ongoing")]
    for ev in upcoming:
        ev_allocs = {
            a.resource.resource_type: a.quantity_allocated
            for a in ev.resource_allocations.filter_by(status="Allocated").all()
            if a.resource
        }
        ev_all_names = {
            a.resource.name.lower(): a.quantity_allocated
            for a in ev.resource_allocations.filter_by(status="Allocated").all()
            if a.resource
        }
        venue_cap = ev.venue.capacity if ev.venue else ev.max_capacity
        # Rule 1: Security staff >= 1 per 60 expected attendees for events >= 120 attendees
        if ev.expected_attendees >= 120:
            recommended_sec = max(2, (ev.expected_attendees + 59) // 60)
            current_sec = ev_allocs.get("Staff", 0) + ev_allocs.get("Security", 0)
            if current_sec < recommended_sec:
                recommendations.append(
                    {
                        "event_id": ev.id,
                        "event_name": ev.name,
                        "event_date": ev.event_date.isoformat(),
                        "priority": "High",
                        "rule": "Crowd Safety Ratio",
                        "recommendation": f"Allocate at least {recommended_sec} Security/Staff personnel for {ev.expected_attendees} attendees (currently {current_sec} assigned).",
                    }
                )
        # Rule 2: Conference/Seminar/Workshop requires Projector & Microphone
        if ev.category in ("Conference", "Seminar", "Workshop", "Corporate Event"):
            if not any("projector" in k for k in ev_all_names):
                recommendations.append(
                    {
                        "event_id": ev.id,
                        "event_name": ev.name,
                        "event_date": ev.event_date.isoformat(),
                        "priority": "Medium",
                        "rule": "AV Readiness",
                        "recommendation": f"'{ev.category}' event has no Projector allocated yet. Recommend reserving 1-2 Projectors.",
                    }
                )
            if not any("mic" in k for k in ev_all_names):
                recommendations.append(
                    {
                        "event_id": ev.id,
                        "event_name": ev.name,
                        "event_date": ev.event_date.isoformat(),
                        "priority": "Medium",
                        "rule": "Audio Coverage",
                        "recommendation": f"Recommend allocating {max(2, ev.expected_attendees // 100)} Microphones based on {ev.expected_attendees} attendees.",
                    }
                )
        # Rule 3: Venue capacity headroom check
        if venue_cap > 0 and (ev.expected_attendees / venue_cap) > 0.9:
            recommendations.append(
                {
                    "event_id": ev.id,
                    "event_name": ev.name,
                    "event_date": ev.event_date.isoformat(),
                    "priority": "High",
                    "rule": "Venue Headroom",
                    "recommendation": f"Venue '{ev.venue.name if ev.venue else ''}' is at {round((ev.expected_attendees / venue_cap) * 100)}% capacity. Consider overflow seating or larger venue.",
                }
            )

    # Venue availability & utilization summary
    venue_analysis = []
    for v in venues:
        v_events = [e for e in active_events if e.venue_id == v.id]
        avg_fill = (
            round(
                sum((e.expected_attendees / v.capacity) * 100 for e in v_events) / len(v_events),
                2,
            )
            if v_events and v.capacity > 0
            else 0.0
        )
        venue_analysis.append(
            {
                "id": v.id,
                "venue_code": v.venue_code,
                "name": v.name,
                "venue_type": v.venue_type,
                "capacity": v.capacity,
                "availability_status": v.availability_status,
                "booked_events_count": len(v_events),
                "average_capacity_utilization": avg_fill,
            }
        )

    db.session.commit()

    return {
        "resource_analysis": resource_analysis,
        "unused_resources": unused_resources,
        "overbooked_resources": overbooked_resources,
        "recommendations": recommendations,
        "venue_analysis": venue_analysis,
    }


def get_operational_forecasting(category: Optional[str] = None) -> dict:
    """Forecast expected registrations, venue capacity, and equipment demand from historical data.
    Never fabricates predictions when historical records are insufficient (< 2 events)."""
    query = Event.query.filter(Event.status.in_(["Completed", "Upcoming", "Ongoing"]))
    if category:
        cat_events = query.filter(Event.category == category).order_by(Event.event_date.asc()).all()
        if len(cat_events) >= 2:
            historical_events = cat_events
            scope = f"Category: {category}"
        else:
            historical_events = query.order_by(Event.event_date.asc()).all()
            scope = "All Historical Events (insufficient category-specific history)"
    else:
        historical_events = query.order_by(Event.event_date.asc()).all()
        scope = "All Historical Events"

    # Count events that actually have registration or attendance/expected history
    completed_or_active = [e for e in historical_events if e.status != "Cancelled"]
    if len(completed_or_active) < 2:
        return {
            "sufficient_history": False,
            "scope": scope,
            "historical_count": len(completed_or_active),
            "minimum_required": 2,
            "message": "Insufficient historical event data to generate reliable statistical forecasts. At least 2 non-cancelled events are required.",
            "actual_series": [],
            "forecast": None,
        }

    reg_counts = dict(
        db.session.query(Registration.event_id, func.count(Registration.id))
        .filter(Registration.status == "Confirmed")
        .group_by(Registration.event_id)
        .all()
    )

    actual_series = []
    demand_values = []
    for ev in completed_or_active:
        actual_reg = reg_counts.get(ev.id, 0)
        # Use actual registrations if recorded, otherwise expected attendees clearly tagged
        effective_attendance = actual_reg if actual_reg > 0 else ev.expected_attendees
        demand_values.append(effective_attendance)
        actual_series.append(
            {
                "event_id": ev.id,
                "event_name": ev.name[:22],
                "event_date": ev.event_date.isoformat(),
                "category": ev.category,
                "actual_registrations": actual_reg,
                "expected_attendees": ev.expected_attendees,
                "effective_demand": effective_attendance,
                "is_predicted": False,
            }
        )

    # Moving average (window = last 3 events) and historical mean
    window = demand_values[-3:] if len(demand_values) >= 3 else demand_values
    moving_avg_attendees = round(sum(window) / len(window), 1)
    historical_avg_attendees = round(sum(demand_values) / len(demand_values), 1)
    recommended_venue_capacity = int(round(moving_avg_attendees * 1.15))

    # Resource demand ratios from historical allocations
    resource_totals = defaultdict(int)
    total_hist_attendees_for_res = 0
    for ev in completed_or_active:
        allocs = ev.resource_allocations.all()
        if allocs:
            eff = reg_counts.get(ev.id, 0) or ev.expected_attendees or 100
            total_hist_attendees_for_res += eff
            for a in allocs:
                if a.resource:
                    resource_totals[a.resource.name] += a.quantity_allocated

    equipment_forecast = []
    if total_hist_attendees_for_res > 0:
        for res_name, total_qty in resource_totals.items():
            per_100 = total_qty / (total_hist_attendees_for_res / 100.0)
            est_units = max(1, round((moving_avg_attendees / 100.0) * per_100))
            equipment_forecast.append(
                {
                    "resource_name": res_name,
                    "historical_total_used": total_qty,
                    "estimated_units_needed": est_units,
                }
            )

    return {
        "sufficient_history": True,
        "scope": scope,
        "methodology": "Simple Moving Average (last 3 events) & Historical Average",
        "historical_count": len(completed_or_active),
        "actual_series": actual_series,
        "forecast": {
            "predicted_attendees_moving_avg": moving_avg_attendees,
            "historical_average_attendees": historical_avg_attendees,
            "recommended_venue_capacity": recommended_venue_capacity,
            "equipment_requirements": equipment_forecast,
            "is_predicted": True,
        },
    }

