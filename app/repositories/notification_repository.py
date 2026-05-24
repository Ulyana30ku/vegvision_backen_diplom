from typing import Optional, List
from uuid import UUID
from app.schemas.notification import NotificationCreate, NotificationUpdate, NotificationResponse
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

from app.db.pg_client import execute, fetch_all, fetch_one, insert_row


class NotificationRepository:
    TABLE = "notifications"

    def create(self, notification: NotificationCreate) -> NotificationResponse:
        payload = notification if isinstance(notification, dict) else notification.model_dump(mode="json", exclude_unset=True)
        payload.setdefault("created_at", datetime.utcnow().isoformat())
        record = insert_row(self.TABLE, payload, json_columns={"payload"})
        logger.info(
            "notification.created: job_id=%s type=%s status=%s",
            payload.get("job_id"),
            payload.get("notification_type"),
            payload.get("status"),
        )
        return NotificationResponse(**record)

    def exists(self, job_id: UUID, notification_type: str) -> bool:
        row = fetch_one(
            f"SELECT id FROM {self.TABLE} WHERE job_id = %s AND notification_type = %s LIMIT 1",
            (str(job_id), notification_type),
        )
        return row is not None

    def get_by_id(self, notification_id: UUID) -> Optional[NotificationResponse]:
        row = fetch_one(f"SELECT * FROM {self.TABLE} WHERE id = %s", (str(notification_id),))
        return NotificationResponse(**row) if row else None

    def get_all(self, limit: int = 100, offset: int = 0) -> List[NotificationResponse]:
        rows = fetch_all(f"SELECT * FROM {self.TABLE} ORDER BY created_at DESC LIMIT %s OFFSET %s", (limit, offset))
        return [NotificationResponse(**item) for item in rows]

    def get_by_user(self, user_id: UUID) -> List[NotificationResponse]:
        rows = fetch_all(f"SELECT * FROM {self.TABLE} WHERE user_id = %s ORDER BY created_at DESC", (str(user_id),))
        return [NotificationResponse(**item) for item in rows]

    def get_by_event(self, event_id: UUID) -> List[NotificationResponse]:
        rows = fetch_all(f"SELECT * FROM {self.TABLE} WHERE event_id = %s ORDER BY created_at DESC", (str(event_id),))
        return [NotificationResponse(**item) for item in rows]

    def get_by_job(self, job_id: UUID) -> List[NotificationResponse]:
        rows = fetch_all(f"SELECT * FROM {self.TABLE} WHERE job_id = %s ORDER BY created_at DESC", (str(job_id),))
        return [NotificationResponse(**item) for item in rows]

    def update(self, notification_id: UUID, data: NotificationUpdate) -> Optional[NotificationResponse]:
        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            return self.get_by_id(notification_id)
        set_clause = ", ".join(f"{key} = %s" for key in update_data.keys())
        values = list(update_data.values()) + [str(notification_id)]
        row = fetch_one(
            f"UPDATE {self.TABLE} SET {set_clause} WHERE id = %s RETURNING *",
            tuple(values),
        )
        if row:
            logger.info("notification.updated: notification_id=%s status=%s", notification_id, update_data.get("status"))
            return NotificationResponse(**row)
        return None

    def delete(self, notification_id: UUID):
        execute(f"DELETE FROM {self.TABLE} WHERE id = %s", (str(notification_id),))
        return {"deleted": True}