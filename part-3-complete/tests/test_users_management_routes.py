"""PHASE 13 tests: GET /api/users, PATCH /api/users/<id>, disable/enable."""


def _login(client, make_user, email, role="admin"):
    make_user(email=email, role=role)
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return resp.get_json()["data"]["access_token"]


def test_admin_can_list_users(client, make_user):
    make_user(email="listed1@cyberguard.local", role="analyst")
    make_user(email="listed2@cyberguard.local", role="analyst")
    token = _login(client, make_user, "listadmin@cyberguard.local")

    response = client.get("/api/users", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["total"] >= 3  # the 2 made + the admin itself


def test_analyst_cannot_list_users(client, make_user):
    token = _login(client, make_user, "listanalyst@cyberguard.local", role="analyst")
    response = client.get("/api/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_admin_can_update_user_role(client, make_user):
    target = make_user(email="target1@cyberguard.local", role="analyst")
    token = _login(client, make_user, "updateadmin@cyberguard.local")

    response = client.patch(
        f"/api/users/{target.id}",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["role"] == "admin"


def test_admin_can_disable_and_enable_user(client, make_user):
    target = make_user(email="target2@cyberguard.local", role="analyst")
    token = _login(client, make_user, "disableadmin@cyberguard.local")
    headers = {"Authorization": f"Bearer {token}"}

    disable_resp = client.patch(f"/api/users/{target.id}/disable", headers=headers)
    assert disable_resp.get_json()["data"]["is_active"] is False

    login_disabled = client.post(
        "/api/auth/login", json={"email": "target2@cyberguard.local", "password": "Password123"}
    )
    assert login_disabled.status_code == 403

    enable_resp = client.patch(f"/api/users/{target.id}/enable", headers=headers)
    assert enable_resp.get_json()["data"]["is_active"] is True


def test_update_nonexistent_user_returns_404(client, make_user):
    token = _login(client, make_user, "notfoundadmin@cyberguard.local")
    response = client.patch(
        "/api/users/99999", json={"role": "admin"}, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404
