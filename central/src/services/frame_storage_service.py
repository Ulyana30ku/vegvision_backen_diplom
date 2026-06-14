from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import UUID

import cv2

from src.db.supabase_client import supabase
import logging

logger = logging.getLogger(__name__)


class FrameStorageService:
    BUCKET_NAME = "vegvision-images"

    def _encode_frame(self, frame) -> bytes:
        ok, buffer = cv2.imencode(".jpg", frame)
        if not ok:
            raise RuntimeError("Failed to encode frame for upload")
        return buffer.tobytes()

    def _content_type(self, filename: str) -> str:
        suffix = Path(filename).suffix.lower()
        if suffix == ".png":
            return "image/png"
        if suffix == ".webp":
            return "image/webp"
        return "image/jpeg"

    def _build_storage_path(
        self,
        camera_id: UUID,
        captured_at: datetime,
        filename: str,
        asset_type: str = "raw",
        event_id: Optional[UUID] = None,
    ) -> str:
        if asset_type == "raw":
            date_part = captured_at.strftime("%Y-%m-%d")
            return f"raw/{camera_id}/{date_part}/{filename}"

        if asset_type == "mask":
            if event_id is None:
                raise ValueError("event_id is required for mask assets")
            return f"masks/{event_id}/{filename}"

        if asset_type == "visualization":
            if event_id is None:
                raise ValueError("event_id is required for visualization assets")
            return f"visualizations/{event_id}/{filename}"

        return f"{asset_type}/{camera_id}/{filename}"

    def _upload_bytes(
        self,
        storage_path: str,
        image_bytes: bytes,
        filename: str,
    ) -> None:
        try:
            supabase.storage.from_(self.BUCKET_NAME).upload(
                storage_path,
                image_bytes,
                file_options={
                    "content-type": self._content_type(filename),
                    "upsert": "true",
                },
            )
        except Exception as exc:
            error_msg = str(exc)
            if "409" in error_msg or "already exists" in error_msg.lower() or "Duplicate" in error_msg:
                logger.info("frame_storage.already_exists: path=%s", storage_path)
                return
            raise

    def upload_bytes(
        self,
        camera_id: UUID,
        image_bytes: bytes,
        *,
        asset_type: str = "raw",
        event_id: Optional[UUID] = None,
        filename: Optional[str] = None,
    ) -> str:
        captured_at = datetime.utcnow()
        file_name = filename or f"{captured_at.strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        storage_path = self._build_storage_path(
            camera_id=camera_id,
            captured_at=captured_at,
            filename=file_name,
            asset_type=asset_type,
            event_id=event_id,
        )
        self._upload_bytes(storage_path, image_bytes, file_name)
        return storage_path

    def save_frame(
        self,
        camera_id: UUID,
        frame,
        *,
        asset_type: str = "raw",
        event_id: Optional[UUID] = None,
    ) -> str:
        captured_at = datetime.utcnow()
        file_name = f"{captured_at.strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        storage_path = self._build_storage_path(
            camera_id=camera_id,
            captured_at=captured_at,
            filename=file_name,
            asset_type=asset_type,
            event_id=event_id,
        )

        image_bytes = self._encode_frame(frame)
        self._upload_bytes(storage_path, image_bytes, file_name)

        return storage_path
