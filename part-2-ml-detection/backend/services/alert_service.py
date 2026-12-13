"""
Alert severity rules.

A simple, documented, threshold-based mapping from model confidence to
severity - explicitly NOT a scientifically validated "danger score",
just a clear operational default (section 35: "make severity rules
clear and adjustable"). Intended to become configurable via
`system_settings` in a later phase; hardcoded here as documented
defaults in the meantime.
"""

SEVERITY_THRESHOLDS = [
    (0.90, "Critical"),
    (0.75, "High"),
    (0.50, "Medium"),
]
DEFAULT_SEVERITY = "Low"


def determine_severity(confidence: float) -> str:
    if confidence is None:
        return DEFAULT_SEVERITY
    for threshold, severity in SEVERITY_THRESHOLDS:
        if confidence >= threshold:
            return severity
    return DEFAULT_SEVERITY


def build_alert_title_and_description(prediction_result: dict, source_ip: str = None, destination_ip: str = None):
    confidence = prediction_result.get("confidence")
    confidence_str = f"{confidence:.2%}" if confidence is not None else "unknown"

    title = "Suspicious traffic detected"
    description = (
        f"The ML model classified this traffic as {prediction_result['prediction']} "
        f"with {confidence_str} confidence"
    )
    if source_ip or destination_ip:
        description += f" ({source_ip or '?'} -> {destination_ip or '?'})"
    description += "."

    return title, description


#: Full alert lifecycle (section 3 of the upgrade spec). Order matters
#: for _INVALID_TRANSITIONS below but any status can still be set directly
#: by an authorized user (e.g. skipping straight to "resolved") - this
#: isn't a strict workflow engine, just a fixed vocabulary + a few
#: guard rails against obviously-wrong transitions.
ALERT_STATUSES = ("new", "acknowledged", "investigating", "resolved")

#: Legacy alias accepted on input (older frontend/API clients used "read").
_STATUS_ALIASES = {"read": "acknowledged"}

#: Once resolved, an alert should be reopened deliberately (back to
#: "investigating"), not silently overwritten - everything else is
#: allowed so an analyst can jump straight to any state that fits.
_INVALID_TRANSITIONS = {
    ("resolved", "new"),
}


class AlertService:
    """Read/update operations over stored Alerts (section 17 of the spec)."""

    @staticmethod
    def _normalize_status(status: str) -> str:
        from backend.utils.exceptions import ValidationError

        if status is None:
            return None
        normalized = _STATUS_ALIASES.get(status.strip().lower(), status.strip().lower())
        if normalized not in ALERT_STATUSES:
            raise ValidationError(
                f"Invalid status '{status}'. Must be one of: {', '.join(ALERT_STATUSES)}."
            )
        return normalized

    @staticmethod
    def list_alerts(
        page: int = 1,
        per_page: int = 20,
        severity: str = None,
        status: str = None,
        attack_type: str = None,
    ) -> dict:
        from backend.models import Alert, Detection

        query = Alert.query.order_by(Alert.created_at.desc())
        if severity:
            query = query.filter(Alert.severity == severity)
        if status:
            query = query.filter(Alert.status == AlertService._normalize_status(status))
        if attack_type:
            # attack_type lives on the linked Detection, not Alert itself
            # (the model doesn't classify attack sub-types yet - see
            # detection_service.py - but the filter is wired end-to-end
            # so it works automatically once a multiclass model is trained).
            query = query.join(Detection, Alert.detection_id == Detection.id).filter(
                Detection.attack_type == attack_type
            )

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()

        from backend.utils.serializers import serialize_alert

        return {
            "items": [serialize_alert(a) for a in items],
            "page": page,
            "per_page": per_page,
            "total": total,
        }

    @staticmethod
    def get_alert(alert_id: int) -> dict:
        from backend.core.extensions import db
        from backend.models import Alert
        from backend.utils.exceptions import NotFoundError
        from backend.utils.serializers import serialize_alert

        alert = db.session.get(Alert, alert_id)
        if alert is None:
            raise NotFoundError("Alert not found.")
        return serialize_alert(alert)

    @staticmethod
    def update_status(alert_id: int, new_status: str, user_id: int = None, ip_address: str = None) -> dict:
        """
        Moves an alert to any status in ALERT_STATUSES (new/acknowledged/
        investigating/resolved), recording the transition in
        activity_logs and stamping resolved_at when it becomes resolved
        (and clearing it if it's ever reopened).
        """
        from datetime import datetime, timezone

        from backend.models import Alert
        from backend.services.activity_log_service import ActivityLogService
        from backend.utils.db_helpers import session_scope
        from backend.utils.exceptions import NotFoundError, ValidationError
        from backend.utils.serializers import serialize_alert

        normalized = AlertService._normalize_status(new_status)

        with session_scope() as session:
            alert = session.get(Alert, alert_id)
            if alert is None:
                raise NotFoundError("Alert not found.")

            if (alert.status, normalized) in _INVALID_TRANSITIONS:
                raise ValidationError(
                    "Cannot move a resolved alert directly back to 'new'. "
                    "Reopen it as 'investigating' first."
                )

            previous_status = alert.status
            alert.status = normalized
            alert.resolved_at = datetime.now(timezone.utc) if normalized == "resolved" else None

            ActivityLogService.log(
                action="alert_status_changed",
                user_id=user_id,
                description=f"Alert #{alert.id} status changed: {previous_status} -> {normalized}.",
                ip_address=ip_address,
            )

            return serialize_alert(alert)

    @staticmethod
    def mark_as_read(alert_id: int, user_id: int = None, ip_address: str = None) -> dict:
        """Legacy alias, kept for backward compatibility: marks an alert acknowledged."""
        return AlertService.update_status(alert_id, "acknowledged", user_id=user_id, ip_address=ip_address)
