"""
PHASE 3 tests: verify unified error handling over *real* HTTP requests
through the Flask test client - not just by calling functions directly.

Each test registers a temporary route on the live `app` fixture that
deliberately raises a specific error, then asserts the HTTP response has
the correct status code and the unified {"success": false, ...} shape.
"""

from backend.utils.exceptions import ValidationError, UnauthorizedError, ForbiddenError, NotFoundError


def test_validation_error_returns_unified_400(app, client):
    @app.route("/api/_test/validation-error")
    def _raise_validation_error():
        raise ValidationError("Bad input", errors={"field": "required"})

    response = client.get("/api/_test/validation-error")
    body = response.get_json()

    assert response.status_code == 400
    assert body["success"] is False
    assert body["message"] == "Bad input"
    assert body["errors"] == {"field": "required"}


def test_unauthorized_error_returns_unified_401(app, client):
    @app.route("/api/_test/unauthorized-error")
    def _raise_unauthorized_error():
        raise UnauthorizedError()

    response = client.get("/api/_test/unauthorized-error")
    body = response.get_json()

    assert response.status_code == 401
    assert body["success"] is False
    assert body["message"] == "Authentication required."


def test_forbidden_error_returns_unified_403(app, client):
    @app.route("/api/_test/forbidden-error")
    def _raise_forbidden_error():
        raise ForbiddenError()

    response = client.get("/api/_test/forbidden-error")
    body = response.get_json()

    assert response.status_code == 403
    assert body["success"] is False


def test_not_found_error_returns_unified_404(app, client):
    @app.route("/api/_test/not-found-error")
    def _raise_not_found_error():
        raise NotFoundError("Detection not found.")

    response = client.get("/api/_test/not-found-error")
    body = response.get_json()

    assert response.status_code == 404
    assert body["success"] is False
    assert body["message"] == "Detection not found."


def test_unknown_route_returns_unified_404(client):
    response = client.get("/api/this-route-does-not-exist")
    body = response.get_json()

    assert response.status_code == 404
    assert body["success"] is False


def test_wrong_http_method_returns_unified_405(client):
    # /api/system/health only supports GET.
    response = client.post("/api/system/health")
    body = response.get_json()

    assert response.status_code == 405
    assert body["success"] is False


def test_unexpected_exception_returns_unified_500_without_leaking_details(app, client):
    @app.route("/api/_test/boom")
    def _raise_unexpected_error():
        raise RuntimeError("some internal secret detail that must not leak")

    response = client.get("/api/_test/boom")
    body = response.get_json()

    assert response.status_code == 500
    assert body["success"] is False
    assert "internal secret detail" not in body["message"]
    assert body["message"] == "An unexpected error occurred."
