import threading

from app.integrations.camera_provider import OpenCVCameraProvider
from app.integrations.mock_camera_provider import MockCameraProvider
from app.workers.camera_worker import CameraWorker
from app.services.ml_task_dispatch_service import MLTaskDispatchService


class StreamService:
    active_workers = {}
    ml_dispatcher: MLTaskDispatchService | None = None

    @classmethod
    def _ensure_dispatcher(cls, ml_service_url: str) -> MLTaskDispatchService:
        if cls.ml_dispatcher is None:
            cls.ml_dispatcher = MLTaskDispatchService(
                ml_service_url=ml_service_url,
                queue_maxsize=32,
                retry_limit=2,
                timeout_seconds=20,
            )
            cls.ml_dispatcher.start()
        return cls.ml_dispatcher

    @classmethod
    def start_stream(
        cls,
        camera_id: str,
        sector_id: str,
        stream_url: str,
        interval_seconds: int = 5,
        provider_type: str = "opencv",
        ml_service_url: str = "http://localhost:8001",
    ):
        if camera_id in cls.active_workers:
            return {"status": "already_running", "camera_id": camera_id}

        if provider_type == "mock":
            frame_source = MockCameraProvider()
        else:
            frame_source = OpenCVCameraProvider(stream_url=stream_url)

        ml_dispatcher = cls._ensure_dispatcher(ml_service_url=ml_service_url)

        worker = CameraWorker(
            camera_id=camera_id,
            sector_id=sector_id,
            frame_source=frame_source,
            ml_dispatcher=ml_dispatcher,
            interval_seconds=interval_seconds,
        )

        thread = threading.Thread(target=worker.run, daemon=True)
        thread.start()

        cls.active_workers[camera_id] = {
            "worker": worker,
            "thread": thread
        }

        return {"status": "started", "camera_id": camera_id}

    @classmethod
    def stop_stream(cls, camera_id: str):
        if camera_id not in cls.active_workers:
            return {"status": "not_running", "camera_id": camera_id}

        cls.active_workers[camera_id]["worker"].stop()
        del cls.active_workers[camera_id]

        return {"status": "stopped", "camera_id": camera_id}

    @classmethod
    def get_status(cls, camera_id: str):
        if camera_id in cls.active_workers:
            return {"camera_id": camera_id, "status": "running"}

        return {"camera_id": camera_id, "status": "stopped"}

    @classmethod
    def stop_all(cls):
        for camera_id in list(cls.active_workers.keys()):
            cls.stop_stream(camera_id)

        if cls.ml_dispatcher is not None:
            cls.ml_dispatcher.stop()
            cls.ml_dispatcher = None