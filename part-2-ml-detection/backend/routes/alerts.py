"""
/api/alerts/* routes - list, view, and manage the alert lifecycle
(new -> acknowledged -> investigating -> resolved), section 17.
"""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.services.alert_service import AlertService
from backend.utils.responses import success_response
from backend.utils.validation import get_json_payload, require_fields

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.get("")
@jwt_required()
def list_alerts():
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)
    severity = request.args.get("severity")
    status = request.args.get("status")
    attack_type = request.args.get("attack_type")

    result = AlertService.list_alerts(
        page=page, per_page=per_page, severity=severity, status=status, attack_type=attack_type
    )
    return success_response(data=result)


@alerts_bp.get("/<int:alert_id>")
@jwt_required()
def get_alert(alert_id):
    return success_response(data=AlertService.get_alert(alert_id))


@alerts_bp.patch("/<int:alert_id>/read")
@jwt_required()
def mark_alert_read(alert_id):
    """Legacy endpoint, kept for backward compatibility - equivalent to /acknowledge."""
    identity = get_jwt_identity()
    result = AlertService.mark_as_read(alert_id, user_id=int(identity), ip_address=request.remote_addr)
    return success_response(data=result, message="Alert marked as read.")


@alerts_bp.patch("/<int:alert_id>/acknowledge")
@jwt_required()
def acknowledge_alert(alert_id):
    identity = get_jwt_identity()
    result = AlertService.update_status(
        alert_id, "acknowledged", user_id=int(identity), ip_address=request.remote_addr
    )
    return success_response(data=result, message="Alert acknowledged.")


@alerts_bp.patch("/<int:alert_id>/investigate")
@jwt_required()
def investigate_alert(alert_id):
    identity = get_jwt_identity()
    result = AlertService.update_status(
        alert_id, "investigating", user_id=int(identity), ip_address=request.remote_addr
    )
    return success_response(data=result, message="Alert marked as under investigation.")


@alerts_bp.patch("/<int:alert_id>/resolve")
@jwt_required()
def resolve_alert(alert_id):
    identity = get_jwt_identity()
    result = AlertService.update_status(
        alert_id, "resolved", user_id=int(identity), ip_address=request.remote_addr
    )
    return success_response(data=result, message="Alert resolved.")


@alerts_bp.patch("/<int:alert_id>/status")
@jwt_required()
def set_alert_status(alert_id):
    """Generic status endpoint: {"status": "new"|"acknowledged"|"investigating"|"resolved"}."""
    data = get_json_payload()
    require_fields(data, ["status"])
    identity = get_jwt_identity()
    result = AlertService.update_status(
        alert_id, data["status"], user_id=int(identity), ip_address=request.remote_addr
    )
    return success_response(data=result, message="Alert status updated.")
