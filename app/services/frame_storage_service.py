from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

import cv2

from app.db.supabase_client import supabase


class FrameStorageService:
    BUCKET_NAME = "vegvision-images"

    def _encode_frame(self, frame) -> bytes:
        ok, buffer = cv2.imencode(".jpg", frame)
        if not ok:
            raise RuntimeError("Failed to encode frame for upload")
        return buffer.tobytes()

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
        supabase.storage.from_(self.BUCKET_NAME).upload(
            storage_path,
            image_bytes,
            file_options={"content-type": "image/jpeg", "upsert": "false"},
        )

        return storage_path
