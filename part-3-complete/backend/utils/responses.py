"""
Unified API response envelope.

Every JSON response from this API - success or error - follows the same
shape, so the frontend (and API consumers/documentation in PHASE 18)
only need to handle one structure:

    Success: {"success": true, "data": {...}, "message": "..."}
    Error:   {"success": false, "message": "...", "errors": {...}}

`message` is optional on success. `errors` is optional on error (used
for field-level validation details).
"""

from flask import jsonify


def success_response(data=None, message: str = None, status_code: int = 200):
    body = {"success": True}
    if message is not None:
        body["message"] = message
    if data is not None:
        body["data"] = data
    return jsonify(body), status_code


def error_response(message: str, status_code: int = 400, errors: dict = None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status_code
