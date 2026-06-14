from typing import Optional, List
from uuid import UUID
from src.schemas.notification import NotificationCreate, NotificationUpdate, NotificationResponse
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

from src.db.supabase_client import supabase
from src.db.pg_client import execute, fetch_all, fetch_one, insert_row


class NotificationRepository:
    TABLE = "notifications"

    def create(self, notification: NotificationCreate) -> NotificationResponse:
        payload = notification if isinstance(notification, dict) else notification.model_dump(mode="json", exclude_unset=True)
        payload.setdefault("created_at", datetime.utcnow().isoformat())
        try:
            resp = supabase.table(self.TABLE).insert(payload).execute()
            if resp.data:
                logger.info("notification.created: job_id=%s type=%s status=%s",
                    payload.get("job_id"),
                    payload.get("type"),
                    payload.get("status"),
                )
                return NotificationResponse(**resp.data[0])
        except Exception as e:
            logger.warning("notification.create_fallback_to_postgres: %s", e)
            record = insert_row(self.TABLE, payload, json_columns={"payload"})
            return NotificationResponse(**record)
        raise RuntimeError("Failed to create notification")

    def exists(self, job_id: UUID, notification_type: str) -> bool:
        try:
            resp = supabase.table(self.TABLE).select("id").eq("job_id", str(job_id)).eq("notification_type", notification_type).limit(1).execute()
            return bool(resp.data)
        except Exception:
            row = fetch_one(
                f"SELECT id FROM {self.TABLE} WHERE job_id = %s AND notification_type = %s LIMIT 1",
                (str(job_id), notification_type),
            )
            return row is not None

    def get_by_id(self, notification_id: UUID) -> Optional[NotificationResponse]:
        resp = supabase.table(self.TABLE).select("*").eq("id", str(notification_id)).execute()
        return NotificationResponse(**resp.data[0]) if resp.data else None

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
        row = fetch_one(
            f"UPDATE {self.TABLE} SET {', '.join(f'{k} = %s' for k in update_data.keys())} WHERE id = %s RETURNING *",
            tuple(list(update_data.values()) + [str(notification_id)]),
        )
        if row:
            logger.info("notification.updated: notification_id=%s status=%s", notification_id, update_data.get("status"))
            return NotificationResponse(**row)
        return None

    def delete(self, notification_id: UUID):
        execute(f"DELETE FROM {self.TABLE} WHERE id = %s", (str(notification_id),))
        return {"deleted": True}