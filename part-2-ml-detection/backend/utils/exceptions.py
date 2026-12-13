"""
Application-level exceptions.

Routes and services raise these instead of manually building error
responses or calling flask.abort(). A single error handler (registered
in backend/core/__init__.py) turns any of these into the unified error
response shape (see backend/utils/responses.py), so every part of the
codebase produces consistent errors without repeating that logic.
"""


class AppError(Exception):
    """Base class for all application-raised errors."""

    status_code = 500
    message = "An unexpected error occurred."

    def __init__(self, message: str = None, status_code: int = None, errors: dict = None):
        resolved_message = message or self.message
        super().__init__(resolved_message)
        self.message = resolved_message
        if status_code is not None:
            self.status_code = status_code
        self.errors = errors  # optional dict of field-level details


class ValidationError(AppError):
    """Raised when request data fails validation. Maps to HTTP 400."""

    status_code = 400
    message = "Invalid request data."


class UnauthorizedError(AppError):
    """Raised when authentication is missing or invalid. Maps to HTTP 401."""

    status_code = 401
    message = "Authentication required."


class ForbiddenError(AppError):
    """Raised when an authenticated user lacks permission. Maps to HTTP 403."""

    status_code = 403
    message = "You do not have access to this resource."


class NotFoundError(AppError):
    """Raised when a requested resource does not exist. Maps to HTTP 404."""

    status_code = 404
    message = "The requested resource was not found."


class ServiceUnavailableError(AppError):
    """Raised when a dependent service (e.g. the ML model) isn't ready. Maps to HTTP 503."""

    status_code = 503
    message = "This service is temporarily unavailable."


class TooManyRequestsError(AppError):
    """Raised when a client exceeds a rate limit (e.g. repeated failed logins). Maps to HTTP 429."""

    status_code = 429
    message = "Too many requests. Please try again later."
