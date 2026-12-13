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


def serialize_detection(detection) -> dict:
    return {
        "id": detection.id,
        "prediction": detection.prediction,
        "attack_type": detection.attack_type,
        "confidence": detection.confidence,
        "source_ip": detection.source_ip,
        "destination_ip": detection.destination_ip,
        "source_port": detection.source_port,
        "destination_port": detection.destination_port,
        "protocol": detection.protocol,
        "timestamp": detection.timestamp.isoformat() if detection.timestamp else None,
        "created_at": detection.created_at.isoformat() if detection.created_at else None,
    }


def serialize_alert(alert) -> dict:
    if alert is None:
        return None
    return {
        "id": alert.id,
        "detection_id": alert.detection_id,
        "severity": alert.severity,
        "title": alert.title,
        "description": alert.description,
        "status": alert.status,
        "created_at": alert.created_at.isoformat() if alert.created_at else None,
        "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
    }


def serialize_detection_with_alert(detection) -> dict:
    data = serialize_detection(detection)
    data["alert"] = serialize_alert(detection.alert)
    return data


def serialize_activity_log(log) -> dict:
    return {
        "id": log.id,
        "user_id": log.user_id,
        "action": log.action,
        "description": log.description,
        "ip_address": log.ip_address,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }
