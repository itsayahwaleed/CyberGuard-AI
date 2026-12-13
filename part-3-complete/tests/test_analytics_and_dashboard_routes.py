"""PHASE 11 tests: /api/analytics/* and /api/dashboard/* - real aggregate queries, honest empty states."""


def _login(client, make_user, email="analyticsuser@cyberguard.local"):
    make_user(email=email, role="analyst")
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return resp.get_json()["data"]["access_token"]


def _patch_default_service(monkeypatch, service):
    """Points the shared default_prediction_service (used by every service) at the synthetic test model."""
    import backend.services.prediction_service as prediction_service_module

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", service)


def test_dashboard_summary_empty_state(client, make_user, monkeypatch, no_model_service):
    _patch_default_service(monkeypatch, no_model_service)
    token = _login(client, make_user)
    response = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["total_traffic"] == 0
    assert body["data"]["active_alerts"] == 0
    assert body["data"]["critical_alerts"] == 0
    # No detections yet -> real "no data" state, not a fabricated 0.
    assert body["data"]["attack_rate"] is None
    assert body["data"]["average_confidence"] is None
    assert body["data"]["ml_model_available"] is False


def test_dashboard_summary_reflects_real_detections(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    for i in range(5):
        client.post("/api/detection/predict", json={"features": sample_features}, headers=headers)

    response = client.get("/api/dashboard/summary", headers=headers)
    body = response.get_json()

    assert body["data"]["total_traffic"] == 5
    assert body["data"]["ml_model_available"] is True
    assert 0.0 <= body["data"]["attack_rate"] <= 1.0
    assert 0.0 <= body["data"]["average_confidence"] <= 1.0


def test_analytics_model_performance_none_when_untrained(client, make_user, monkeypatch, no_model_service):
    _patch_default_service(monkeypatch, no_model_service)
    token = _login(client, make_user)
    response = client.get("/api/analytics/model-performance", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"] is None


def test_analytics_attacks_endpoint(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    for _ in range(4):
        client.post("/api/detection/predict", json={"features": sample_features}, headers=headers)

    response = client.get("/api/analytics/attacks", headers=headers)
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["total_detections"] == 4
    assert body["data"]["attacks"] + body["data"]["benign"] == 4


def test_analytics_requires_token(client):
    response = client.get("/api/analytics/attacks")
    assert response.status_code == 401


def test_analytics_model_performance_falls_back_to_model_metadata(client, make_user, monkeypatch, test_prediction_service):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    perf = client.get("/api/analytics/model-performance", headers={"Authorization": f"Bearer {token}"}).get_json()["data"]
    assert perf["accuracy"] == test_prediction_service.metadata()["metrics"]["accuracy"]
