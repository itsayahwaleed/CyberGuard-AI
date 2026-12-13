"""
System service.

Business logic for /api/system/* routes. Kept separate from the route
module so the health/status logic can be unit-tested directly and
reused (e.g. by a future CLI command) without going through Flask's
request/response cycle.
"""

from backend.models import User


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
        rather than silently appearing healthy.

        Phase 1 scope: no ML model status field yet - it is added once
        the training pipeline (Phase 2) is integrated.
        """
        try:
            User.query.count()
            db_status = "connected"
        except Exception:
            db_status = "not_initialized"

        return {
            "api": "running",
            "database": db_status,
        }
