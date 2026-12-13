"""
Importing every model module here ensures they are all registered on
`db.metadata` before `db.create_all()` is called - otherwise SQLAlchemy
would silently skip creating tables for models that were never imported.
"""

from backend.models.user import User
from backend.models.activity_log import ActivityLog
from backend.models.system_setting import SystemSetting

# Phase 1 scope: Users, Activity Logs, and System Settings only.
# Detection / Alert / ModelMetrics are added once the ML pipeline
# (Phase 2) and the Detection/Alerts features (Phase 3) land.

__all__ = [
    "User",
    "ActivityLog",
    "SystemSetting",
]
