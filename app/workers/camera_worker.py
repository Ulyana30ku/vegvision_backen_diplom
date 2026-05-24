import logging
import time
from datetime import datetime
from uuid import UUID

from app.integrations.camera_provider import FrameSource
from app.schemas.image_asset import ImageAssetCreate
from app.schemas.monitoring_event import MonitoringEventCreate
from app.services.frame_storage_service import FrameStorageService
from app.services.image_asset_service import ImageAssetService
from app.services.ml_task_dispatch_service import MLTask, MLTaskDispatchService
from app.services.monitoring_event_service import MonitoringEventService

logger = logging.getLogger(__name__)


class CameraWorker:
    def __init__(
        self,
        camera_id: str,
        sector_id: str,
        frame_source: FrameSource,
        ml_dispatcher: MLTaskDispatchService,
        interval_seconds: int = 5,
    ):
        self.camera_id = UUID(camera_id)
        self.sector_id = UUID(sector_id)
        self.frame_source = frame_source
        self.ml_dispatcher = ml_dispatcher
        self.interval_seconds = interval_seconds
        self.is_running = False
        self.monitoring_service = MonitoringEventService()
        self.image_asset_service = ImageAssetService()
        self.storage_service = FrameStorageService()
        self.skipped_frames = 0

    def _process_sample(self) -> None:
        frame = self.frame_source.read_frame(timeout_seconds=2.0)
        storage_path = self.storage_service.save_frame(self.camera_id, frame, asset_type="raw")

        event = self.monitoring_service.create(
            MonitoringEventCreate(
                camera_id=self.camera_id,
                sector_id=self.sector_id,
                event_type="detection",
                status="queued",
                confidence=None,
                detected_at=datetime.utcnow(),
                details={"storage_path": storage_path},
            )
        )

        self.image_asset_service.create(
            ImageAssetCreate(
                event_id=event.id,
                asset_type="raw_frame",
                storage_path=storage_path,
                file_format="jpg",
                metadata={"camera_id": str(self.camera_id)},
                captured_at=datetime.utcnow(),
            )
        )

        submitted = self.ml_dispatcher.submit_task(
            MLTask(
                event_id=event.id,
                image_path=storage_path,
            )
        )

        if not submitted:
            self.skipped_frames += 1
            logger.warning("Skipping frame: ML queue full for camera_id=%s", self.camera_id)

    def run(self):
        self.is_running = True
        next_capture_at = time.monotonic()

        while self.is_running:
            now = time.monotonic()
            if now < next_capture_at:
                time.sleep(min(next_capture_at - now, 0.5))
                continue

            try:
                self._process_sample()
            except Exception as e:
                logger.exception("Error in camera worker: %s", e)

            next_capture_at = time.monotonic() + self.interval_seconds

        self.frame_source.close()

    def stop(self):
        self.is_running = False