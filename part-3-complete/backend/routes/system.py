"""
/api/system/* routes: health, status, and settings.
"""

from flask import Blueprint
from flask_jwt_extended import jwt_required

from backend.auth.decorators import role_required
from backend.services.dataset_service import DatasetService
from backend.services.email_service import EmailService
from backend.services.model_info_service import ModelInfoService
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


@system_bp.get("/model")
@jwt_required()
def model_info():
    return success_response(data=ModelInfoService.get())


@system_bp.get("/dataset")
@jwt_required()
def dataset_status():
    import backend.services.prediction_service as prediction_service_module

    svc = prediction_service_module.default_prediction_service
    features = svc.metadata()["feature_columns"] if svc.is_available() else None
    return success_response(data=DatasetService.validate(model_features=features))


@system_bp.get("/email")
@role_required("admin")
def email_status():
    return success_response(data=EmailService.status())


@system_bp.post("/email/test")
@role_required("admin")
def email_test():
    result = EmailService.send_test()
    return success_response(data=result, message="Test email sent.")


@system_bp.post("/email/digest")
@role_required("admin")
def email_digest():
    result = EmailService.send_digest()
    return success_response(data=result, message="Digest email sent.")
