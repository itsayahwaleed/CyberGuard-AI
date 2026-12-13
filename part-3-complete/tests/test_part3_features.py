"""
Part 3 features: email alerts, dataset validation, model info, dashboard time
ranges, readable IDs. SMTP is replaced by a fake class - no network is used.
"""

import re
import smtplib
from datetime import datetime, timedelta, timezone

import pytest

import backend.services.email_service as email_module
import backend.services.prediction_service as prediction_service_module
from backend.services.dataset_service import DatasetService


# ----------------------------------------------------------------- helpers
class FakePrediction:
    def __init__(self, prediction="ATTACK", confidence=0.95):
        self._r = {"prediction": prediction, "confidence": confidence, "model_name": "fake", "explanation": []}

    def is_available(self):
        return True

    def predict(self, features):
        return dict(self._r)


class FakeSMTP:
    sent, logins, fail_login, fail_connect = [], [], False, False

    def __init__(self, host, port, timeout=None):
        if FakeSMTP.fail_connect:
            raise ConnectionRefusedError("refused")
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self, context=None):
        pass

    def login(self, user, password):
        FakeSMTP.logins.append((user, password))
        if FakeSMTP.fail_login:
            raise smtplib.SMTPAuthenticationError(535, b"bad credentials")

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


@pytest.fixture(autouse=True)
def _reset_fake_smtp(monkeypatch):
    FakeSMTP.sent, FakeSMTP.logins, FakeSMTP.fail_login, FakeSMTP.fail_connect = [], [], False, False
    email_module._recent_sends.clear()
    monkeypatch.setattr(email_module.smtplib, "SMTP", FakeSMTP)


@pytest.fixture()
def smtp_configured(app):
    app.config.update(SMTP_HOST="smtp.test.local", SMTP_PORT=587, SMTP_USERNAME="bot@test.local",
                      SMTP_PASSWORD="SuperSecret123", ALERT_EMAIL_FROM="bot@test.local",
                      SMTP_USE_TLS=True, EMAIL_SEND_ASYNC=False)


def _admin(client, make_user, email="adm@cyberguard.local", role="admin"):
    make_user(email=email, password="Password123", role=role)
    r = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return {"Authorization": f"Bearer {r.get_json()['data']['access_token']}"}


def _predict(client, headers):
    return client.post("/api/detection/predict", json={"features": {"x": 1}}, headers=headers)


def _enable_email(client, headers, level="high", recipients="soc@test.local"):
    r = client.patch("/api/system/settings", headers=headers, json={
        "email_notifications_enabled": "true", "email_notify_level": level, "email_recipients": recipients})
    assert r.status_code == 200, r.get_json()


# ------------------------------------------------------------ settings
def test_email_settings_are_validated(client, make_user):
    h = _admin(client, make_user)
    for bad in ({"email_recipients": "not-an-email"}, {"email_notify_level": "everything"},
                {"email_notifications_enabled": "maybe"}):
        assert client.patch("/api/system/settings", json=bad, headers=h).status_code == 400
    ok = client.patch("/api/system/settings", headers=h,
                      json={"email_recipients": "A@x.com; b@y.com, a@x.com", "email_notifications_enabled": "on"})
    assert ok.get_json()["data"]["email_recipients"] == "a@x.com,b@y.com"
    assert ok.get_json()["data"]["email_notifications_enabled"] == "true"


# ------------------------------------------------------------ alert emails
def test_critical_attack_sends_email_with_ids(client, make_user, monkeypatch, smtp_configured):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    _enable_email(client, h, "high")
    resp = _predict(client, h)
    assert resp.status_code == 201
    assert len(FakeSMTP.sent) == 1
    msg = FakeSMTP.sent[0]
    assert "Critical" in msg["Subject"] and re.search(r"ALT-\d{4}-\d{6}", msg["Subject"])
    assert msg["To"] == "soc@test.local"
    assert "DET-" in msg.get_body(("plain",)).get_content()
    assert FakeSMTP.logins == [("bot@test.local", "SuperSecret123")]


@pytest.mark.parametrize("level,confidence,expected", [
    ("critical", 0.80, 0),   # High alert, level critical -> no email
    ("critical", 0.95, 1),
    ("high", 0.80, 1),
    ("high", 0.60, 0),       # Medium alert, level high -> no email
    ("all", 0.60, 1),
])
def test_notify_level_filters_by_severity(client, make_user, monkeypatch, smtp_configured, level, confidence, expected):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", confidence))
    h = _admin(client, make_user)
    _enable_email(client, h, level)
    _predict(client, h)
    assert len(FakeSMTP.sent) == expected


def test_no_email_when_disabled_or_benign(client, make_user, monkeypatch, smtp_configured):
    h = _admin(client, make_user)
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    _predict(client, h)                      # feature switched off by default
    _enable_email(client, h, "all")
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("BENIGN", 0.99))
    _predict(client, h)                      # benign never alerts
    assert FakeSMTP.sent == []


