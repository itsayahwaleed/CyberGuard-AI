"""
Shared pytest fixtures.

Uses TestingConfig (in-memory SQLite) so tests never touch the real
database file, and each test gets a clean schema.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from backend.core import create_app
from backend.core.config import TestingConfig
from backend.core.extensions import db as _db


@pytest.fixture()
def app():
    application = create_app(TestingConfig)
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def db(app):
    return _db


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def make_user(db):
    """Factory fixture: creates and commits a User with a real hashed password."""
    from backend.auth.password import hash_password
    from backend.models import User

    def _make(email, password="Password123", role="analyst", name="Test User", is_active=True):
        user = User(
            name=name,
            email=email,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        db.session.add(user)
        db.session.commit()
        return user

    return _make


@pytest.fixture(scope="session")
def synthetic_raw_dir(tmp_path_factory):
    """Directory containing a small SYNTHETIC CIC-IDS2017-like CSV (see tests/synthetic_data.py) - not real data."""
    from tests.synthetic_data import build_synthetic_cic_like_csv

    raw_dir = tmp_path_factory.mktemp("synthetic_raw")
    build_synthetic_cic_like_csv(raw_dir / "synthetic_fixture.csv")
    return str(raw_dir)


@pytest.fixture(scope="session")
def synthetic_trained_model_dir(tmp_path_factory, synthetic_raw_dir):
    """
    Trains the real pipeline once per test session on the synthetic
    fixture and returns the directory containing the saved model/metadata,
    so detection/prediction/simulation tests have something real to load
    without touching the project's real ml/models/ directory.
    """
    from ml.training.train import run_training

    output_dir = tmp_path_factory.mktemp("synthetic_model")
    run_training(raw_dir=synthetic_raw_dir, output_dir=str(output_dir), persist_metrics=False)

    return str(output_dir)


@pytest.fixture()
def test_prediction_service(synthetic_trained_model_dir):
    from backend.services.prediction_service import PredictionService

    return PredictionService(model_dir=synthetic_trained_model_dir)


@pytest.fixture()
def no_model_service(tmp_path):
    """
    A PredictionService pointed at a guaranteed-empty directory, for tests
    that specifically exercise the "model not trained yet" code path.
    Deliberately NOT dependent on the ambient ml/models/ directory being
    empty - that directory legitimately holds a real trained model once
    someone runs ml/training/train.py on the real dataset, which must not
    make these tests flaky/fail.
    """
    from backend.services.prediction_service import PredictionService

    return PredictionService(model_dir=str(tmp_path / "empty_model_dir"))


@pytest.fixture()
def sample_features(synthetic_trained_model_dir):
    """A valid feature dict (matching the synthetic model's expected columns) for prediction tests."""
    import json
    import os

    with open(os.path.join(synthetic_trained_model_dir, "metadata.json")) as f:
        metadata = json.load(f)

    values = {}
    for col in metadata["feature_columns"]:
        values[col] = 6 if col == "Protocol" else 100
    return values
