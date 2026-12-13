"""
PHASE 4 tests: password hashing must be salted, verifiable, and never
store/reveal the plaintext password.
"""

from backend.auth.password import hash_password, verify_password


def test_hash_password_is_salted_and_differs_each_time():
    h1 = hash_password("SecretPass123")
    h2 = hash_password("SecretPass123")
    assert h1 != h2


def test_hash_password_does_not_contain_plaintext():
    h = hash_password("SecretPass123")
    assert "SecretPass123" not in h


def test_verify_password_accepts_correct_password():
    h = hash_password("SecretPass123")
    assert verify_password("SecretPass123", h) is True


def test_verify_password_rejects_wrong_password():
    h = hash_password("SecretPass123")
    assert verify_password("WrongPassword", h) is False
