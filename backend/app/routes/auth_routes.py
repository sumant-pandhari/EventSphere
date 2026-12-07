from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.services.auth_service import (
    get_user_by_id,
    login_user,
    register_user,
    update_user_profile,
)
from app.utils.validators import success_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    result = register_user(data)
    return success_response(result, message="Registration successful.", status_code=201)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    result = login_user(data)
    return success_response(result, message="Login successful.")


@auth_bp.post("/logout")
@jwt_required()
def logout():
    return success_response(message="Logged out successfully.")


@auth_bp.get("/me")
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    user = get_user_by_id(user_id)
    return success_response({"user": user.to_dict()})


@auth_bp.put("/me")
@jwt_required()
def update_me():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    user = update_user_profile(user_id, data)
    return success_response({"user": user.to_dict()}, message="Profile updated.")

