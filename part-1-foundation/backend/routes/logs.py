"""
/api/logs/activity - lists activity_logs with pagination/filters (section 22).
Passwords are never written to activity_logs in the first place (see
AuthService/UserService), so there is nothing to redact here.
"""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from backend.services.activity_log_service import ActivityLogService
from backend.utils.responses import success_response
from backend.utils.serializers import serialize_activity_log

logs_bp = Blueprint("logs", __name__)


@logs_bp.get("/activity")
@jwt_required()
def list_activity_logs():
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)
    user_id = request.args.get("user_id", type=int)
    action = request.args.get("action")

    result = ActivityLogService.list_logs(page=page, per_page=per_page, user_id=user_id, action=action)
    result["items"] = [serialize_activity_log(log) for log in result["items"]]
    return success_response(data=result)
