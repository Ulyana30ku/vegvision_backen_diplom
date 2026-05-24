from typing import Optional

from app.repositories.camera_repository import CameraRepository
from app.schemas.camera import CameraCreate


class CameraService:
    def __init__(self, repository: Optional[CameraRepository] = None) -> None:
        self.repository = repository or CameraRepository()

    def create_camera(self, camera: CameraCreate):
        return self.repository.create(camera)
