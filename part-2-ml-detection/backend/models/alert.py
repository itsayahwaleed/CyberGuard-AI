"""
alerts table.

Created from a Detection when the alert logic (section 35, implemented
in PHASE 9) decides the prediction warrants a security alert.
"""

from datetime import datetime, timezone

from backend.core.extensions import db


class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    detection_id = db.Column(
        db.Integer, db.ForeignKey("detections.id"), nullable=False, unique=True
    )

    severity = db.Column(db.String(20), nullable=False)  # 'Low' | 'Medium' | 'High' | 'Critical'
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    # 'new' | 'acknowledged' | 'investigating' | 'resolved' (section 3 of the
    # upgrade spec). 'read' is accepted as a legacy alias of 'acknowledged'
    # by the service layer for backward compatibility with older clients.
    status = db.Column(db.String(20), nullable=False, default="new")

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    resolved_at = db.Column(db.DateTime, nullable=True)

    detection = db.relationship("Detection", back_populates="alert")

    def __repr__(self):
        return f"<Alert id={self.id} severity={self.severity} status={self.status}>"
