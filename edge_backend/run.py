import time
import threading
import logging
from datetime import datetime

from .camera_provider import CameraProviderFactory
from .storage.local_frame_store import LocalFrameStore
from .queue.local_queue import LocalQueue
from .sender import EdgeSender
from .integrations.edge_yolo_client import EdgeYOLOClient
from .config import edge_config

logging.basicConfig(level=edge_config.LOG_LEVEL)
logger = logging.getLogger(__name__)


def run_edge(central_url: str = None, interval: float = 2.0):
    """
    Run edge backend with camera provider fallback and YOLO filtering.
    
    Flow:
    1. Initialize camera provider (real stream or fallback to mock)
    2. Capture frame from camera
    3. Run YOLO on frame
    4. If YOLO detects something suspicious -> save locally + enqueue for central backend
    5. If YOLO doesn't detect -> skip (don't save, don't send)
    6. Sender periodically sends queued frames to central backend
    
    Fallback strategy:
    - Tries to use real RTSP stream (if EDGE_RTSP_URL is set)
    - If real stream fails and EDGE_USE_MOCK_ON_STREAM_FAILURE=true, falls back to mock provider
    - If EDGE_FORCE_MOCK=true, uses mock provider immediately
    """
    if central_url is None:
        central_url = edge_config.CENTRAL_URL
    
    # Initialize camera provider (real stream with mock fallback)
    logger.info("edge_backend.startup: central_url=%s use_mock_on_failure=%s force_mock=%s",
               central_url, edge_config.EDGE_USE_MOCK_ON_STREAM_FAILURE, edge_config.EDGE_FORCE_MOCK)
    
    try:
        provider = CameraProviderFactory.get_provider(
            rtsp_url=edge_config.EDGE_RTSP_URL,
            force_mock=edge_config.EDGE_FORCE_MOCK,
            force_image_mock=edge_config.EDGE_FORCE_IMAGE_MOCK,
            use_mock_on_failure=edge_config.EDGE_USE_MOCK_ON_STREAM_FAILURE,
            timeout=edge_config.EDGE_CAMERA_TIMEOUT
        )
    except Exception as e:
        logger.error("edge_backend.provider_init_failed: %s", e)
        raise
    
    store = LocalFrameStore(base_path=edge_config.EDGE_FRAMES_PATH)
    queue = LocalQueue(db_path=edge_config.EDGE_QUEUE_DB)
    sender = EdgeSender(central_url=central_url, queue=queue)
    
    yolo_client = None
    if edge_config.YOLO_ENABLED:
        try:
            yolo_client = EdgeYOLOClient(
                model_path=edge_config.YOLO_MODEL_PATH,
                confidence_threshold=edge_config.YOLO_CONFIDENCE_THRESHOLD
            )
            logger.info("edge_backend.yolo_initialized: enabled=true threshold=%.2f", 
                       edge_config.YOLO_CONFIDENCE_THRESHOLD)
        except Exception as e:
            logger.exception("edge_backend.yolo_init_failed: %s", e)
            yolo_client = None
    else:
        logger.info("edge_backend.yolo_disabled: EDGE_YOLO_ENABLED=false")

    t = threading.Thread(target=sender.start, daemon=True)
    t.start()

    frames_total = 0
    frames_suspicious = 0
    frames_skipped = 0
    
    try:
        while True:
            try:
                # 1. Capture frame
                frame = provider.read_frame()
                frames_total += 1
                
                # 2. Run YOLO filtering on edge (if enabled)
                if yolo_client is not None:
                    is_suspicious, yolo_meta = yolo_client.is_suspicious(frame)
                else:
                    # YOLO disabled: treat all frames as suspicious (backward compatibility)
                    is_suspicious = True
                    yolo_meta = {"reason": "yolo_disabled"}
                
                # 3. Decide: save and enqueue or skip
                if is_suspicious:
                    # Save locally + enqueue for central backend
                    path = store.save(frame)
                    queue.enqueue(
                        storage_path=path,
                        event_id=None,
                        payload={
                            "camera_id": "edge-mock",
                            "detected_at": datetime.utcnow().isoformat(),
                            "edge_yolo_meta": yolo_meta,  # attach YOLO metadata for reference
                        }
                    )
                    frames_suspicious += 1
                    logger.info("edge_backend.frame_suspicious: total=%d suspicious=%d yolo_detections=%d",
                               frames_total, frames_suspicious, yolo_meta.get("detections_count", 0))
                else:
                    # Skip: don't save, don't queue
                    frames_skipped += 1
                    logger.debug("edge_backend.frame_skipped: total=%d skipped=%d reason=yolo_negative",
                                frames_total, frames_skipped)
                
                # periodic cleanup of local frames (keep max 1000, TTL 7 days)
                if datetime.utcnow().minute % 10 == 0:
                    try:
                        store.cleanup()
                        logger.debug("edge_backend.cleanup_done")
                    except Exception as e:
                        logger.exception("edge_backend.cleanup_failed: %s", e)
                
            except Exception as e:
                logger.exception("edge_backend.frame_processing_error: %s", e)
            
            time.sleep(interval)
    
    except KeyboardInterrupt:
        logger.info("edge_backend.shutdown: total=%d suspicious=%d skipped=%d",
                   frames_total, frames_suspicious, frames_skipped)
        sender.stop()
        # Clean up provider resources
        if hasattr(provider, 'close'):
            try:
                provider.close()
            except Exception:
                pass


if __name__ == "__main__":
    run_edge(central_url="http://localhost:8000", interval=2.0)

