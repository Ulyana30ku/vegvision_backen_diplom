"""Standalone camera worker runner for continuous frame capture and ML task submission."""

import os

from app.core.config import settings
from app.integrations.mock_camera_provider import MockCameraProvider
from app.services.ml_task_dispatch_service import MLTaskDispatchService
from app.workers.camera_worker import CameraWorker


def main() -> None:
    """Run camera worker with mock provider and ML dispatcher."""
    provider = MockCameraProvider()

    ml_dispatcher = MLTaskDispatchService(ml_service_url=settings.ml_service_url)
    ml_dispatcher.start()

    camera_id = os.getenv("CAMERA_ID", "00000000-0000-0000-0000-000000000001")
    sector_id = os.getenv("SECTOR_ID", "00000000-0000-0000-0000-000000000001")

    worker = CameraWorker(
        camera_id=camera_id,
        sector_id=sector_id,
        frame_source=provider,
        ml_dispatcher=ml_dispatcher,
        interval_seconds=5,
    )

    try:
        worker.run()
    except KeyboardInterrupt:
        worker.stop()
        ml_dispatcher.stop()


if __name__ == "__main__":
    main()

