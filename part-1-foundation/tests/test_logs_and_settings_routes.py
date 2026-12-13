"""PHASE 13/23 tests: /api/logs/activity and /api/system/settings."""


def _login(client, make_user, email, role="analyst"):
    make_user(email=email, role=role)
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return resp.get_json()["data"]["access_token"]


def test_activity_logs_lists_real_events(client, make_user):
    token = _login(client, make_user, "logsuser@cyberguard.local")
    response = client.get("/api/logs/activity", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    # At minimum, this very login was already recorded.
    actions = [item["action"] for item in body["data"]["items"]]
    assert "login_success" in actions


def test_activity_logs_requires_token(client):
    response = client.get("/api/logs/activity")
    assert response.status_code == 401


def test_get_settings_returns_defaults(client, make_user):
    token = _login(client, make_user, "settingsuser@cyberguard.local")
    response = client.get("/api/system/settings", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert "detection_threshold" in body["data"]


def test_patch_settings_requires_admin(client, make_user):
    token = _login(client, make_user, "settingsanalyst@cyberguard.local", role="analyst")
    response = client.patch(
        "/api/system/settings",
        json={"detection_threshold": "0.7"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403


def test_admin_can_update_settings(client, make_user):
    token = _login(client, make_user, "settingsadmin@cyberguard.local", role="admin")
    response = client.patch(
        "/api/system/settings",
        json={"detection_threshold": "0.7"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["detection_threshold"] == "0.7"

    get_resp = client.get("/api/system/settings", headers={"Authorization": f"Bearer {token}"})
    assert get_resp.get_json()["data"]["detection_threshold"] == "0.7"
