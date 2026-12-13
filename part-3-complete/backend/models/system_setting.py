"""
system_settings table.

Simple key/value store for configurable system settings (detection
threshold, alert severity rules, active model, notification toggles,
session/password policy - section 23). Added by explicit agreement
after PHASE 0, to fill the gap between section 11 and section 23 of
the original spec.
"""

from datetime import datetime, timezone

from backend.core.extensions import db


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=True)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self):
        return f"<SystemSetting {self.key}={self.value}>"
