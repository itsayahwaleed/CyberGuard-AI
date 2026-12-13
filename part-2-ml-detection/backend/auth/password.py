"""
Password hashing/verification.

Uses werkzeug.security (already part of the locked Flask stack, no new
dependency needed). Passwords are never stored or logged in plaintext -
only the salted hash is persisted, in User.password_hash.
"""

from werkzeug.security import generate_password_hash, check_password_hash


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)
