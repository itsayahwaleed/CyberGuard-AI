"""
/api/detection/* routes.

POST /predict     - run the trained model on a feature vector, store a
                     real Detection (+ Alert if ATTACK).
GET  ""            - list detections (paginated, optional ?prediction= filter).
GET  "/<id>"        - a single detection with its alert (if any).
"""

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from backend.services.detection_service import DetectionService
from backend.utils.responses import success_response
from backend.utils.validation import (
    get_json_payload,
    require_fields,
    validate_network_fields,
    validate_types,
)

detection_bp = Blueprint("detection", __name__)


@detection_bp.post("/predict")
@jwt_required()
def predict():
    data = get_json_payload()
    require_fields(data, ["features"])
    validate_types(
        data,
        {
            "features": dict,
            "source_ip": str,
            "destination_ip": str,
            "protocol": str,
            "source_port": int,
            "destination_port": int,
        },
    )
    validate_network_fields(data)

    result = DetectionService.predict_and_record(
        features=data["features"],
        source_ip=data.get("source_ip"),
        destination_ip=data.get("destination_ip"),
        source_port=data.get("source_port"),
        destination_port=data.get("destination_port"),
        protocol=data.get("protocol"),
        user_id=int(get_jwt_identity()),
        ip_address=request.remote_addr,
    )
    return success_response(data=result, message="Prediction complete.", status_code=201)


@detection_bp.get("/examples")
@jwt_required()
def list_examples():
    """Real CIC-IDS2017 flows (inputs + true dataset label only, no predictions)."""
    return success_response(data=DetectionService.load_examples())


@detection_bp.get("")
@jwt_required()
def list_detections():
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)
    prediction = request.args.get("prediction")

    result = DetectionService.list_detections(page=page, per_page=per_page, prediction=prediction)
    return success_response(data=result)


@detection_bp.get("/<int:detection_id>")
@jwt_required()
def get_detection(detection_id):
    result = DetectionService.get_detection(detection_id)
    return success_response(data=result)
