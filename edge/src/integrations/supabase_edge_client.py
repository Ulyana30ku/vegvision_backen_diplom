from __future__ import annotations

import os
from datetime import datetime, UTC
from pathlib import Path
from uuid import UUID, uuid4

from supabase import create_client


EDGE_MOCK_CAMERA_ID = UUID("9a2d00c2-a9f5-4f09-910b-82ffa65e38c8")
EDGE_MOCK_SECTOR_ID = UUID("0a6a0af0-1bd3-4751-a3e5-dbd633063a5e")


class SupabaseEdgeClientError(RuntimeError):
    pass


class SupabaseEdgeClient:
    BUCKET_NAME = "vegvision-images"

    def __init__(self) -> None:
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        if not self.supabase_url or not self.supabase_key:
            raise SupabaseEdgeClientError("SUPABASE_URL and SUPABASE_KEY are required for EDGE_DIRECT_SUPABASE=true")
        self.client = create_client(self.supabase_url, self.supabase_key)

    def _parse_uuid(self, value: str | None, fallback: UUID) -> UUID:
        if not value:
            return fallback
        try:
            return UUID(str(value))
        except (ValueError, TypeError):
            return fallback

    def _storage_path(self, camera_id: UUID, filename: str) -> str:
        date_part = datetime.now(UTC).strftime("%Y-%m-%d")
        return f"raw/{camera_id}/{date_part}/{filename}"

    def ingest_local_item(self, item: dict) -> dict:

        pending_jobs = self.client.table("job_queue").select("id", count="exact").eq("status", "pending").execute()
        pending_count = getattr(pending_jobs, "count", len(pending_jobs.data or []))
        MAX_PENDING_JOBS = int(os.getenv("MAX_PENDING_JOBS", "10"))
        if pending_count >= MAX_PENDING_JOBS:
            logger.warning("supabase_edge_client.job_limit_reached: pending=%s max=%s", pending_count, MAX_PENDING_JOBS)
            raise SupabaseEdgeClientError(f"Pending job limit reached: {pending_count}/{MAX_PENDING_JOBS}")

        local_path = item.get("storage_path")
        if not local_path or not Path(local_path).exists():
            raise SupabaseEdgeClientError(f"Local image file not found: {local_path}")

        camera_id = self._parse_uuid(item.get("payload", {}).get("camera_id"), EDGE_MOCK_CAMERA_ID)
        sector_id = self._parse_uuid(item.get("payload", {}).get("sector_id"), EDGE_MOCK_SECTOR_ID)
        metadata = item.get("payload", {}) or {}
        filename = Path(local_path).name
        image_bytes = Path(local_path).read_bytes()
        storage_path = self._storage_path(camera_id, filename)

        uploaded = self.client.storage.from_(self.BUCKET_NAME).upload(
            storage_path,
            image_bytes,
            file_options={"content-type": "image/jpeg", "upsert": "true"},
        )

        event = self.client.table("monitoring_events").insert({
            "camera_id": str(camera_id),
            "sector_id": str(sector_id),
            "event_type": "edge_ingest",
            "status": "queued",
            "confidence": None,
            "detected_at": datetime.now(UTC).isoformat(),
            "details": {
                "storage_path": storage_path,
                "metadata": metadata,
                "source": "edge_direct_supabase",
            },
        }).execute()
        if not event.data:
            raise SupabaseEdgeClientError("Failed to create monitoring_events row")
        event_row = event.data[0]
        event_id = event_row["id"]

        asset = self.client.table("image_assets").insert({
            "event_id": event_id,
            "asset_type": "raw_frame",
            "storage_path": storage_path,
            "file_format": "jpg",
            "captured_at": datetime.now(UTC).isoformat(),
            "metadata": {
                **metadata,
                "ingest_image_source": "edge_direct_supabase",
                "supabase_bucket": self.BUCKET_NAME,
                "supabase_storage_path": storage_path,
            },
        }).execute()
        if not asset.data:
            raise SupabaseEdgeClientError("Failed to create image_assets row")

        job = self.client.table("job_queue").insert({
            "event_id": event_id,
            "status": "pending",
            "storage_path": storage_path,
            "payload": {
                **metadata,
                "ingest_image_source": "edge_direct_supabase",
                "supabase_bucket": self.BUCKET_NAME,
                "supabase_storage_path": storage_path,
            },
            "idempotency_key": f"edge-direct-{uuid4()}",
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        }).execute()
        if not job.data:
            raise SupabaseEdgeClientError("Failed to create job_queue row")

        return {
            "event_id": event_id,
            "job_id": job.data[0]["id"],
            "storage_path": storage_path,
            "uploaded": bool(uploaded),
        }
