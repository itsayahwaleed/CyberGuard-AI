"""
Service layer.

Each domain gets its own `*_service.py` module here (`system_service.py`
done in PHASE 3; `auth_service.py`, `prediction_service.py`,
`alert_service.py`, `email_service.py`, `analytics_service.py` etc.
follow in later phases as each feature is built).

Convention followed throughout the project: routes stay thin - they
parse/validate the request (backend/utils/validation.py) and call a
service function; all business logic and database queries live in the
service layer, not in the route handlers. This keeps route modules easy
to read and keeps logic reusable/testable independent of Flask request
context.
"""
