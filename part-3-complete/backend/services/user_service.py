"""
User management service (section 21, "Access Control").

Covers create/list/update/enable/disable - all the user-management
operations the Access Control page needs. Every route that calls this
service is admin-protected (see backend/routes/users.py).

Public self-registration is intentionally not offered: section 12 gives
user management to Admins only, so the only way to create a user is
through this service, called from an admin-protected route (or the
scripts/seed_admin.py bootstrap script for the very first admin).
"""

from backend.auth.password import hash_password
from backend.models import User
from backend.utils.db_helpers import session_scope
from backend.utils.exceptions import ValidationError
from backend.utils.validation import validate_email_format

ALLOWED_ROLES = ("admin", "analyst")
MIN_PASSWORD_LENGTH = 8


class UserService:
    @staticmethod
    def create_user(name: str, email: str, password: str, role: str) -> User:
        if role not in ALLOWED_ROLES:
            raise ValidationError(
                "Invalid role.",
                errors={"role": f"Must be one of: {', '.join(ALLOWED_ROLES)}."},
            )

        if not validate_email_format(email):
            raise ValidationError(
                "Invalid email format.",
                errors={"email": "Must be a valid email address."},
            )

        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                "Password too short.",
                errors={"password": f"Must be at least {MIN_PASSWORD_LENGTH} characters long."},
            )

        if User.query.filter_by(email=email).first() is not None:
            raise ValidationError(
                "Email already registered.",
                errors={"email": "This email is already in use."},
            )

        with session_scope() as session:
            user = User(name=name, email=email, password_hash=hash_password(password), role=role)
            session.add(user)

        return user

    @staticmethod
    def list_users(page: int = 1, per_page: int = 20) -> dict:
        query = User.query.order_by(User.created_at.desc())
        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        return {"items": items, "page": page, "per_page": per_page, "total": total}

    @staticmethod
    def get_user(user_id: int) -> User:
        from backend.core.extensions import db
        from backend.utils.exceptions import NotFoundError

        user = db.session.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

    @staticmethod
    def update_user(user_id: int, name: str = None, role: str = None) -> User:
        if role is not None and role not in ALLOWED_ROLES:
            raise ValidationError(
                "Invalid role.", errors={"role": f"Must be one of: {', '.join(ALLOWED_ROLES)}."}
            )

        with session_scope() as session:
            user = UserService.get_user(user_id)
            if name is not None:
                user.name = name
            if role is not None:
                user.role = role
            session.add(user)

        return user

    @staticmethod
    def set_active(user_id: int, is_active: bool) -> User:
        with session_scope() as session:
            user = UserService.get_user(user_id)
            user.is_active = is_active
            session.add(user)

        return user
