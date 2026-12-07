from flask_jwt_extended import create_access_token
from app.extensions import db
from app.models.user import User
from app.utils.errors import ServiceError
from app.utils.validators import validate_email


def register_user(data: dict) -> dict:
    full_name = (data.get("full_name") or data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "organizer").strip().lower()
    organization = (data.get("organization") or "").strip() or None
    phone = (data.get("phone") or "").strip() or None

    if not full_name or len(full_name) < 2:
        raise ServiceError("Full name is required (at least 2 characters).", 400)
    if not validate_email(email):
        raise ServiceError("A valid email address is required.", 400)
    if len(password) < 6:
        raise ServiceError("Password must be at least 6 characters long.", 400)
    if role not in ("organizer", "admin", "staff", "coordinator"):
        raise ServiceError("Invalid user role.", 400)

    if User.query.filter_by(email=email).first():
        raise ServiceError("An account with this email already exists.", 409)

    user = User(
        full_name=full_name,
        email=email,
        role=role,
        organization=organization,
        phone=phone,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email, "name": user.full_name},
    )
    return {"user": user.to_dict(), "access_token": token}


def login_user(data: dict) -> dict:
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        raise ServiceError("Email and password are required.", 400)

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        raise ServiceError("Invalid email or password.", 401)
    if not user.is_active:
        raise ServiceError("Your account has been deactivated. Contact an administrator.", 403)

    token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role, "email": user.email, "name": user.full_name},
    )
    return {"user": user.to_dict(), "access_token": token}


def get_user_by_id(user_id: int) -> User:
    user = db.session.get(User, user_id)
    if not user:
        raise ServiceError("User not found.", 404)
    return user


def update_user_profile(user_id: int, data: dict) -> User:
    user = get_user_by_id(user_id)
    if "full_name" in data and data["full_name"]:
        user.full_name = data["full_name"].strip()
    if "organization" in data:
        user.organization = (data["organization"] or "").strip() or None
    if "phone" in data:
        user.phone = (data["phone"] or "").strip() or None
    if "new_password" in data and data["new_password"]:
        current = data.get("current_password") or ""
        if not user.check_password(current):
            raise ServiceError("Current password is incorrect.", 400)
        if len(data["new_password"]) < 6:
            raise ServiceError("New password must be at least 6 characters.", 400)
        user.set_password(data["new_password"])
    db.session.commit()
    return user

