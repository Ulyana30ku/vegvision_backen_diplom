from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID

from app.services.monitoring_event_service import MonitoringEventService
from app.services.image_asset_service import ImageAssetService
from app.services.job_queue_service import JobQueueService
from app.schemas.image_asset import ImageAssetCreate
from app.schemas.monitoring_event import MonitoringEventCreate
from app.schemas.job import JobCreate
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/edge", tags=["Edge Ingest"])

EDGE_MOCK_CAMERA_ID = UUID("9a2d00c2-a9f5-4f09-910b-82ffa65e38c8")
EDGE_MOCK_SECTOR_ID = UUID("0a6a0af0-1bd3-4751-a3e5-dbd633063a5e")


class EdgeIngestPayload(BaseModel):
    storage_path: str
    camera_id: str
    sector_id: Optional[str] = None
    event_id: str | None = None
    idempotency_key: str | None = None
    metadata: dict | None = None


@router.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
def ingest(payload: EdgeIngestPayload):
    try:
        monitoring_service = MonitoringEventService()
        image_service = ImageAssetService()
        job_service = JobQueueService()

        MAX_PENDING = 200
        if job_service.count_pending() > MAX_PENDING:
            raise HTTPException(status_code=503, detail="Central queue is busy")

        key = payload.idempotency_key
        if key:
            existing = job_service.repository.get_by_idempotency_key(key)
            if existing:
                logger.info("ingest.duplicate: idempotency_key=%s job_id=%s", key, existing.id)
                return {"status": "already_exists", "job_id": str(existing.id), "job_status": existing.status, "event_id": str(existing.event_id)}

        try:
            camera_id = UUID(payload.camera_id)
        except (ValueError, TypeError):
            logger.info("ingest.using_mock_camera: payload_camera_id=%s", payload.camera_id)
            camera_id = EDGE_MOCK_CAMERA_ID

        try:
            sector_id = UUID(payload.sector_id) if payload.sector_id else EDGE_MOCK_SECTOR_ID
        except (ValueError, TypeError):
            logger.info("ingest.using_mock_sector: payload_sector_id=%s", payload.sector_id)
            sector_id = EDGE_MOCK_SECTOR_ID

        event = monitoring_service.create(
            MonitoringEventCreate(
                camera_id=camera_id,
                sector_id=sector_id,
                event_type="edge_ingest",
                status="queued",
                confidence=None,
                detected_at=datetime.utcnow(),
                details={"storage_path": payload.storage_path, "metadata": payload.metadata or {}},
            )
        )

        logger.info("ingest.accepted: event_id=%s storage_path=%s", event.id, payload.storage_path)
        image_service.create(
            ImageAssetCreate(
                event_id=event.id,
                asset_type="raw_frame",
                storage_path=payload.storage_path,
                file_format=None,
                metadata=payload.metadata or {},
                captured_at=datetime.utcnow(),
            )
        )

        job = JobCreate(event_id=event.id, storage_path=payload.storage_path, payload=payload.metadata or {}, idempotency_key=key)
        created = job_service.create_or_get(job)
        logger.info("ingest.queued: job_id=%s event_id=%s idempotency_key=%s", created.id, event.id, key)

        return {"status": "accepted", "job_id": str(created.id), "event_id": str(event.id)}
    except Exception as e:
        logger.exception("ingest.error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))
