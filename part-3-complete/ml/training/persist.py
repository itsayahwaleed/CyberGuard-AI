"""
Writes a training run's real metrics into the `model_metrics` table.

Accepts an optional `app` so tests can pass in a TestingConfig
(in-memory) app instead of hitting the project's real database file -
by default (real training runs via the CLI), a normal app is created
against whatever database is actually configured.
"""


def persist_metrics_to_db(metadata: dict, app=None):
    from backend.core import create_app
    from backend.core.extensions import db
    from backend.models import ModelMetrics

    app = app or create_app()
    with app.app_context():
        db.session.add(
            ModelMetrics(
                model_name=metadata["model_name"],
                accuracy=metadata["metrics"]["accuracy"],
                precision=metadata["metrics"]["precision"],
                recall=metadata["metrics"]["recall"],
                f1_score=metadata["metrics"]["f1"],
            )
        )
        db.session.commit()
