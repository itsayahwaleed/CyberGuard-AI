"""
PHASE 4 tests: /api/auth/login, /api/auth/logout, /api/auth/me.

These go through the real Flask test client (real HTTP requests, real
JWTs issued and verified), not just service-layer function calls.
"""

from backend.models import ActivityLog


def test_login_success_returns_token_and_user(client, make_user):
    make_user(email="analyst@cyberguard.local", password="Password123", role="analyst")

    response = client.post(
        "/api/auth/login", json={"email": "analyst@cyberguard.local", "password": "Password123"}
    )
    body = response.get_json()

    assert response.status_code == 200
    assert body["success"] is True
    assert "access_token" in body["data"]
    assert body["data"]["user"]["email"] == "analyst@cyberguard.local"
    assert body["data"]["user"]["role"] == "analyst"
    assert "password" not in body["data"]["user"]
    assert "password_hash" not in body["data"]["user"]


def test_login_wrong_password_returns_401(client, make_user):
    make_user(email="user2@cyberguard.local", password="Password123")

    response = client.post(
        "/api/auth/login", json={"email": "user2@cyberguard.local", "password": "WrongPassword"}
    )
    body = response.get_json()

    assert response.status_code == 401
    assert body["success"] is False


def test_login_nonexistent_email_returns_401(client):
    response = client.post(
        "/api/auth/login", json={"email": "ghost@cyberguard.local", "password": "whatever"}
    )
    assert response.status_code == 401


def test_login_missing_fields_returns_400_with_field_errors(client):
    response = client.post("/api/auth/login", json={"email": "a@b.com"})
    body = response.get_json()

    assert response.status_code == 400
    assert body["success"] is False
    assert "password" in body["errors"]


def test_login_disabled_account_returns_403(client, make_user):
    make_user(email="disabled@cyberguard.local", password="Password123", is_active=False)

    response = client.post(
        "/api/auth/login", json={"email": "disabled@cyberguard.local", "password": "Password123"}
    )
    body = response.get_json()

    assert response.status_code == 403
    assert body["success"] is False


def test_me_requires_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_valid_token_returns_current_user(client, make_user):
    make_user(email="me@cyberguard.local", password="Password123", role="analyst")
    login_resp = client.post(
        "/api/auth/login", json={"email": "me@cyberguard.local", "password": "Password123"}
    )
    token = login_resp.get_json()["data"]["access_token"]

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["email"] == "me@cyberguard.local"


def test_me_with_garbage_token_returns_401(client):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_logout_revokes_the_token(client, make_user):
    make_user(email="logout@cyberguard.local", password="Password123")
    login_resp = client.post(
        "/api/auth/login", json={"email": "logout@cyberguard.local", "password": "Password123"}
    )
    token = login_resp.get_json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    logout_resp = client.post("/api/auth/logout", headers=headers)
    assert logout_resp.status_code == 200
    assert logout_resp.get_json()["success"] is True

    # The exact same token must now be rejected everywhere.
    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 401


def test_logout_requires_token(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 401


def test_login_and_logout_are_recorded_in_activity_log(client, make_user):
    make_user(email="logged@cyberguard.local", password="Password123")
    login_resp = client.post(
        "/api/auth/login", json={"email": "logged@cyberguard.local", "password": "Password123"}
    )
    token = login_resp.get_json()["data"]["access_token"]
    client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})

    actions = [log.action for log in ActivityLog.query.all()]
    assert "login_success" in actions
    assert "logout" in actions


def test_failed_login_is_recorded_in_activity_log(client, make_user):
    make_user(email="willfail@cyberguard.local", password="Password123")
    client.post(
        "/api/auth/login", json={"email": "willfail@cyberguard.local", "password": "WrongOne"}
    )

    actions = [log.action for log in ActivityLog.query.all()]
    assert "login_failed" in actions


def test_repeated_failed_logins_trigger_lockout(client, make_user, app):
    """Section 28: after LOGIN_MAX_FAILED_ATTEMPTS failures, further
    attempts are rejected with 429 even with the correct password."""
    make_user(email="lockout@cyberguard.local", password="Password123")
    max_attempts = app.config["LOGIN_MAX_FAILED_ATTEMPTS"]

    last_response = None
    for _ in range(max_attempts):
        last_response = client.post(
            "/api/auth/login", json={"email": "lockout@cyberguard.local", "password": "WrongOne"}
        )
    assert last_response.status_code == 401  # the Nth failure is still a normal 401

    # One more attempt - even with the CORRECT password - is now locked out.
    locked_response = client.post(
        "/api/auth/login", json={"email": "lockout@cyberguard.local", "password": "Password123"}
    )
    assert locked_response.status_code == 429
    assert locked_response.get_json()["success"] is False


def test_lockout_is_scoped_to_the_attempted_email(client, make_user):
    make_user(email="victim@cyberguard.local", password="Password123")
    make_user(email="other@cyberguard.local", password="Password123")

    for _ in range(10):
        client.post(
            "/api/auth/login", json={"email": "victim@cyberguard.local", "password": "WrongOne"}
        )

    # A different account is unaffected by another account's lockout.
    response = client.post(
        "/api/auth/login", json={"email": "other@cyberguard.local", "password": "Password123"}
    )
    assert response.status_code == 200
