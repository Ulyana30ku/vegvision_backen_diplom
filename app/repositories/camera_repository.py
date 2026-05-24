from app.db.supabase_client import supabase
from app.schemas.camera import CameraCreate


class CameraRepository:
    def create(self, camera: CameraCreate):
        response = supabase.table("cameras").insert(camera.model_dump()).execute()
        return response.data[0]
