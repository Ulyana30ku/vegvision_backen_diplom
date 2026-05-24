from typing import Optional
from uuid import UUID

from app.db.supabase_client import supabase
from app.db.pg_client import insert_row
from app.schemas.image_asset import ImageAssetCreate, ImageAssetRead


class ImageAssetRepository:
    def create(self, asset: ImageAssetCreate) -> ImageAssetRead:
        """Create a new image asset."""
        payload = asset if isinstance(asset, dict) else asset.model_dump(mode="json")
        try:
            response = supabase.table("image_assets").insert(payload).execute()
            if response.data:
                return ImageAssetRead(**response.data[0])
        except Exception:
            inserted = insert_row("image_assets", payload, json_columns={"metadata"})
            return ImageAssetRead(**inserted)
        return None

    def get_by_id(self, id: UUID) -> Optional[ImageAssetRead]:
        """Get image asset by ID."""
        response = supabase.table("image_assets").select("*").eq("id", str(id)).execute()
        return ImageAssetRead(**response.data[0]) if response.data else None

    def get_by_event_id(self, event_id: UUID) -> list[ImageAssetRead]:
        """Get all image assets for a specific event."""
        response = supabase.table("image_assets").select("*").eq("event_id", str(event_id)).execute()
        return [ImageAssetRead(**item) for item in response.data] if response.data else []

    def get_all(self, limit: int = 100, offset: int = 0) -> list[ImageAssetRead]:
        """Get all image assets."""
        response = supabase.table("image_assets").select("*").range(offset, offset + limit - 1).execute()
        return [ImageAssetRead(**item) for item in response.data] if response.data else []
