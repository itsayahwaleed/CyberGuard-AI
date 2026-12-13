"""
Importing every model module here ensures they are all registered on
`db.metadata` before `db.create_all()` is called - otherwise SQLAlchemy
would silently skip creating tables for models that were never imported.
"""

from backend.models.user import User
from backend.models.detection import Detection
from backend.models.alert import Alert
from backend.models.activity_log import ActivityLog
from backend.models.model_metrics import ModelMetrics
from backend.models.system_setting import SystemSetting

__all__ = [
    "User",
    "Detection",
    "Alert",
    "ActivityLog",
    "ModelMetrics",
    "SystemSetting",
]
