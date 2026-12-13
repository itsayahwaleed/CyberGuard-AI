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


# NOTE (Phase 1 scope): the ML-related fixtures (synthetic_raw_dir,
# synthetic_trained_model_dir, test_prediction_service, no_model_service,
# sample_features) are introduced in Phase 2 once ml/ and the Random
# Forest pipeline are added to the project.
