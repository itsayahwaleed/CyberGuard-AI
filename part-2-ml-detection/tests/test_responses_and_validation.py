"""
PHASE 3 tests: response envelope helpers and validation utilities.
"""

import pytest

from backend.utils.responses import success_response, error_response
from backend.utils.validation import require_fields, validate_types, validate_email_format
from backend.utils.exceptions import ValidationError


def test_success_response_shape(app):
    with app.test_request_context():
        response, status_code = success_response(data={"a": 1}, message="ok")
        assert status_code == 200
        assert response.get_json() == {"success": True, "message": "ok", "data": {"a": 1}}


def test_success_response_without_data_or_message(app):
    with app.test_request_context():
        response, status_code = success_response()
        assert status_code == 200
        assert response.get_json() == {"success": True}


def test_error_response_shape(app):
    with app.test_request_context():
        response, status_code = error_response("bad input", 400, errors={"field": "required"})
        assert status_code == 400
        body = response.get_json()
        assert body["success"] is False
        assert body["message"] == "bad input"
        assert body["errors"] == {"field": "required"}


def test_require_fields_passes_when_all_present():
    data = {"email": "a@b.com", "password": "secret"}
    require_fields(data, ["email", "password"])  # should not raise


def test_require_fields_raises_and_lists_all_missing_fields():
    with pytest.raises(ValidationError) as exc_info:
        require_fields({"email": "a@b.com"}, ["email", "password", "role"])
    assert set(exc_info.value.errors.keys()) == {"password", "role"}
    assert exc_info.value.status_code == 400


def test_require_fields_treats_empty_string_as_missing():
    with pytest.raises(ValidationError) as exc_info:
        require_fields({"email": ""}, ["email"])
    assert "email" in exc_info.value.errors


def test_validate_types_passes_for_matching_types():
    validate_types({"age": 5, "name": "x"}, {"age": int, "name": str})  # should not raise


def test_validate_types_raises_for_mismatched_type():
    with pytest.raises(ValidationError) as exc_info:
        validate_types({"age": "five"}, {"age": int})
    assert "age" in exc_info.value.errors


def test_validate_types_ignores_missing_optional_fields():
    validate_types({}, {"age": int})  # field absent entirely -> no error


@pytest.mark.parametrize(
    "email,expected",
    [
        ("user@example.com", True),
        ("user.name+tag@example.co.uk", True),
        ("not-an-email", False),
        ("missing-at-sign.com", False),
        ("", False),
    ],
)
def test_validate_email_format(email, expected):
    assert validate_email_format(email) is expected
