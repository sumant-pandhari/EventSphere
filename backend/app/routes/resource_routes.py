from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.resource import RESOURCE_CATEGORIES, RESOURCE_STATUSES
from app.services.resource_service import (
    allocate_resource_to_event,
    create_resource,
    delete_resource,
    get_resource,
    list_allocations,
    list_resources,
    release_allocation,
    update_resource,
)
from app.utils.validators import get_pagination_params, success_response

resource_bp = Blueprint("resources", __name__, url_prefix="/api/resources")


@resource_bp.get("")
@jwt_required()
def get_resources():
    page, per_page = get_pagination_params(request.args)
    result = list_resources(
        search=request.args.get("search", ""),
        resource_type=request.args.get("resource_type", ""),
        status=request.args.get("status", ""),
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "resource_categories": RESOURCE_CATEGORIES,
        "resource_statuses": RESOURCE_STATUSES,
    }
    return success_response(result)


@resource_bp.post("")
@jwt_required()
def add_resource():
    data = request.get_json(silent=True) or {}
    resource = create_resource(data)
    return success_response(
        {"resource": resource.to_dict()},
        message="Resource added successfully.",
        status_code=201,
    )


@resource_bp.get("/<int:resource_id>")
@jwt_required()
def resource_detail(resource_id: int):
    resource = get_resource(resource_id)
    return success_response({"resource": resource.to_dict()})


@resource_bp.put("/<int:resource_id>")
@jwt_required()
def edit_resource(resource_id: int):
    data = request.get_json(silent=True) or {}
    resource = update_resource(resource_id, data)
    return success_response(
        {"resource": resource.to_dict()}, message="Resource updated successfully."
    )


@resource_bp.delete("/<int:resource_id>")
@jwt_required()
def remove_resource(resource_id: int):
    delete_resource(resource_id)
    return success_response(message="Resource deleted successfully.")


@resource_bp.get("/allocations")
@jwt_required()
def get_allocations():
    event_id = request.args.get("event_id", type=int)
    resource_id = request.args.get("resource_id", type=int)
    status = request.args.get("status", "")
    allocations = list_allocations(event_id=event_id, resource_id=resource_id, status=status)
    return success_response({"allocations": allocations})


@resource_bp.post("/allocate")
@jwt_required()
def allocate():
    data = request.get_json(silent=True) or {}
    try:
        event_id = int(data.get("event_id"))
        resource_id = int(data.get("resource_id"))
        quantity = int(data.get("quantity", 0))
    except (TypeError, ValueError):
        return success_response({"error": "Invalid event_id, resource_id, or quantity."}, status_code=400)
    allocation = allocate_resource_to_event(
        event_id=event_id,
        resource_id=resource_id,
        quantity=quantity,
        notes=data.get("notes", ""),
    )
    return success_response(
        {"allocation": allocation.to_dict()},
        message="Resource allocated successfully.",
        status_code=201,
    )


@resource_bp.post("/allocations/<int:allocation_id>/release")
@jwt_required()
def release(allocation_id: int):
    allocation = release_allocation(allocation_id)
    return success_response(
        {"allocation": allocation.to_dict()}, message="Resource released successfully."
    )

