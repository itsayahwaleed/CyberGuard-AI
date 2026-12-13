"""
JWT callbacks: makes every missing/invalid/expired/revoked-token case
return the same unified error response shape as the rest of the API
(PHASE 3's error_response), instead of Flask-JWT-Extended's own default
JSON format.

Also implements logout via an in-memory token blocklist: on logout, the
token's `jti` (JWT ID) is added to `app.config["JWT_BLOCKLIST"]`, and
`token_in_blocklist_loader` rejects any further request using that same
token. This is deliberately in-memory (no new database table) since JWTs
are short-lived (JWT_ACCESS_TOKEN_EXPIRES_MINUTES) and the project runs
as a single Flask process - documented limitation: the blocklist resets
on restart. If persistent, multi-process revocation is ever needed, a
`revoked_tokens` table would be the natural upgrade (not implemented
now - would be a schema change requiring approval).
"""

from backend.utils.responses import error_response


def register_jwt_callbacks(app, jwt):
    app.config.setdefault("JWT_BLOCKLIST", set())

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        return jwt_payload["jti"] in app.config["JWT_BLOCKLIST"]

    @jwt.unauthorized_loader
    def handle_missing_token(reason):
        return error_response("Authentication token is missing.", 401)

    @jwt.invalid_token_loader
    def handle_invalid_token(reason):
        return error_response("Authentication token is invalid.", 401)

    @jwt.expired_token_loader
    def handle_expired_token(jwt_header, jwt_payload):
        return error_response("Authentication token has expired.", 401)

    @jwt.revoked_token_loader
    def handle_revoked_token(jwt_header, jwt_payload):
        return error_response("Authentication token has been revoked.", 401)
