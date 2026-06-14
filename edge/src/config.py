import os

from dotenv import load_dotenv


load_dotenv()


class EdgeConfig:


    YOLO_ENABLED = os.getenv("EDGE_YOLO_ENABLED", "true").lower() == "true"
    YOLO_MODEL_PATH = os.getenv("EDGE_YOLO_MODEL_PATH", "yolov5s.pt")
    YOLO_CONFIDENCE_THRESHOLD = float(os.getenv("EDGE_YOLO_CONFIDENCE_THRESHOLD", "0.5"))

    YOLO_FALLBACK_STRATEGY = os.getenv("EDGE_YOLO_FALLBACK_STRATEGY", "conservative")

    YOLO_TIMEOUT_SECONDS = int(os.getenv("EDGE_YOLO_TIMEOUT_SECONDS", "5"))

    EDGE_FORCE_MOCK = os.getenv("EDGE_FORCE_MOCK", "false").lower() == "true"
    EDGE_FORCE_IMAGE_MOCK = os.getenv("EDGE_FORCE_IMAGE_MOCK", "false").lower() == "true"
    EDGE_USE_MOCK_ON_STREAM_FAILURE = os.getenv("EDGE_USE_MOCK_ON_STREAM_FAILURE", "true").lower() == "true"
    EDGE_RTSP_URL = os.getenv("EDGE_RTSP_URL", None)
    EDGE_VIDEO_PATH = os.getenv("EDGE_VIDEO_PATH", None)
    EDGE_IMAGE_MOCK_DIR = os.getenv("EDGE_IMAGE_MOCK_DIR", "/Users/ulyanakukovskaya/Desktop/vegvision/video")
    EDGE_IMAGE_MOCK_SHUFFLE = os.getenv("EDGE_IMAGE_MOCK_SHUFFLE", "true").lower() == "true"
    EDGE_CAMERA_TIMEOUT = int(os.getenv("EDGE_CAMERA_TIMEOUT", "10"))

    EDGE_INTERVAL = float(os.getenv("EDGE_INTERVAL", "60"))

    CENTRAL_URL = os.getenv("CENTRAL_URL", "http://localhost:8000")

    EDGE_STORAGE_PATH = os.getenv("EDGE_STORAGE_PATH", "edge_storage")
    EDGE_QUEUE_DB = os.getenv("EDGE_QUEUE_DB", f"{EDGE_STORAGE_PATH}/local_queue.db")
    EDGE_FRAMES_PATH = os.getenv("EDGE_FRAMES_PATH", f"{EDGE_STORAGE_PATH}/frames")

    LOG_LEVEL = os.getenv("EDGE_LOG_LEVEL", "INFO")


edge_config = EdgeConfig()