def test_smtp_failure_never_breaks_detection_and_is_logged(client, make_user, monkeypatch, smtp_configured):
    from backend.models import ActivityLog

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    _enable_email(client, h, "all")
    FakeSMTP.fail_connect = True
    resp = _predict(client, h)
    assert resp.status_code == 201 and resp.get_json()["data"]["alert"] is not None
    failed = ActivityLog.query.filter_by(action="email_failed").all()
    assert failed and "SuperSecret123" not in failed[0].description


def test_unconfigured_smtp_skips_quietly(client, make_user, monkeypatch, app):
    app.config.update(SMTP_HOST="", EMAIL_SEND_ASYNC=False)
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    _enable_email(client, h, "all")
    assert _predict(client, h).status_code == 201
    assert FakeSMTP.sent == []


def test_alert_emails_are_rate_limited(client, make_user, monkeypatch, app, smtp_configured):
    from backend.models import ActivityLog

    app.config["EMAIL_MAX_PER_MINUTE"] = 3
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    _enable_email(client, h, "all")
    for _ in range(6):
        assert _predict(client, h).status_code == 201     # detection is never blocked by the limit
    assert len(FakeSMTP.sent) == 3
    assert ActivityLog.query.filter_by(action="email_throttled").count() == 3


# ------------------------------------------------------- admin endpoints
def test_email_endpoints_are_admin_only(client, make_user, smtp_configured):
    h = _admin(client, make_user, "an@cyberguard.local", role="analyst")
    for method, path in (("get", "/api/system/email"), ("post", "/api/system/email/test"),
                         ("post", "/api/system/email/digest")):
        assert getattr(client, method)(path, headers=h).status_code == 403
        assert getattr(client, method)(path).status_code == 401


def test_email_status_never_exposes_the_password(client, make_user, smtp_configured):
    h = _admin(client, make_user)
    resp = client.get("/api/system/email", headers=h)
    data = resp.get_json()["data"]
    assert data["configured"] is True and data["password_set"] is True
    assert "SuperSecret123" not in resp.get_data(as_text=True)


def test_test_email_needs_config_and_recipients(client, make_user, app):
    h = _admin(client, make_user)
    app.config.update(SMTP_HOST="", ALERT_EMAIL_TO="")
    assert client.post("/api/system/email/test", headers=h).status_code == 400   # SMTP not configured


def test_test_email_success_and_auth_failure_without_leaking(client, make_user, smtp_configured):
    h = _admin(client, make_user)
    assert client.post("/api/system/email/test", headers=h).status_code == 400   # no recipients yet
    _enable_email(client, h, "high")
    ok = client.post("/api/system/email/test", headers=h)
    assert ok.status_code == 200 and len(FakeSMTP.sent) == 1
    FakeSMTP.fail_login = True
    bad = client.post("/api/system/email/test", headers=h)
    assert bad.status_code == 503
    assert "SuperSecret123" not in bad.get_data(as_text=True)


def test_digest_summarises_recent_alerts(client, make_user, monkeypatch, smtp_configured):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    _predict(client, h)
    _predict(client, h)
    _enable_email(client, h, "critical")
    FakeSMTP.sent.clear()
    email_module._recent_sends.clear()
    resp = client.post("/api/system/email/digest", headers=h)
    assert resp.status_code == 200 and resp.get_json()["data"]["alerts"] == 2
    assert "2 alert" in FakeSMTP.sent[0]["Subject"]


# ------------------------------------------------------------ readable ids
def test_ids_are_readable(client, make_user, monkeypatch):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", FakePrediction("ATTACK", 0.95))
    h = _admin(client, make_user)
    data = _predict(client, h).get_json()["data"]
    assert re.fullmatch(r"DET-\d{4}-\d{6}", data["detection"]["display_id"])
    assert re.fullmatch(r"ALT-\d{4}-\d{6}", data["alert"]["display_id"])
    assert data["alert"]["detection_display_id"] == data["detection"]["display_id"]


# ----------------------------------------------------------- dataset check
def _write_csv(path, rows, header=("Destination Port", "Flow Duration", "Label")):
    path.write_text(",".join(header) + "\n" + "\n".join(",".join(map(str, r)) for r in rows) + "\n")


def test_dataset_missing_when_folder_empty(tmp_path):
    result = DatasetService.validate(raw_dir=str(tmp_path))
    assert result["status"] == "missing" and result["files_found"] == 0 and len(result["missing_files"]) == 8


def test_dataset_counts_rows_features_and_bad_values(tmp_path):
    _write_csv(tmp_path / "a.csv", [(80, 1.5, "BENIGN"), (443, "Infinity", "BENIGN"), (22, "", "DoS")])
    result = DatasetService.validate(raw_dir=str(tmp_path), model_features=["Destination Port", "Flow Duration"])
    assert result["rows"] == 3 and result["features"] == 2
    assert result["label_column_present"] is True and result["columns_consistent"] is True
    assert result["matches_model"] is True
    assert result["missing_or_infinite_in_sample"] == 2        # one Infinity + one empty cell
    assert result["status"] == "incomplete"                    # only 1 of the 8 expected files


