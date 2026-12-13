"""Settings validation + the detection-threshold gate on alert creation."""

import backend.services.prediction_service as prediction_service_module


class _FakeService:
    """Stands in for the trained model so confidence is deterministic."""

    def __init__(self, prediction, confidence):
        self._result = {
            "prediction": prediction,
            "confidence": confidence,
            "model_name": "fake",
            "explanation": [],
        }

    def is_available(self):
        return True

    def predict(self, features):
        return dict(self._result)


def _login(client, make_user, email, role="admin"):
    make_user(email=email, password="Password123", role=role)
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return {"Authorization": f"Bearer {resp.get_json()['data']['access_token']}"}


def _predict(client, headers):
    return client.post("/api/detection/predict", json={"features": {"x": 1}}, headers=headers)


def test_rejects_unknown_setting_key(client, make_user):
    headers = _login(client, make_user, "s1@cyberguard.local")
    resp = client.patch("/api/system/settings", json={"evil_key": "1"}, headers=headers)
    assert resp.status_code == 400
    assert "evil_key" in resp.get_json()["errors"]


def test_rejects_out_of_range_threshold(client, make_user):
    headers = _login(client, make_user, "s2@cyberguard.local")
    for bad in ("1.5", "-0.1", "abc"):
        resp = client.patch("/api/system/settings", json={"detection_threshold": bad}, headers=headers)
        assert resp.status_code == 400, bad


def test_rejects_empty_system_name(client, make_user):
    headers = _login(client, make_user, "s3@cyberguard.local")
    resp = client.patch("/api/system/settings", json={"system_name": "   "}, headers=headers)
    assert resp.status_code == 400


def test_attack_below_threshold_is_recorded_without_alert(client, make_user, monkeypatch):
    from backend.models import Alert, Detection

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", _FakeService("ATTACK", 0.6))
    headers = _login(client, make_user, "s4@cyberguard.local")
    client.patch("/api/system/settings", json={"detection_threshold": "0.8"}, headers=headers)

    resp = _predict(client, headers)
    assert resp.status_code == 201
    assert resp.get_json()["data"]["alert"] is None
    assert Detection.query.count() == 1
    assert Alert.query.count() == 0


def test_attack_at_or_above_threshold_creates_alert(client, make_user, monkeypatch):
    from backend.models import Alert

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", _FakeService("ATTACK", 0.9))
    headers = _login(client, make_user, "s5@cyberguard.local")
    client.patch("/api/system/settings", json={"detection_threshold": "0.8"}, headers=headers)

    resp = _predict(client, headers)
    assert resp.get_json()["data"]["alert"] is not None
    assert Alert.query.count() == 1


def test_benign_never_creates_alert(client, make_user, monkeypatch):
    from backend.models import Alert

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", _FakeService("BENIGN", 0.99))
    headers = _login(client, make_user, "s6@cyberguard.local")
    _predict(client, headers)
    assert Alert.query.count() == 0
