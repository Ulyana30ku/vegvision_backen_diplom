from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from app.repositories.notification_repository import NotificationRepository
from app.schemas.notification import NotificationCreate, NotificationUpdate, NotificationResponse
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, repository: Optional[NotificationRepository] = None):
        self.repository = repository or NotificationRepository()

    def send_notification_once(self, job_id: UUID, event_id: Optional[UUID], notification_type: str, payload: dict) -> dict:
        if self.repository.exists(job_id, notification_type):
            logger.info("notification.skipped.already_sent: job_id=%s type=%s", job_id, notification_type)
            return {"status": "skipped"}

        try:
            logger.info("notification.send: job_id=%s type=%s payload_keys=%s", job_id, notification_type, list(payload.keys()))
            record = {
                "job_id": str(job_id),
                "event_id": str(event_id) if event_id else None,
                "notification_type": notification_type,
                "status": "sent",
                "payload": payload,
                "sent_at": datetime.utcnow().isoformat(),
            }
            created = self.repository.create(record)
            return {"status": "sent", "record": created}
        except Exception as e:
            logger.exception("notification.failed: job_id=%s type=%s error=%s", job_id, notification_type, e)
            rec = {
                "job_id": str(job_id),
                "event_id": str(event_id) if event_id else None,
                "notification_type": notification_type,
                "status": "failed",
                "payload": payload,
                "sent_at": None,
                "delivery_error": str(e),
            }
            self.repository.create(rec)
            return {"status": "failed"}

    def create_notification(self, notification_data: dict):
        return self.repository.create(notification_data)

    @staticmethod
    def build_analysis_payload(
        event_id: UUID | None = None,
        analysis_result_id: UUID | None = None,
        final_diagnosis: str | None = None,
        confidence: float | None = None,
        damaged_area_percent: float | None = None,
        result_label: str | None = None,
        result_text: str | None = None,
        models_summary: List[Dict[str, Any]] | None = None,
    ) -> Dict[str, Any]:
        """Build a backward-compatible notification payload containing an analysis summary.

        Returns a plain dict so existing worker/orchestrator logic can continue
        to pass the payload through unchanged.
        """
        payload: Dict[str, Any] = {}
        if event_id:
            payload["event_id"] = str(event_id)
        if analysis_result_id:
            payload["analysis_result_id"] = str(analysis_result_id)
        if final_diagnosis is not None:
            payload["final_diagnosis"] = final_diagnosis
        if confidence is not None:
            payload["confidence"] = float(confidence)
        if damaged_area_percent is not None:
            payload["damaged_area_percent"] = float(damaged_area_percent)
        if result_label is not None:
            payload["result_label"] = result_label
        if result_text is not None:
            payload["result_text"] = result_text
        if models_summary is not None:
            payload["models_summary"] = models_summary
        return payload

    def send_analysis_notification_once(self, job_id: UUID, event_id: Optional[UUID], notification_type: str, *, analysis_payload: Dict[str, Any]):
        """Convenience wrapper to send analysis summary notifications.

        Keeps compatibility with existing send_notification_once signature.
        """
        return self.send_notification_once(job_id, event_id, notification_type, analysis_payload)

    def get_by_job(self, job_id: UUID):
        return self.repository.get_by_job(job_id)

    def update(self, notification_id: UUID, data: dict):
        return self.repository.update(notification_id, data)

    @staticmethod
    def create_notification_static(notification: NotificationCreate) -> NotificationResponse:
        service = NotificationService()
        return service.repository.create(notification)

    @staticmethod
    def get_notifications(limit: int = 100, offset: int = 0) -> list[NotificationResponse]:
        service = NotificationService()
        return service.repository.get_all(limit, offset)

    @staticmethod
    def get_notifications_by_user(user_id: UUID) -> list[NotificationResponse]:
        service = NotificationService()
        return service.repository.get_by_user(user_id)

    @staticmethod
    def get_notifications_by_event(event_id: UUID) -> list[NotificationResponse]:
        service = NotificationService()
        return service.repository.get_by_event(event_id)

    @staticmethod
    def update_notification(notification_id: UUID, data: NotificationUpdate) -> Optional[NotificationResponse]:
        service = NotificationService()
        return service.repository.update(notification_id, data)

    @staticmethod
    def delete_notification(notification_id: UUID):
        service = NotificationService()
        return service.repository.delete(notification_id)