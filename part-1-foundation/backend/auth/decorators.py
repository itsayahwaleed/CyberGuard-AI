"""
Role-based access control.

`@role_required("admin")` (or multiple roles) verifies a valid JWT is
present, then checks the "role" claim embedded in the token against the
allowed roles - raising the same unified AppError types used everywhere
else in the backend (PHASE 3), so protected routes behave consistently
with the rest of the API.
"""

from functools import wraps

from flask_jwt_extended import verify_jwt_in_request, get_jwt

from backend.utils.exceptions import ForbiddenError


def role_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            role = claims.get("role")
            if role not in allowed_roles:
                raise ForbiddenError(
                    f"This action requires one of the following roles: {', '.join(allowed_roles)}."
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
