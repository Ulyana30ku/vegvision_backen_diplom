from fastapi import APIRouter

from app.services.stream_service import StreamService

router = APIRouter(prefix="/streams", tags=["Streams"])


@router.post("/{camera_id}/start")
def start_stream(
    camera_id: str,
    sector_id: str,
    stream_url: str,
    interval_seconds: int = 5,
    provider_type: str = "opencv",
    ml_service_url: str = "http://localhost:8001",
):
    return StreamService.start_stream(
        camera_id=camera_id,
        sector_id=sector_id,
        stream_url=stream_url,
        interval_seconds=interval_seconds,
        provider_type=provider_type,
        ml_service_url=ml_service_url,
    )


@router.post("/{camera_id}/stop")
def stop_stream(camera_id: str):
    return StreamService.stop_stream(camera_id)


@router.get("/{camera_id}/status")
def get_stream_status(camera_id: str):
    return StreamService.get_status(camera_id)