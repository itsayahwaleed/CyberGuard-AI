"""
System route tests, updated for PHASE 3's unified response envelope:
{"success": bool, "data": {...}} instead of a raw dict.
"""


def test_health_check_returns_unified_envelope(client):
    response = client.get("/api/system/health")
    assert response.status_code == 200

    body = response.get_json()
    assert body["success"] is True
    assert body["data"]["status"] == "ok"
    assert body["data"]["service"] == "CyberGuard AI API"


def test_system_status_reports_database_connected(client, monkeypatch, no_model_service):
    import backend.services.prediction_service as prediction_service_module

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", no_model_service)

    response = client.get("/api/system/status")
    assert response.status_code == 200

    body = response.get_json()
    assert body["success"] is True
    assert body["data"]["api"] == "running"
    assert body["data"]["database"] == "connected"
    assert body["data"]["ml_model"] == "not_trained_yet"
