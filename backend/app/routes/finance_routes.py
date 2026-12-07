from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.models.finance import EXPENSE_CATEGORIES, EXPENSE_STATUSES
from app.services.finance_service import (
    create_expense,
    create_sponsor,
    delete_expense,
    delete_sponsor,
    get_organizer_dashboard_stats,
    list_approval_data,
    list_budgets,
    list_expenses,
    list_sponsors,
    process_expense_decision,
    update_event_budget,
    update_expense,
    update_sponsor,
)
from app.utils.validators import get_pagination_params, success_response

finance_bp = Blueprint("finance", __name__, url_prefix="/api")


@finance_bp.get("/dashboard/organizer")
@jwt_required()
def organizer_dashboard():
    return success_response(get_organizer_dashboard_stats())


@finance_bp.get("/budgets")
@jwt_required()
def get_budgets():
    return success_response(list_budgets())


@finance_bp.put("/budgets/<int:event_id>")
@jwt_required()
def edit_budget(event_id: int):
    data = request.get_json(silent=True) or {}
    try:
        total_budget = float(data.get("total_allocated_budget", data.get("budget", 0)))
    except (TypeError, ValueError):
        return success_response({"error": "Invalid budget value."}, status_code=400)
    budget = update_event_budget(
        event_id=event_id,
        total_budget=total_budget,
        notes=data.get("notes", ""),
    )
    return success_response({"budget": budget.to_dict()}, message="Budget updated.")


@finance_bp.get("/expenses")
@jwt_required()
def get_expenses():
    page, per_page = get_pagination_params(request.args)
    event_id = request.args.get("event_id", type=int)
    result = list_expenses(
        event_id=event_id,
        category=request.args.get("category", ""),
        status=request.args.get("status", ""),
        page=page,
        per_page=per_page,
    )
    result["meta"] = {
        "categories": EXPENSE_CATEGORIES,
        "statuses": EXPENSE_STATUSES,
    }
    return success_response(result)


@finance_bp.post("/expenses")
@jwt_required()
def add_expense():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    expense = create_expense(data, user_id=user_id)
    return success_response(
        {"expense": expense.to_dict()},
        message="Expense recorded and submitted for approval.",
        status_code=201,
    )


@finance_bp.put("/expenses/<int:expense_id>")
@jwt_required()
def edit_expense(expense_id: int):
    data = request.get_json(silent=True) or {}
    expense = update_expense(expense_id, data)
    return success_response({"expense": expense.to_dict()}, message="Expense updated.")


@finance_bp.delete("/expenses/<int:expense_id>")
@jwt_required()
def remove_expense(expense_id: int):
    delete_expense(expense_id)
    return success_response(message="Expense deleted.")


@finance_bp.get("/approvals")
@jwt_required()
def approvals():
    return success_response(list_approval_data())


@finance_bp.post("/expenses/<int:expense_id>/approve")
@jwt_required()
def approve_expense_route(expense_id: int):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    expense = process_expense_decision(
        expense_id=expense_id,
        decision="Approved",
        user_id=user_id,
        comments=data.get("comments", ""),
    )
    return success_response({"expense": expense.to_dict()}, message="Expense approved.")


@finance_bp.post("/expenses/<int:expense_id>/reject")
@jwt_required()
def reject_expense_route(expense_id: int):
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    expense = process_expense_decision(
        expense_id=expense_id,
        decision="Rejected",
        user_id=user_id,
        comments=data.get("comments", ""),
    )
    return success_response({"expense": expense.to_dict()}, message="Expense rejected.")


@finance_bp.get("/sponsors")
@jwt_required()
def get_sponsors():
    event_id = request.args.get("event_id", type=int)
    payment_status = request.args.get("payment_status", "")
    return success_response(list_sponsors(event_id=event_id, payment_status=payment_status))


@finance_bp.post("/sponsors")
@jwt_required()
def add_sponsor():
    data = request.get_json(silent=True) or {}
    sponsor = create_sponsor(data)
    return success_response(
        {"sponsor": sponsor.to_dict()},
        message="Sponsor registered successfully.",
        status_code=201,
    )


@finance_bp.put("/sponsors/<int:sponsor_id>")
@jwt_required()
def edit_sponsor(sponsor_id: int):
    data = request.get_json(silent=True) or {}
    sponsor = update_sponsor(sponsor_id, data)
    return success_response({"sponsor": sponsor.to_dict()}, message="Sponsor updated.")


@finance_bp.delete("/sponsors/<int:sponsor_id>")
@jwt_required()
def remove_sponsor(sponsor_id: int):
    delete_sponsor(sponsor_id)
    return success_response(message="Sponsor deleted.")

