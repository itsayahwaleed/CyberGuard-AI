"""
Analytics service - every number here is a real aggregate query over
`detections`/`alerts`/`model_metrics`. Returns None/empty collections
(never fabricated numbers) when there is no data yet.
"""

from sqlalchemy import case, func

from backend.core.extensions import db
from backend.models import Alert, Detection, ModelMetrics


class AnalyticsService:
    @staticmethod
    def attack_stats() -> dict:
        total = Detection.query.count()
        attacks = Detection.query.filter(Detection.prediction == "ATTACK").count()
        return {"total_detections": total, "attacks": attacks, "benign": total - attacks}

    @staticmethod
    def severity_distribution(since=None, until=None) -> dict:
        query = db.session.query(Alert.severity, func.count(Alert.id))
        if since is not None:
            query = query.filter(Alert.created_at >= since)
        if until is not None:
            query = query.filter(Alert.created_at < until)
        return {severity: count for severity, count in query.group_by(Alert.severity).all()}

    @staticmethod
    def traffic_over_time(since=None, until=None, hourly: bool = False) -> list:
        """Detections per day (or per hour) with how many of them were attacks."""
        bucket = func.strftime("%Y-%m-%d %H:00", Detection.timestamp) if hourly else func.date(Detection.timestamp)
        attacks = func.sum(case((Detection.prediction == "ATTACK", 1), else_=0))
        query = db.session.query(bucket, func.count(Detection.id), attacks)
        if since is not None:
            query = query.filter(Detection.timestamp >= since)
        if until is not None:
            query = query.filter(Detection.timestamp < until)
        rows = query.group_by(bucket).order_by(bucket).all()
        return [{"date": str(b), "count": total, "attacks": int(att or 0)} for b, total, att in rows]

    @staticmethod
    def model_performance() -> dict:
        """Returns the most recently trained model's real metrics, or None if none exist yet."""
        latest = ModelMetrics.query.order_by(ModelMetrics.trained_at.desc()).first()
        if latest is None:
            # A freshly created database has no model_metrics row, but a
            # shipped/trained model still carries its real evaluation in
            # metadata.json - show that rather than claiming "no model".
            from backend.services.model_info_service import ModelInfoService

            info = ModelInfoService.get()
            if not info.get("available"):
                return None
            m = info["metrics"]
            return {
                "model_name": info["model_name"], "accuracy": m["accuracy"], "precision": m["precision"],
                "recall": m["recall"], "f1_score": m["f1"], "trained_at": info["trained_at"],
            }
        return {
            "model_name": latest.model_name,
            "accuracy": latest.accuracy,
            "precision": latest.precision,
            "recall": latest.recall,
            "f1_score": latest.f1_score,
            "trained_at": latest.trained_at.isoformat() if latest.trained_at else None,
        }
