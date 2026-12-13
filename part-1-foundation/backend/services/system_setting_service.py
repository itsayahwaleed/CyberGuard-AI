"""
System settings service (section 23) over the `system_settings` table.
"""

from backend.models import SystemSetting
from backend.utils.db_helpers import session_scope

DEFAULT_SETTINGS = {
    "detection_threshold": "0.5",
    "email_notifications_enabled": "false",
    "system_name": "CyberGuard AI",
}


class SystemSettingService:
    @staticmethod
    def get_all() -> dict:
        rows = SystemSetting.query.all()
        settings = dict(DEFAULT_SETTINGS)
        settings.update({row.key: row.value for row in rows})
        return settings

    @staticmethod
    def update(updates: dict) -> dict:
        with session_scope() as session:
            for key, value in updates.items():
                existing = SystemSetting.query.filter_by(key=key).first()
                if existing is not None:
                    existing.value = str(value)
                    session.add(existing)
                else:
                    session.add(SystemSetting(key=key, value=str(value)))

        return SystemSettingService.get_all()
