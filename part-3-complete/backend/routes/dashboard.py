from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from backend.services.dashboard_service import DashboardService
from backend.utils.responses import success_response

dashboard_bp = Blueprint("dashboard", __name__)


def _range_args():
    return request.args.get("range"), request.args.get("from"), request.args.get("to")


@dashboard_bp.get("/summary")
@jwt_required()
def summary():
    return success_response(data=DashboardService.summary(*_range_args()))


@dashboard_bp.get("/charts")
@jwt_required()
def charts():
    return success_response(data=DashboardService.charts(*_range_args()))
