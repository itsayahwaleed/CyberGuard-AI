"""
detections table.

Each row is the result of running the ML prediction service on one
network traffic record (real dataset row or simulated), per section 11.
"""

from datetime import datetime, timezone

from backend.core.extensions import db


class Detection(db.Model):
    __tablename__ = "detections"

    id = db.Column(db.Integer, primary_key=True)
    prediction = db.Column(db.String(20), nullable=False)  # 'BENIGN' | 'ATTACK'
    attack_type = db.Column(db.String(50), nullable=True)
    confidence = db.Column(db.Float, nullable=False)

    source_ip = db.Column(db.String(45), nullable=True)
    destination_ip = db.Column(db.String(45), nullable=True)
    source_port = db.Column(db.Integer, nullable=True)
    destination_port = db.Column(db.Integer, nullable=True)
    protocol = db.Column(db.String(20), nullable=True)

    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationship: one detection has at most one alert.
    alert = db.relationship(
        "Alert", back_populates="detection", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Detection id={self.id} prediction={self.prediction} confidence={self.confidence}>"
