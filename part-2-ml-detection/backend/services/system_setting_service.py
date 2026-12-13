"""
System settings service over the `system_settings` table.

Every setting is declared once in SETTINGS_SCHEMA with its default and a
validator, so the API only ever accepts known keys with valid values
(an admin cannot store arbitrary keys or out-of-range numbers).
"""

from backend.models import SystemSetting
from backend.utils.db_helpers import session_scope
from backend.utils.exceptions import ValidationError


def _validate_system_name(value):
    text = str(value).strip()
    if not 1 <= len(text) <= 80:
        raise ValueError("Must be between 1 and 80 characters.")
    return text


def _validate_threshold(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("Must be a number between 0 and 1.")
    if not 0.0 <= number <= 1.0:
        raise ValueError("Must be between 0 and 1.")
    return str(round(number, 4))


# key -> (default value as stored string, validator returning the stored string)
SETTINGS_SCHEMA = {
    "system_name": ("CyberGuard AI", _validate_system_name),
    # An ATTACK classification only raises an alert when the model's
    # confidence is at least this value (below it, the detection is still
    # recorded, but no alert is created).
    "detection_threshold": ("0.5", _validate_threshold),
}

DEFAULT_SETTINGS = {key: default for key, (default, _) in SETTINGS_SCHEMA.items()}


class SystemSettingService:
    @staticmethod
    def get_all() -> dict:
        rows = SystemSetting.query.all()
        settings = dict(DEFAULT_SETTINGS)
        settings.update({row.key: row.value for row in rows if row.key in SETTINGS_SCHEMA})
        return settings

    @staticmethod
    def get_float(key: str, fallback: float) -> float:
        try:
            return float(SystemSettingService.get_all().get(key, fallback))
        except (TypeError, ValueError):
            return fallback

    @staticmethod
    def validate(updates: dict) -> dict:
        errors, clean = {}, {}
        for key, value in updates.items():
            if key not in SETTINGS_SCHEMA:
                errors[key] = "Unknown setting."
                continue
            try:
                clean[key] = SETTINGS_SCHEMA[key][1](value)
            except ValueError as exc:
                errors[key] = str(exc)
        if errors:
            raise ValidationError("Invalid settings.", errors=errors)
        return clean

    @staticmethod
    def update(updates: dict) -> dict:
        clean = SystemSettingService.validate(updates)
        with session_scope() as session:
            for key, value in clean.items():
                existing = SystemSetting.query.filter_by(key=key).first()
                if existing is not None:
                    existing.value = value
                    session.add(existing)
                else:
                    session.add(SystemSetting(key=key, value=value))

        return SystemSettingService.get_all()
