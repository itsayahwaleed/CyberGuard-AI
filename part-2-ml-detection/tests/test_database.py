"""
PHASE 2 tests: verify the database schema is created correctly and that
relationships between models behave as designed. These are executed for
real (not just asserted to exist) - see the run output shared with the
user for actual pass/fail results.
"""

from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from backend.models import User, Detection, Alert, ActivityLog, ModelMetrics, SystemSetting


EXPECTED_TABLES = {
    "users",
    "detections",
    "alerts",
    "activity_logs",
    "model_metrics",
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


def test_detection_alert_one_to_one_relationship(db):
    detection = Detection(
        prediction="ATTACK",
        attack_type="DoS",
        confidence=0.94,
        source_ip="10.0.0.5",
        destination_ip="10.0.0.1",
        source_port=443,
        destination_port=51321,
        protocol="TCP",
        timestamp=datetime.now(timezone.utc),
    )
    db.session.add(detection)
    db.session.commit()

    alert = Alert(
        detection_id=detection.id,
        severity="High",
        title="DoS attack detected",
        description="Automated detection from ML model",
        status="new",
    )
    db.session.add(alert)
    db.session.commit()

    assert detection.alert is not None
    assert detection.alert.severity == "High"
    assert alert.detection.attack_type == "DoS"


def test_alert_detection_id_must_be_unique(db):
    detection = Detection(prediction="ATTACK", attack_type="PortScan", confidence=0.8,
                           timestamp=datetime.now(timezone.utc))
    db.session.add(detection)
    db.session.commit()

    db.session.add(Alert(detection_id=detection.id, severity="Medium", title="Alert 1"))
    db.session.commit()

    db.session.add(Alert(detection_id=detection.id, severity="Low", title="Duplicate alert"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_detection_without_alert_is_allowed(db):
    detection = Detection(prediction="BENIGN", confidence=0.99, timestamp=datetime.now(timezone.utc))
    db.session.add(detection)
    db.session.commit()

    assert detection.alert is None


def test_model_metrics_insert(db):
    metrics = ModelMetrics(
        model_name="RandomForest_v1",
        accuracy=0.0,
        precision=0.0,
        recall=0.0,
        f1_score=0.0,
    )
    db.session.add(metrics)
    db.session.commit()

    fetched = ModelMetrics.query.filter_by(model_name="RandomForest_v1").first()
    assert fetched is not None
    # Explicitly a placeholder row for schema testing only - not a real
    # training result. Real metrics are only inserted by PHASE 5.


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
