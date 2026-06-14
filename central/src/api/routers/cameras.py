from fastapi import APIRouter, HTTPException

from src.schemas.camera import CameraCreate, CameraResponse
from src.services.camera_service import CameraService

router = APIRouter(prefix="/cameras", tags=["Cameras"])
service = CameraService()


@router.post("/", response_model=CameraResponse)
def create_camera(camera: CameraCreate):
    try:
        return service.create_camera(camera)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[CameraResponse])
def get_cameras():
    return service.get_cameras()