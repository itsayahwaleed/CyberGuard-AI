"""
Detection service.

The real workflow (section 35/46 of the spec):
    features -> PredictionService.predict() -> Detection row
             -> (if ATTACK) severity + Alert row
             -> ActivityLog entries
             -> unified API response

Never creates a Detection/Alert without an actual prediction result -
no fabricated detections.
"""

import json
import os

from flask import current_app

from backend.models import Detection
import backend.services.prediction_service as prediction_service_module
from backend.services.activity_log_service import ActivityLogService
from backend.services.email_service import EmailService
from backend.services.system_setting_service import SystemSettingService
from backend.services.alert_service import build_alert_title_and_description, determine_severity
from backend.utils.db_helpers import session_scope
from backend.utils.exceptions import NotFoundError
from backend.utils.serializers import serialize_alert, serialize_detection, serialize_detection_with_alert


_EXAMPLES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "ml", "data", "examples.json"
)


class DetectionService:
    @staticmethod
    def load_examples() -> dict:
        """
        Real flows taken from the CIC-IDS2017 CSVs (with their true dataset
        label) so the Threat Detection page can be demonstrated without
        typing 78 features. Only INPUTS are stored - never a prediction;
        the model classifies them live. Returns an empty list if the file
        is not present.
        """
        try:
            with open(_EXAMPLES_PATH, encoding="utf-8") as fh:
                data = json.load(fh)
            return {"source": data.get("source"), "items": data.get("items", [])}
        except (OSError, ValueError):
            return {"source": None, "items": []}

    @staticmethod
    def predict_and_record(
        features: dict,
        source_ip: str = None,
        destination_ip: str = None,
        source_port: int = None,
        destination_port: int = None,
        protocol: str = None,
        user_id: int = None,
        ip_address: str = None,
        prediction_service=None,
    ) -> dict:
        service = prediction_service or prediction_service_module.default_prediction_service
        result = service.predict(features)

        detection = Detection(
            prediction=result["prediction"],
            # The baseline model is binary-only (BENIGN/ATTACK) - it does
            # not classify a specific attack type, so attack_type stays
            # None until a multiclass model is trained (documented future
            # work in ml/training/train.py's metadata).
            attack_type=None,
            confidence=result["confidence"] if result["confidence"] is not None else 0.0,
            source_ip=source_ip,
            destination_ip=destination_ip,
            source_port=source_port,
            destination_port=destination_port,
            protocol=protocol,
        )

        alert = None
        with session_scope() as session:
            session.add(detection)
            session.flush()  # assigns detection.id without committing yet

            confidence_value = result["confidence"] if result["confidence"] is not None else 0.0
            threshold = SystemSettingService.get_float("detection_threshold", 0.5)
            # An attack below the admin-configured confidence threshold is
            # still recorded as a detection, but does not raise an alert.
            if result["prediction"] != "BENIGN" and confidence_value >= threshold:
                severity = determine_severity(result["confidence"])
                title, description = build_alert_title_and_description(result, source_ip, destination_ip)
                alert = _build_alert(detection.id, severity, title, description)
                session.add(alert)

        ActivityLogService.log(
            action="detection_created",
            user_id=user_id,
            description=f"Detection #{detection.id}: {result['prediction']} (confidence={result['confidence']}).",
            ip_address=ip_address,
        )
        if alert is not None:
            ActivityLogService.log(
                action="alert_created",
                user_id=user_id,
                description=f"Alert #{alert.id} ({alert.severity}) created for detection #{detection.id}.",
                ip_address=ip_address,
            )

        serialized_detection = serialize_detection(detection)
        serialized_alert = serialize_alert(alert)
        if serialized_alert is not None:
            try:
                EmailService.notify_alert(serialized_alert, serialized_detection)
            except Exception:   # an email problem must never break detection
                current_app.logger.exception("Alert email notification failed")

        return {
            "detection": serialized_detection,
            "alert": serialized_alert,
            "model_name": result["model_name"],
            # Real-time only (section 5): explanation is derived from this
            # specific input row against the model's real feature
            # importances. It is not persisted on the Detection row itself
            # (no raw feature vector is stored there), so it's only
            # available in this immediate prediction response - fetching
            # the detection later via GET /api/detection/<id> will not
            # include it. Documented in README's "Explainability" section.
            "explanation": result.get("explanation", []),
        }

    @staticmethod
    def list_detections(page: int = 1, per_page: int = 20, prediction: str = None) -> dict:
        query = Detection.query.order_by(Detection.timestamp.desc())
        if prediction:
            query = query.filter(Detection.prediction == prediction)

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()

        return {
            "items": [serialize_detection_with_alert(d) for d in items],
            "page": page,
            "per_page": per_page,
            "total": total,
        }

    @staticmethod
    def get_detection(detection_id: int) -> dict:
        from backend.core.extensions import db

        detection = db.session.get(Detection, detection_id)
        if detection is None:
            raise NotFoundError("Detection not found.")
        return serialize_detection_with_alert(detection)


def _build_alert(detection_id, severity, title, description):
    from backend.models import Alert

    return Alert(detection_id=detection_id, severity=severity, title=title, description=description, status="new")
