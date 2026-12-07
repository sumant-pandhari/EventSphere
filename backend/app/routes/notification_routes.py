from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.services.notification_service import (
    list_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    run_scheduled_event_reminders,
)
from app.utils.validators import success_response

notification_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notification_bp.get("")
@jwt_required()
def get_notifications():
    unread_only = request.args.get("unread_only", "false").lower() == "true"
    limit = request.args.get("limit", 50, type=int)
    return success_response(list_notifications(unread_only=unread_only, limit=limit))


@notification_bp.post("/<int:notification_id>/read")
@jwt_required()
def read_one(notification_id: int):
    notif = mark_notification_read(notification_id)
    return success_response({"notification": notif.to_dict()})


@notification_bp.post("/read-all")
@jwt_required()
def read_all():
    count = mark_all_notifications_read()
    return success_response({"marked_count": count}, message="All notifications marked read.")


@notification_bp.post("/run-reminders")
@jwt_required()
def trigger_reminders():
    data = request.get_json(silent=True) or {}
    days_ahead = int(data.get("days_ahead", 7))
    created = run_scheduled_event_reminders(days_ahead=days_ahead)
    return success_response(
        {"reminders_created": created},
        message=f"Generated {created} upcoming event reminder(s).",
    )

