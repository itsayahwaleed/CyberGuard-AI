"""
model_metrics table.

One row per training run, storing metrics actually produced by
ml/training/train.py + ml/evaluation (PHASE 5). No row in this table
is ever inserted with invented numbers - this table stays empty until
a real training run happens.
"""

from datetime import datetime, timezone

from backend.core.extensions import db


class ModelMetrics(db.Model):
    __tablename__ = "model_metrics"

    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(100), nullable=False)

    accuracy = db.Column(db.Float, nullable=False)
    precision = db.Column(db.Float, nullable=False)
    recall = db.Column(db.Float, nullable=False)
    f1_score = db.Column(db.Float, nullable=False)

    trained_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<ModelMetrics model={self.model_name} f1={self.f1_score}>"
