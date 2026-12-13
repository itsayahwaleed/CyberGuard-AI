"""
Request validation utilities.

Kept dependency-free (no marshmallow/pydantic) since no such library is
in the locked technology stack - these are small, explicit helpers that
PHASE 4 (auth) and PHASE 6 (detection) will use to validate incoming
JSON bodies before touching the database or the ML model.
"""

import re

from flask import request

from backend.utils.exceptions import ValidationError

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def get_json_payload() -> dict:
    """Parses the request body as JSON, raising ValidationError if absent/invalid."""
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")
    return data


def require_fields(data: dict, fields: list) -> dict:
    """Raises ValidationError listing every missing/empty required field at once."""
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        raise ValidationError(
            "Missing required field(s).",
            errors={f: "This field is required." for f in missing},
        )
    return data


def validate_types(data: dict, field_types: dict) -> dict:
    """Raises ValidationError listing every field whose type doesn't match, if present."""
    errors = {}
    for field, expected_type in field_types.items():
        if field in data and data[field] is not None and not isinstance(data[field], expected_type):
            expected_name = getattr(expected_type, "__name__", str(expected_type))
            errors[field] = f"Expected type {expected_name}, got {type(data[field]).__name__}."
    if errors:
        raise ValidationError("Invalid field type(s).", errors=errors)
    return data


def validate_email_format(email: str) -> bool:
    return bool(_EMAIL_PATTERN.match(email or ""))


# --- Network-field validation (section 7: IPs, ports, protocols, ranges) ---
#
# Dependency-free by design (same rationale as the rest of this module).
# IPv4/IPv6 validated via the standard library `ipaddress` module rather
# than a hand-rolled regex, which is fragile for IPv6.

import ipaddress

_VALID_PROTOCOLS = {"TCP", "UDP", "ICMP", "HTTP", "HTTPS", "DNS", "FTP", "SSH", "6", "17", "1"}


def validate_ip_address(value: str) -> bool:
    """True if `value` is a syntactically valid IPv4 or IPv6 address."""
    if not value or not isinstance(value, str):
        return False
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def validate_port(value) -> bool:
    """True if `value` is an int (or int-like) in the valid TCP/UDP port range [0, 65535]."""
    if isinstance(value, bool):
        return False
    try:
        port = int(value)
    except (TypeError, ValueError):
        return False
    return 0 <= port <= 65535


def validate_protocol(value: str) -> bool:
    """True if `value` is a recognized transport/application protocol name or number."""
    if not value or not isinstance(value, str):
        return False
    return value.strip().upper() in _VALID_PROTOCOLS


def validate_network_fields(data: dict) -> None:
    """
    Validates the optional network-context fields shared by detection/
    simulation requests (source/destination IP, ports, protocol).
    Raises ValidationError listing every invalid field at once; fields
    that are simply absent are not required here (require_fields covers
    that separately) - only *present-but-malformed* values are rejected.
    """
    errors = {}

    for field in ("source_ip", "destination_ip"):
        val = data.get(field)
        if val not in (None, "") and not validate_ip_address(val):
            errors[field] = "Must be a valid IPv4 or IPv6 address."

    for field in ("source_port", "destination_port"):
        val = data.get(field)
        if val is not None and not validate_port(val):
            errors[field] = "Must be an integer port number between 0 and 65535."

    protocol = data.get("protocol")
    if protocol not in (None, "") and not validate_protocol(protocol):
        errors["protocol"] = (
            f"Unrecognized protocol '{protocol}'. Expected one of: "
            + ", ".join(sorted(_VALID_PROTOCOLS - {"6", "17", "1"}))
        )

    if errors:
        raise ValidationError("Invalid network field value(s).", errors=errors)
