"""
Activity log service.

Centralizes writes to `activity_logs` (section 22) so every part of the
backend records events the same way, through session_scope() (PHASE 3)
for a safe, committed write.
"""

from backend.models import ActivityLog
from backend.utils.db_helpers import session_scope


class ActivityLogService:
    @staticmethod
    def log(action: str, user_id: int = None, description: str = None, ip_address: str = None):
        with session_scope() as session:
            session.add(
                ActivityLog(
                    user_id=user_id,
                    action=action,
                    description=description,
                    ip_address=ip_address,
                )
            )

    @staticmethod
    def list_logs(page: int = 1, per_page: int = 20, user_id: int = None, action: str = None) -> dict:
        query = ActivityLog.query.order_by(ActivityLog.created_at.desc())
        if user_id is not None:
            query = query.filter(ActivityLog.user_id == user_id)
        if action:
            query = query.filter(ActivityLog.action == action)

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()
        return {"items": items, "page": page, "per_page": per_page, "total": total}
