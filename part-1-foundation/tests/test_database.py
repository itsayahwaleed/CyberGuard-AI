"""
Phase 1 tests: verify the database schema is created correctly and that
relationships between models behave as designed. These are executed for
real (not just asserted to exist) - see the run output shared with the
user for actual pass/fail results.

Scope: User, ActivityLog, SystemSetting. Detection / Alert / ModelMetrics
are added in a later phase once the ML pipeline and the Detection/Alerts
features land.
"""

import pytest
from sqlalchemy.exc import IntegrityError

from backend.models import User, ActivityLog, SystemSetting


EXPECTED_TABLES = {
    "users",
    "activity_logs",
    "system_settings",
}


def test_all_expected_tables_are_created(db):
    actual_tables = set(db.metadata.tables.keys())
    assert EXPECTED_TABLES.issubset(actual_tables)


def test_create_user(db):
    user = User(
        name="Admin User",
        email="admin@cyberguard.local",
        password_hash="hashed-value",
        role="admin",
    )
    db.session.add(user)
    db.session.commit()

    fetched = User.query.filter_by(email="admin@cyberguard.local").first()
    assert fetched is not None
    assert fetched.role == "admin"
    assert fetched.is_active is True


def test_user_email_must_be_unique(db):
    db.session.add(User(name="A", email="dup@cyberguard.local", password_hash="x"))
    db.session.commit()

    db.session.add(User(name="B", email="dup@cyberguard.local", password_hash="y"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_user_activity_log_relationship(db):
    user = User(name="Analyst", email="analyst@cyberguard.local", password_hash="x", role="analyst")
    db.session.add(user)
    db.session.commit()

    log = ActivityLog(user_id=user.id, action="login", description="User logged in", ip_address="127.0.0.1")
    db.session.add(log)
    db.session.commit()

    assert len(user.activity_logs) == 1
    assert user.activity_logs[0].action == "login"
    assert log.user.email == "analyst@cyberguard.local"


def test_activity_log_allows_null_user(db):
    log = ActivityLog(user_id=None, action="system_startup", description="System initialized")
    db.session.add(log)
    db.session.commit()

    assert log.id is not None
    assert log.user is None


def test_system_setting_key_is_unique(db):
    db.session.add(SystemSetting(key="detection_threshold", value="0.8"))
    db.session.commit()

    db.session.add(SystemSetting(key="detection_threshold", value="0.9"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_system_setting_crud(db):
    setting = SystemSetting(key="email_notifications_enabled", value="false")
    db.session.add(setting)
    db.session.commit()

    fetched = SystemSetting.query.filter_by(key="email_notifications_enabled").first()
    assert fetched.value == "false"

    fetched.value = "true"
    db.session.commit()

    refetched = SystemSetting.query.filter_by(key="email_notifications_enabled").first()
    assert refetched.value == "true"
