"""
System service.

Business logic for /api/system/* routes. Kept separate from the route
module so the health/status logic can be unit-tested directly and
reused (e.g. by a future CLI command) without going through Flask's
request/response cycle.
"""

from backend.models import User
import backend.services.prediction_service as prediction_service_module
from backend.services.dataset_service import DatasetService
from backend.services.email_service import EmailService


class SystemService:
    @staticmethod
    def health() -> dict:
        """Basic liveness info - does not touch the database."""
        return {"status": "ok", "service": "CyberGuard AI API"}

    @staticmethod
    def status() -> dict:
        """
        Real status of each dependency. The database check queries the
        `users` table, so an uninitialized schema is correctly reported
        rather than silently appearing healthy. The ML model status
        reflects whether ml/training/train.py has actually produced a
        saved model - never hard-coded.
        """
        try:
            User.query.count()
            db_status = "connected"
        except Exception:
            db_status = "not_initialized"

        return {
            "api": "running",
            "database": db_status,
            "ml_model": "loaded" if prediction_service_module.default_prediction_service.is_available() else "not_trained_yet",
            # Cheap checks only (file names / config); the full validation
            # lives at GET /api/system/dataset.
            "dataset": DatasetService.quick_status(),
            "smtp": "configured" if EmailService.is_configured() else "not_configured",
        }
