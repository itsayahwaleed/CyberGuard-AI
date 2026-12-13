"""
/api/users/* routes - admin-only user management (section 21).
"""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity

from backend.auth.decorators import role_required
from backend.services.activity_log_service import ActivityLogService
from backend.services.user_service import UserService
from backend.utils.responses import success_response
from backend.utils.serializers import serialize_user
from backend.utils.validation import get_json_payload, require_fields, validate_types

users_bp = Blueprint("users", __name__)


@users_bp.post("")
@role_required("admin")
def create_user():
    data = get_json_payload()
    require_fields(data, ["name", "email", "password", "role"])
    validate_types(data, {"name": str, "email": str, "password": str, "role": str})

    user = UserService.create_user(
        name=data["name"], email=data["email"], password=data["password"], role=data["role"]
    )

    ActivityLogService.log(
        action="user_created",
        user_id=int(get_jwt_identity()),
        description=f"Created user {user.email} with role {user.role}.",
        ip_address=request.remote_addr,
    )

    return success_response(data=serialize_user(user), message="User created.", status_code=201)


@users_bp.get("")
@role_required("admin")
def list_users():
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)

    result = UserService.list_users(page=page, per_page=per_page)
    result["items"] = [serialize_user(u) for u in result["items"]]
    return success_response(data=result)


@users_bp.patch("/<int:user_id>")
@role_required("admin")
def update_user(user_id):
    data = get_json_payload()
    validate_types(data, {"name": str, "role": str})

    user = UserService.update_user(user_id, name=data.get("name"), role=data.get("role"))

    ActivityLogService.log(
        action="user_updated",
        user_id=int(get_jwt_identity()),
        description=f"Updated user #{user_id} (name/role).",
        ip_address=request.remote_addr,
    )

    return success_response(data=serialize_user(user), message="User updated.")


@users_bp.patch("/<int:user_id>/disable")
@role_required("admin")
def disable_user(user_id):
    user = UserService.set_active(user_id, is_active=False)

    ActivityLogService.log(
        action="user_disabled",
        user_id=int(get_jwt_identity()),
        description=f"Disabled user #{user_id}.",
        ip_address=request.remote_addr,
    )

    return success_response(data=serialize_user(user), message="User disabled.")


@users_bp.patch("/<int:user_id>/enable")
@role_required("admin")
def enable_user(user_id):
    user = UserService.set_active(user_id, is_active=True)

    ActivityLogService.log(
        action="user_enabled",
        user_id=int(get_jwt_identity()),
        description=f"Enabled user #{user_id}.",
        ip_address=request.remote_addr,
    )

    return success_response(data=serialize_user(user), message="User enabled.")
