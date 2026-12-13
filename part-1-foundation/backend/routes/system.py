"""
/api/system/* routes: health, status, and settings.
"""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from backend.auth.decorators import role_required
from backend.services.system_service import SystemService
from backend.services.system_setting_service import SystemSettingService
from backend.utils.responses import success_response
from backend.utils.validation import get_json_payload

system_bp = Blueprint("system", __name__)


@system_bp.get("/health")
def health_check():
    return success_response(data=SystemService.health())


@system_bp.get("/status")
def system_status():
    return success_response(data=SystemService.status())


@system_bp.get("/settings")
@jwt_required()
def get_settings():
    return success_response(data=SystemSettingService.get_all())


@system_bp.patch("/settings")
@role_required("admin")
def update_settings():
    data = get_json_payload()
    return success_response(data=SystemSettingService.update(data), message="Settings updated.")
