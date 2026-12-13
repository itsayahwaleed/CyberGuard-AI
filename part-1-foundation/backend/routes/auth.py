"""
/api/auth/* routes.

Thin route handlers: parse/validate input, call AuthService, return the
unified response envelope (PHASE 3 convention).
"""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity

from backend.services.auth_service import AuthService
from backend.utils.responses import success_response
from backend.utils.serializers import serialize_user
from backend.utils.validation import get_json_payload, require_fields

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
def login():
    data = get_json_payload()
    require_fields(data, ["email", "password"])

    user, token = AuthService.authenticate(
        data["email"], data["password"], ip_address=request.remote_addr
    )

    return success_response(
        data={"access_token": token, "user": serialize_user(user)},
        message="Login successful.",
    )


@auth_bp.post("/logout")
@jwt_required()
def logout():
    AuthService.logout(get_jwt(), get_jwt_identity(), ip_address=request.remote_addr)
    return success_response(message="Logout successful.")


@auth_bp.get("/me")
@jwt_required()
def me():
    user = AuthService.get_current_user(get_jwt_identity())
    return success_response(data=serialize_user(user))
