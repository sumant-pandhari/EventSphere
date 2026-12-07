from flask import Blueprint, Response, request
from flask_jwt_extended import jwt_required
from app.services.event_service import get_milestone1_reports
from app.services.report_service import (
    build_report_data,
    export_report_csv,
    export_report_pdf,
)
from app.utils.validators import success_response

report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@report_bp.get("/foundation")
@jwt_required()
def foundation_reports():
    data = get_milestone1_reports()
    return success_response(data)


@report_bp.get("/performance")
@jwt_required()
def performance_reports():
    report_type = request.args.get("report_type", "attendees")
    event_id = request.args.get("event_id", type=int)
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    data = build_report_data(
        report_type=report_type,
        event_id=event_id,
        date_from=date_from,
        date_to=date_to,
    )
    return success_response(data)


@report_bp.get("/export")
@jwt_required()
def export_report():
    report_type = request.args.get("report_type", "attendees")
    fmt = request.args.get("format", "csv").lower()
    event_id = request.args.get("event_id", type=int)
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    if fmt == "pdf":
        pdf_bytes = export_report_pdf(
            report_type=report_type,
            event_id=event_id,
            date_from=date_from,
            date_to=date_to,
        )
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="eventsphere_{report_type}_report.pdf"'
            },
        )

    csv_bytes = export_report_csv(
        report_type=report_type,
        event_id=event_id,
        date_from=date_from,
        date_to=date_to,
    )
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="eventsphere_{report_type}_report.csv"'
        },
    )
