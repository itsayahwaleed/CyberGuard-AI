"""
Authentication service.

Handles login (credential verification + JWT issuance), logout (token
revocation via the blocklist), and current-user lookup. All business
logic for /api/auth/* lives here - routes stay thin (PHASE 3 convention).
"""

from datetime import datetime, timedelta, timezone

from flask import current_app
from flask_jwt_extended import create_access_token

from backend.auth.password import verify_password
from backend.core.extensions import db
from backend.models import ActivityLog, User
from backend.services.activity_log_service import ActivityLogService
from backend.utils.exceptions import ForbiddenError, NotFoundError, TooManyRequestsError, UnauthorizedError


class AuthService:
    @staticmethod
    def _recent_failed_attempts(email: str, window_minutes: int) -> int:
        since = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
        return (
            ActivityLog.query.filter(
                ActivityLog.action == "login_failed",
                ActivityLog.description.like(f"Failed login attempt for {email}%"),
                ActivityLog.created_at >= since,
            ).count()
        )

    @staticmethod
    def authenticate(email: str, password: str, ip_address: str = None):
        """
        Verifies email/password and returns (user, access_token) on
        success. Raises UnauthorizedError for wrong credentials/unknown
        email, ForbiddenError for a correctly-authenticated but disabled
        account, TooManyRequestsError if this email has too many recent
        failed attempts (login lockout - section 28). All failure paths
        are recorded in activity_logs.
        """
        max_attempts = current_app.config.get("LOGIN_MAX_FAILED_ATTEMPTS", 5)
        window_minutes = current_app.config.get("LOGIN_LOCKOUT_WINDOW_MINUTES", 15)

        if AuthService._recent_failed_attempts(email, window_minutes) >= max_attempts:
            raise TooManyRequestsError(
                f"Too many failed login attempts for this account. "
                f"Try again in up to {window_minutes} minute(s)."
            )

        user = User.query.filter_by(email=email).first()

        if user is None or not verify_password(password, user.password_hash):
            ActivityLogService.log(
                action="login_failed",
                description=f"Failed login attempt for {email}",
                ip_address=ip_address,
            )
            raise UnauthorizedError("Invalid email or password.")

        if not user.is_active:
            ActivityLogService.log(
                action="login_failed",
                user_id=user.id,
                description="Login attempt on a disabled account.",
                ip_address=ip_address,
            )
            raise ForbiddenError("This account has been disabled.")

        token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})

        ActivityLogService.log(
            action="login_success",
            user_id=user.id,
            description="User logged in.",
            ip_address=ip_address,
        )

        return user, token

    @staticmethod
    def logout(jwt_payload: dict, user_id: str, ip_address: str = None):
        """Revokes the current access token by adding its jti to the blocklist."""
        jti = jwt_payload["jti"]
        current_app.config["JWT_BLOCKLIST"].add(jti)

        ActivityLogService.log(
            action="logout",
            user_id=int(user_id),
            description="User logged out.",
            ip_address=ip_address,
        )

    @staticmethod
    def get_current_user(user_id: str) -> User:
        user = db.session.get(User, int(user_id))
        if user is None:
            raise NotFoundError("User not found.")
        return user
