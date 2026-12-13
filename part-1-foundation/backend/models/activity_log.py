"""
activity_logs table.

Records user actions across the system (logins, settings changes,
alert status changes, etc.), per section 22. `user_id` is nullable to
allow logging system-initiated actions that have no acting user.
"""

from datetime import datetime, timezone

from backend.core.extensions import db


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    action = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", back_populates="activity_logs")

    def __repr__(self):
        return f"<ActivityLog id={self.id} action={self.action} user_id={self.user_id}>"
