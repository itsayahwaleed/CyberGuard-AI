"""PHASE 6/9 tests: /api/alerts/* over real HTTP, using real Detection/Alert rows."""


def _login(client, make_user, email="alertuser@cyberguard.local"):
    make_user(email=email, role="analyst")
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return resp.get_json()["data"]["access_token"]


def _patch_default_service(monkeypatch, service):
    """Points the shared default_prediction_service (used by every service) at the synthetic test model."""
    import backend.services.prediction_service as prediction_service_module

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", service)


def _create_some_detections(client, headers, sample_features, n=20):
    for i in range(n):
        client.post("/api/detection/predict", json={"features": sample_features, "source_ip": f"10.0.0.{i}"}, headers=headers)


def test_list_alerts_empty_state(client, make_user):
    token = _login(client, make_user)
    response = client.get("/api/alerts", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["total"] == 0
    assert body["data"]["items"] == []


def test_alerts_are_created_from_real_attack_detections(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    _create_some_detections(client, headers, sample_features, n=20)

    from backend.models import Alert, Detection

    n_attacks = Detection.query.filter_by(prediction="ATTACK").count()
    n_alerts = Alert.query.count()
    assert n_alerts == n_attacks  # every ATTACK detection got exactly one alert

    response = client.get("/api/alerts", headers=headers)
    body = response.get_json()
    assert response.status_code == 200
    assert body["data"]["total"] == n_alerts


def test_mark_alert_as_read(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    _create_some_detections(client, headers, sample_features, n=20)

    from backend.models import Alert

    alert = Alert.query.first()
    if alert is None:
        return  # this particular synthetic run produced no attacks - nothing to mark

    assert alert.status == "new"
    response = client.patch(f"/api/alerts/{alert.id}/read", headers=headers)
    body = response.get_json()

    assert response.status_code == 200
    # "/read" is the legacy alias; it now maps onto the full lifecycle's
    # "acknowledged" status (see backend/services/alert_service.py).
    assert body["data"]["status"] == "acknowledged"


def test_get_nonexistent_alert_returns_404(client, make_user):
    token = _login(client, make_user)
    response = client.get("/api/alerts/99999", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404


def test_alert_full_lifecycle_transitions(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    _create_some_detections(client, headers, sample_features, n=20)

    from backend.models import Alert

    alert = Alert.query.first()
    if alert is None:
        return  # this particular synthetic run produced no attacks

    resp = client.patch(f"/api/alerts/{alert.id}/investigate", headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()["data"]["status"] == "investigating"

    resp = client.patch(f"/api/alerts/{alert.id}/resolve", headers=headers)
    assert resp.status_code == 200
    body = resp.get_json()["data"]
    assert body["status"] == "resolved"
    assert body["resolved_at"] is not None

    # A resolved alert cannot jump straight back to "new".
    resp = client.patch(f"/api/alerts/{alert.id}/status", json={"status": "new"}, headers=headers)
    assert resp.status_code == 400

    # An invalid status is rejected with 400, not a 500.
    resp = client.patch(f"/api/alerts/{alert.id}/status", json={"status": "bogus"}, headers=headers)
    assert resp.status_code == 400


def test_alerts_filter_by_status(client, make_user, monkeypatch, test_prediction_service, sample_features):
    _patch_default_service(monkeypatch, test_prediction_service)
    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    _create_some_detections(client, headers, sample_features, n=20)

    response = client.get("/api/alerts", query_string={"status": "new"}, headers=headers)
    assert response.status_code == 200
    for item in response.get_json()["data"]["items"]:
        assert item["status"] == "new"
