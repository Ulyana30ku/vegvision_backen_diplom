from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, UTC
from pathlib import Path
from uuid import UUID
import base64
import binascii

from src.services.monitoring_event_service import MonitoringEventService
from src.services.image_asset_service import ImageAssetService
from src.services.job_queue_service import JobQueueService
from src.services.frame_storage_service import FrameStorageService
from src.schemas.image_asset import ImageAssetCreate
from src.schemas.monitoring_event import MonitoringEventCreate
from src.schemas.job import JobCreate
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/edge", tags=["Edge Ingest"])
router_v1 = APIRouter(prefix="/api/v1/edge", tags=["Edge Ingest"])

EDGE_MOCK_CAMERA_ID = UUID("9a2d00c2-a9f5-4f09-910b-82ffa65e38c8")
EDGE_MOCK_SECTOR_ID = UUID("0a6a0af0-1bd3-4751-a3e5-dbd633063a5e")


class EdgeIngestPayload(BaseModel):
    storage_path: Optional[str] = None
    camera_id: str
    sector_id: Optional[str] = None
    event_id: str | None = None
    idempotency_key: str | None = None
    metadata: dict | None = None
    image_base64: Optional[str] = Field(None, description="Optional base64 image for central-only ingest")
    filename: Optional[str] = None


def _safe_filename(value: str | None) -> str | None:
    if not value:
        return None
    name = Path(value.strip()).name
    return name or None


def _decode_image_base64(value: str) -> bytes:
    try:
        if "," in value:
            value = value.split(",", 1)[1]
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid image_base64 payload") from exc


def _ingest(payload: EdgeIngestPayload):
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

        storage_path = payload.storage_path
        metadata = payload.metadata or {}
        frame_storage = FrameStorageService()
        if payload.image_base64:
            image_bytes = _decode_image_base64(payload.image_base64)
            if not image_bytes:
                raise HTTPException(status_code=400, detail="image_base64 is empty")
            storage_path = frame_storage.upload_bytes(
                camera_id=camera_id,
                image_bytes=image_bytes,
                asset_type="raw",
                filename=_safe_filename(payload.filename),
            )
            metadata = {
                **metadata,
                "ingest_image_source": "base64",
                "supabase_bucket": FrameStorageService.BUCKET_NAME,
                "supabase_storage_path": storage_path,
            }
        elif not storage_path:
            raise HTTPException(status_code=400, detail="storage_path or image_base64 is required")

        event = monitoring_service.create(
            MonitoringEventCreate(
                camera_id=camera_id,
                sector_id=sector_id,
                event_type="edge_ingest",
                status="queued",
                confidence=None,
                detected_at=datetime.now(UTC),
                details={"storage_path": storage_path, "metadata": metadata},
            )
        )

        logger.info("ingest.accepted: event_id=%s storage_path=%s", event.id, storage_path)
        image_service.create(
            ImageAssetCreate(
                event_id=event.id,
                asset_type="raw_frame",
                storage_path=storage_path,
                file_format=None,
                metadata=metadata,
                captured_at=datetime.now(UTC),
            )
        )

        job = JobCreate(event_id=event.id, storage_path=storage_path, payload=metadata, idempotency_key=key)
        created = job_service.create_or_get(job)
        logger.info("ingest.queued: job_id=%s event_id=%s idempotency_key=%s", created.id, event.id, key)

        return {"status": "accepted", "job_id": str(created.id), "event_id": str(event.id)}
    except Exception as e:
        logger.exception("ingest.error: %s", str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
def ingest(payload: EdgeIngestPayload):
    return _ingest(payload)


@router_v1.post("/ingest", status_code=status.HTTP_202_ACCEPTED)
def ingest_v1(payload: EdgeIngestPayload):
    return _ingest(payload)