def test_dataset_detects_missing_label_and_model_mismatch(tmp_path):
    _write_csv(tmp_path / "a.csv", [(80, 1.5, 1)], header=("Destination Port", "Flow Duration", "Other"))
    result = DatasetService.validate(raw_dir=str(tmp_path), model_features=["Destination Port", "Bwd Packets"])
    assert result["status"] == "invalid" and result["label_column_present"] is False
    assert result["matches_model"] is False


def test_dataset_detects_inconsistent_columns(tmp_path):
    _write_csv(tmp_path / "a.csv", [(80, 1.5, "BENIGN")])
    _write_csv(tmp_path / "b.csv", [(80, "BENIGN")], header=("Destination Port", "Label"))
    assert DatasetService.validate(raw_dir=str(tmp_path))["columns_consistent"] is False


def test_dataset_endpoint_requires_login_and_hides_paths(client, make_user):
    assert client.get("/api/system/dataset").status_code == 401
    h = _admin(client, make_user)
    resp = client.get("/api/system/dataset", headers=h)
    assert resp.status_code == 200
    assert "/home" not in resp.get_data(as_text=True) and "ml/data" not in resp.get_data(as_text=True)


# -------------------------------------------------------------- model info
def test_model_info_reports_real_metadata(client, make_user, monkeypatch, test_prediction_service):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", test_prediction_service)
    h = _admin(client, make_user)
    info = client.get("/api/system/model", headers=h).get_json()["data"]
    meta = test_prediction_service.metadata()
    assert info["available"] is True and info["feature_count"] == len(meta["feature_columns"])
    assert info["metrics"]["accuracy"] == meta["metrics"]["accuracy"]
    assert info["confusion_matrix"] == meta["metrics"]["confusion_matrix"]
    imps = [f["importance"] for f in info["top_features"]]
    assert imps and imps == sorted(imps, reverse=True)


def test_model_info_when_untrained(client, make_user, monkeypatch, no_model_service):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", no_model_service)
    h = _admin(client, make_user)
    assert client.get("/api/system/model", headers=h).get_json()["data"] == {"available": False}


def test_status_reports_dataset_and_smtp(client, monkeypatch, no_model_service, app):
    monkeypatch.setattr(prediction_service_module, "default_prediction_service", no_model_service)
    app.config.update(SMTP_HOST="")
    data = client.get("/api/system/status").get_json()["data"]
    assert data["smtp"] == "not_configured" and data["dataset"] in ("ready", "incomplete", "missing")


# ----------------------------------------------------------- time ranges
def _old_detection(db, days_ago, prediction="BENIGN"):
    from backend.models import Detection

    ts = datetime.now(timezone.utc) - timedelta(days=days_ago)
    db.session.add(Detection(prediction=prediction, confidence=0.9, timestamp=ts, created_at=ts))
    db.session.commit()


def test_dashboard_ranges_filter_by_time(client, make_user, db):
    _old_detection(db, 0.1, "ATTACK")
    _old_detection(db, 3)
    _old_detection(db, 20)
    _old_detection(db, 60)
    h = _admin(client, make_user)
    total = lambda q: client.get("/api/dashboard/summary" + q, headers=h).get_json()["data"]["total_traffic"]
    assert total("") == 4 and total("?range=all") == 4
    assert total("?range=24h") == 1 and total("?range=7d") == 2 and total("?range=30d") == 3


def test_dashboard_custom_range_and_validation(client, make_user, db):
    _old_detection(db, 5)
    h = _admin(client, make_user)
    day = (datetime.now(timezone.utc) - timedelta(days=5)).date().isoformat()
    ok = client.get(f"/api/dashboard/summary?range=custom&from={day}&to={day}", headers=h)
    assert ok.get_json()["data"]["total_traffic"] == 1
    for q in ("?range=custom", "?range=custom&from=2026-02-01&to=2026-01-01", "?range=custom&from=abc&to=def",
              "?range=forever", "?range=custom&from=2020-01-01&to=2026-01-01"):
        assert client.get("/api/dashboard/summary" + q, headers=h).status_code == 400, q


def test_dashboard_charts_follow_range_and_hourly_buckets(client, make_user, db):
    _old_detection(db, 0.05, "ATTACK")
    _old_detection(db, 10)
    h = _admin(client, make_user)
    c24 = client.get("/api/dashboard/charts?range=24h", headers=h).get_json()["data"]
    assert c24["bucket"] == "hour" and sum(p["count"] for p in c24["attacks_over_time"]) == 1
    assert c24["attacks_over_time"][0]["attacks"] == 1
    c30 = client.get("/api/dashboard/charts?range=30d", headers=h).get_json()["data"]
    assert c30["bucket"] == "day" and sum(p["count"] for p in c30["attacks_over_time"]) == 2


def test_summary_has_last_updated_timestamp(client, make_user):
    h = _admin(client, make_user)
    data = client.get("/api/dashboard/summary", headers=h).get_json()["data"]
    assert data["generated_at"] and data["range"]["key"] == "all"
