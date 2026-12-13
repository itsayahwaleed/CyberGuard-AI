"""
Dashboard KPIs and charts, optionally limited to a time window
(24h / 7d / 30d / custom date range; default = all time). Every number is
a real query over `detections` / `alerts`; "no data" is returned as None,
never as an invented zero.
"""

from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func

from backend.core.extensions import db
from backend.models import Alert, Detection
from backend.services.analytics_service import AnalyticsService
import backend.services.prediction_service as prediction_service_module
from backend.utils.exceptions import ValidationError

_RANGES = {"24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}


def _parse_day(text: str, field: str) -> datetime:
    try:
        d = date.fromisoformat(text)
    except (TypeError, ValueError):
        raise ValidationError("Invalid date.", errors={field: "Use the format YYYY-MM-DD."})
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def resolve_window(range_key: str = None, start: str = None, end: str = None) -> dict:
    """Returns {key, since, until, hourly}. `until` is exclusive."""
    key = (range_key or "all").lower()
    now = datetime.now(timezone.utc)
    if key == "all":
        return {"key": "all", "since": None, "until": None, "hourly": False}
    if key in _RANGES:
        return {"key": key, "since": now - _RANGES[key], "until": None, "hourly": key == "24h"}
    if key == "custom":
        if not start or not end:
            raise ValidationError("Custom range needs both dates.", errors={"from": "Required.", "to": "Required."})
        since, until = _parse_day(start, "from"), _parse_day(end, "to") + timedelta(days=1)
        if since >= until:
            raise ValidationError("The start date must not be after the end date.", errors={"from": "After end date."})
        if (until - since) > timedelta(days=366):
            raise ValidationError("The custom range is limited to one year.", errors={"to": "Range too long."})
        return {"key": "custom", "since": since, "until": until, "hourly": (until - since) <= timedelta(days=2)}
    raise ValidationError("Invalid range.", errors={"range": "Use one of: all, 24h, 7d, 30d, custom."})


def _between(query, column, window):
    if window["since"] is not None:
        query = query.filter(column >= window["since"])
    if window["until"] is not None:
        query = query.filter(column < window["until"])
    return query


class DashboardService:
    @staticmethod
    def summary(range_key: str = None, start: str = None, end: str = None) -> dict:
        window = resolve_window(range_key, start, end)

        detections = _between(Detection.query, Detection.timestamp, window)
        total = detections.count()
        attacks = detections.filter(Detection.prediction == "ATTACK").count()
        alerts = _between(Alert.query, Alert.created_at, window).filter(Alert.status != "resolved")
        active_alerts = alerts.count()
        critical_alerts = alerts.filter(Alert.severity == "Critical").count()

        avg_query = _between(db.session.query(func.avg(Detection.confidence)), Detection.timestamp, window)
        avg_confidence = avg_query.scalar()
        attack_rate = (attacks / total) if total > 0 else None

        return {
            "range": {
                "key": window["key"],
                "from": window["since"].isoformat() if window["since"] else None,
                "to": window["until"].isoformat() if window["until"] else None,
            },
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_traffic": total,
            "detected_attacks": attacks,
            "benign_traffic": total - attacks,
            "active_alerts": active_alerts,
            "critical_alerts": critical_alerts,
            # None (not 0) when there's no data yet - a real "no data" state.
            "attack_rate": round(attack_rate, 4) if attack_rate is not None else None,
            "average_confidence": round(float(avg_confidence), 4) if avg_confidence is not None else None,
            "ml_model_available": prediction_service_module.default_prediction_service.is_available(),
        }

    @staticmethod
    def charts(range_key: str = None, start: str = None, end: str = None) -> dict:
        window = resolve_window(range_key, start, end)
        return {
            "attacks_over_time": AnalyticsService.traffic_over_time(window["since"], window["until"], window["hourly"]),
            "severity_distribution": AnalyticsService.severity_distribution(window["since"], window["until"]),
            "bucket": "hour" if window["hourly"] else "day",
        }
