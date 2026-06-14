from typing import Optional
from uuid import UUID

from src.repositories.image_asset_repository import ImageAssetRepository
from src.schemas.image_asset import ImageAssetCreate, ImageAssetRead


class ImageAssetService:
    def __init__(self, repository: Optional[ImageAssetRepository] = None) -> None:
        self.repository = repository or ImageAssetRepository()

    def create(self, asset: ImageAssetCreate) -> ImageAssetRead:
        return self.repository.create(asset)

    def get_by_id(self, id: UUID) -> Optional[ImageAssetRead]:
        return self.repository.get_by_id(id)

    def get_by_event_id(self, event_id: UUID) -> list[ImageAssetRead]:
        return self.repository.get_by_event_id(event_id)

    def get_all(self, limit: int = 100, offset: int = 0) -> list[ImageAssetRead]:
        return self.repository.get_all(limit, offset)
