from uuid import UUID

from fastapi import APIRouter

from app.schemas.sector import SectorCreate, SectorResponse
from app.services.sector_service import SectorService

router = APIRouter(prefix="/sectors", tags=["Sectors"])


@router.post("/", response_model=SectorResponse)
def create_sector(sector: SectorCreate):
    return SectorService.create_sector(sector)


@router.get("/", response_model=list[SectorResponse])
def get_sectors():
    return SectorService.get_sectors()


@router.get("/greenhouse/{greenhouse_id}", response_model=list[SectorResponse])
def get_sectors_by_greenhouse(greenhouse_id: UUID):
    return SectorService.get_sectors_by_greenhouse(str(greenhouse_id))


@router.delete("/{sector_id}")
def delete_sector(sector_id: UUID):
    return SectorService.delete_sector(str(sector_id))