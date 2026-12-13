"""
Authentication & authorization package.

- password.py     : password hashing/verification (werkzeug.security)
- decorators.py    : role_required() for protecting routes by role
- jwt_callbacks.py : unified error responses for missing/invalid/expired/
                      revoked JWTs, and the token-revocation blocklist
"""
