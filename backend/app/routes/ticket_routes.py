from flask import Blueprint, Response, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.services.attendee_service import (
    check_in_attendee,
    generate_qr_png_bytes,
    get_attendance_summary,
    get_ticket_by_code,
    verify_ticket,
)
from app.utils.validators import success_response

ticket_bp = Blueprint("tickets", __name__, url_prefix="/api")


@ticket_bp.get("/tickets/<string:ticket_code>")
@jwt_required()
def ticket_detail(ticket_code: str):
    ticket = get_ticket_by_code(ticket_code, include_qr=True)
    return success_response({"ticket": ticket})


@ticket_bp.get("/tickets/<string:ticket_code>/qr")
def ticket_qr_image(ticket_code: str):
    ticket = get_ticket_by_code(ticket_code, include_qr=False)
    png_bytes = generate_qr_png_bytes(ticket["qr_payload"])
    return Response(
        png_bytes,
        mimetype="image/png",
        headers={
            "Content-Disposition": f'inline; filename="{ticket["ticket_code"]}.png"'
        },
    )


@ticket_bp.post("/tickets/verify")
def verify_ticket_route():
    data = request.get_json(silent=True) or {}
    ticket_input = data.get("ticket_code") or data.get("qr_payload") or ""
    result = verify_ticket(ticket_input)
    status_code = 200 if result.get("valid") else 400
    return success_response(result, status_code=status_code)


@ticket_bp.post("/attendance/check-in")
@jwt_required()
def check_in():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    ticket_input = data.get("ticket_code") or data.get("qr_payload") or ""
    method = (data.get("verification_method") or "QR Scan").strip()
    result = check_in_attendee(ticket_input, user_id=user_id, verification_method=method)
    return success_response(result, message="Attendee checked in successfully.")


@ticket_bp.get("/attendance/summary")
@jwt_required()
def attendance_summary():
    event_id = request.args.get("event_id", type=int)
    result = get_attendance_summary(event_id=event_id)
    return success_response(result)

