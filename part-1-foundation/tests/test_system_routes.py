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


def test_system_status_reports_database_connected(client):
    response = client.get("/api/system/status")
    assert response.status_code == 200

    body = response.get_json()
    assert body["success"] is True
    assert body["data"]["api"] == "running"
    assert body["data"]["database"] == "connected"
    # No "ml_model" field yet in Phase 1 - added once the ML pipeline lands.
    assert "ml_model" not in body["data"]
