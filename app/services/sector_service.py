from app.repositories.sector_repository import SectorRepository
from app.schemas.sector import SectorCreate


class SectorService:

    @staticmethod
    def create_sector(sector: SectorCreate):
        sector_data = sector.model_dump(mode="json")
        return SectorRepository.create_sector(sector_data)

    @staticmethod
    def get_sectors():
        return SectorRepository.get_sectors()

    @staticmethod
    def get_sectors_by_greenhouse(greenhouse_id: str):
        return SectorRepository.get_sectors_by_greenhouse(greenhouse_id)

    @staticmethod
    def delete_sector(sector_id: str):
        return SectorRepository.delete_sector(sector_id)