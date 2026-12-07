from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.services.analytics_service import (
    get_advanced_analytics,
    get_operational_forecasting,
    get_resource_optimization_analysis,
)
from app.utils.validators import success_response

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/overview")
@jwt_required()
def analytics_overview():
    return success_response(get_advanced_analytics())


@analytics_bp.get("/resource-optimization")
@jwt_required()
def resource_optimization():
    return success_response(get_resource_optimization_analysis())


@analytics_bp.get("/forecasting")
@jwt_required()
def forecasting():
    category = request.args.get("category", "").strip() or None
    return success_response(get_operational_forecasting(category=category))

