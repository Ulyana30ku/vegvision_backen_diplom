from typing import Optional

from app.repositories.greenhouse_repository import GreenhouseRepository
from app.schemas.greenhouse import GreenhouseCreate


class GreenhouseService:
    def __init__(self, repository: Optional[GreenhouseRepository] = None) -> None:
        self.repository = repository or GreenhouseRepository()

    def create_greenhouse(self, greenhouse: GreenhouseCreate):
        return self.repository.create(greenhouse)

    def get_greenhouses(self):
        return self.repository.list_all()
