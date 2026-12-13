from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from backend.services.analytics_service import AnalyticsService
from backend.utils.responses import success_response

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/attacks")
@jwt_required()
def attacks():
    return success_response(data=AnalyticsService.attack_stats())


@analytics_bp.get("/traffic")
@jwt_required()
def traffic():
    return success_response(data=AnalyticsService.traffic_over_time())


@analytics_bp.get("/model-performance")
@jwt_required()
def model_performance():
    # success_response() omits the "data" key entirely when data is None
    # (its normal behavior for message-only responses), but here a `null`
    # is meaningful - it tells the frontend explicitly "no model trained
    # yet", not just "no message" - so this endpoint builds the envelope
    # directly instead of using the shared helper.
    result = AnalyticsService.model_performance()
    body = {"success": True, "data": result}
    if result is None:
        body["message"] = "No model has been trained yet."
    return jsonify(body), 200
