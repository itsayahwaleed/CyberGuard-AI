"""
PHASE 4 tests: POST /api/users - admin-only creation, and role-based
access control (admin vs analyst) over real HTTP requests.
"""


def _login(client, email, password="Password123"):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    return resp.get_json()["data"]["access_token"]


def test_admin_can_create_user(client, make_user):
    make_user(email="admin1@cyberguard.local", role="admin")
    token = _login(client, "admin1@cyberguard.local")

    response = client.post(
        "/api/users",
        json={
            "name": "New Analyst",
            "email": "newanalyst@cyberguard.local",
            "password": "Password123",
            "role": "analyst",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 201
    assert body["success"] is True
    assert body["data"]["email"] == "newanalyst@cyberguard.local"
    assert body["data"]["role"] == "analyst"
    assert "password" not in body["data"]
    assert "password_hash" not in body["data"]


def test_analyst_cannot_create_user(client, make_user):
    make_user(email="analyst2@cyberguard.local", role="analyst")
    token = _login(client, "analyst2@cyberguard.local")

    response = client.post(
        "/api/users",
        json={"name": "X", "email": "x@cyberguard.local", "password": "Password123", "role": "analyst"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 403
    assert body["success"] is False


def test_create_user_without_token_returns_401(client):
    response = client.post(
        "/api/users",
        json={"name": "X", "email": "x@cyberguard.local", "password": "Password123", "role": "analyst"},
    )
    assert response.status_code == 401


def test_create_user_duplicate_email_returns_400(client, make_user):
    make_user(email="admin2@cyberguard.local", role="admin")
    make_user(email="dup@cyberguard.local", role="analyst")
    token = _login(client, "admin2@cyberguard.local")

    response = client.post(
        "/api/users",
        json={"name": "Dup", "email": "dup@cyberguard.local", "password": "Password123", "role": "analyst"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 400
    assert body["success"] is False
    assert "email" in body["errors"]


def test_create_user_invalid_role_returns_400(client, make_user):
    make_user(email="admin3@cyberguard.local", role="admin")
    token = _login(client, "admin3@cyberguard.local")

    response = client.post(
        "/api/users",
        json={"name": "X", "email": "roletest@cyberguard.local", "password": "Password123", "role": "superuser"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 400
    assert "role" in body["errors"]


def test_create_user_weak_password_returns_400(client, make_user):
    make_user(email="admin4@cyberguard.local", role="admin")
    token = _login(client, "admin4@cyberguard.local")

    response = client.post(
        "/api/users",
        json={"name": "X", "email": "weakpass@cyberguard.local", "password": "123", "role": "analyst"},
        headers={"Authorization": f"Bearer {token}"},
    )
    body = response.get_json()

    assert response.status_code == 400
    assert "password" in body["errors"]


def test_create_user_missing_fields_returns_400(client, make_user):
    make_user(email="admin5@cyberguard.local", role="admin")
    token = _login(client, "admin5@cyberguard.local")

    response = client.post(
        "/api/users",
        json={"email": "incomplete@cyberguard.local"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400


def test_create_user_is_recorded_in_activity_log(client, make_user):
    from backend.models import ActivityLog

    make_user(email="admin6@cyberguard.local", role="admin")
    token = _login(client, "admin6@cyberguard.local")

    client.post(
        "/api/users",
        json={"name": "X", "email": "audited@cyberguard.local", "password": "Password123", "role": "analyst"},
        headers={"Authorization": f"Bearer {token}"},
    )

    actions = [log.action for log in ActivityLog.query.all()]
    assert "user_created" in actions
