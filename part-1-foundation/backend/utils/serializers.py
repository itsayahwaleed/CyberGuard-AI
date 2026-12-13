"""
Response serialization helpers.

Keeps a single definition of "what a User looks like in an API response"
so password_hash (or anything else sensitive) can never accidentally
leak from more than one place.
"""


def serialize_user(user) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


# NOTE (Phase 1 scope): serialize_detection / serialize_alert /
# serialize_detection_with_alert are introduced in a later phase once the
# Detection and Alert models (and the ML pipeline that populates them)
# are added.


def serialize_activity_log(log) -> dict:
    return {
        "id": log.id,
        "user_id": log.user_id,
        "action": log.action,
        "description": log.description,
        "ip_address": log.ip_address,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }
