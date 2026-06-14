from uuid import UUID

from fastapi import APIRouter, HTTPException

from src.schemas.image_asset import ImageAssetCreate, ImageAssetRead
from src.services.image_asset_service import ImageAssetService

router = APIRouter(prefix="/image-assets", tags=["Image Assets"])
service = ImageAssetService()


@router.post("/", response_model=ImageAssetRead)
def create_image_asset(asset: ImageAssetCreate):
    try:
        return service.create(asset)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[ImageAssetRead])
def get_image_assets(limit: int = 100, offset: int = 0):
    try:
        return service.get_all(limit, offset)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{id}", response_model=ImageAssetRead)
def get_image_asset(id: UUID):
    try:
        asset = service.get_by_id(id)
        if not asset:
            raise HTTPException(status_code=404, detail="Image asset not found")
        return asset
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/event/{event_id}", response_model=list[ImageAssetRead])
def get_image_assets_by_event(event_id: UUID):
    try:
        assets = service.get_by_event_id(event_id)
        if not assets:
            raise HTTPException(status_code=404, detail="Image assets for event not found")
        return assets
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))
