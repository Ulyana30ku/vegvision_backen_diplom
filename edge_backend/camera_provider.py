"""
Camera provider factory for edge backend.
Handles fallback from real stream to image-sequence mock or the legacy mock provider.
"""

import logging
import random
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from .config import edge_config

logger = logging.getLogger(__name__)


class CameraProviderFactory:
    """
    Factory for selecting appropriate camera provider.
    
    Strategy:
    1. If EDGE_FORCE_IMAGE_MOCK=true → use ImageSequenceMockProvider directly
    2. If EDGE_FORCE_MOCK=true → use legacy mock provider directly
    3. If EDGE_RTSP_URL set → try real RTSP stream
    4. If real stream fails and EDGE_USE_MOCK_ON_STREAM_FAILURE=true → fallback to image-sequence mock, then legacy mock
    5. Otherwise → use image-sequence mock if available, else legacy mock
    """

    @staticmethod
    def get_provider(rtsp_url: Optional[str] = None, force_mock: bool = False,
                     force_image_mock: bool = False, use_mock_on_failure: bool = True, timeout: int = 10):
        """
        Get appropriate camera provider with fallback logic.
        
        Args:
            rtsp_url: RTSP stream URL (None = no real stream configured)
            force_mock: Force mock provider regardless of settings
            use_mock_on_failure: If True, fallback to mock on real stream failure
            timeout: Timeout for real stream initialization (seconds)
            
        Returns:
            Camera provider instance (real or mock)
        """
        
        # Force mock mode
        if force_image_mock:
            logger.info("camera_provider.forced_image_mock: EDGE_FORCE_IMAGE_MOCK=true")
            return _get_image_sequence_or_mock_provider()

        if force_mock:
            logger.info("camera_provider.forced_mock: EDGE_FORCE_MOCK=true")
            return _get_mock_provider()
        
        # Try real stream if configured
        if rtsp_url:
            logger.info("camera_provider.real_stream_init: url=%s timeout=%d", rtsp_url, timeout)
            provider = _try_real_stream(rtsp_url, timeout)
            if provider is not None:
                logger.info("camera_provider.real_stream_ok: using real RTSP stream")
                return provider
            
            # Real stream failed
            if use_mock_on_failure:
                logger.warning("camera_provider.real_stream_failed: fallback to image mock/provider enabled")
                return _get_image_sequence_or_mock_provider()
            else:
                logger.error("camera_provider.real_stream_failed: fallback disabled, raising error")
                raise RuntimeError(f"Failed to initialize real RTSP stream: {rtsp_url}")
        
        # No real stream configured, use image-sequence mock if available, otherwise legacy mock
        logger.info("camera_provider.no_real_stream: EDGE_RTSP_URL not set, using image mock/provider")
        return _get_image_sequence_or_mock_provider()


def _try_real_stream(rtsp_url: str, timeout: int = 10):
    """
    Try to initialize real RTSP stream provider.
    Returns None if failed (instead of raising exception).
    """
    try:
        import cv2
        
        logger.debug("camera_provider.rtsp_init_attempt: url=%s", rtsp_url)
        
        # Try to open stream with timeout
        cap = cv2.VideoCapture(rtsp_url)
        
        # Check if stream is open
        if not cap.isOpened():
            logger.warning("camera_provider.rtsp_open_failed: stream not open")
            return None
        
        # Try to read one frame to verify stream works
        ret, frame = cap.retrieve()
        if not ret or frame is None:
            logger.warning("camera_provider.rtsp_read_failed: cannot read frame from stream")
            cap.release()
            return None
        
        # Stream OK, return OpenCV-based provider
        logger.info("camera_provider.rtsp_verified: stream is readable")
        return OpenCVCameraProvider(rtsp_url)
        
    except ImportError:
        logger.warning("camera_provider.opencv_import_failed: cv2 not available, fallback to mock")
        return None
    except Exception as e:
        logger.warning("camera_provider.rtsp_init_error: error=%s, fallback to mock", e)
        return None


def _get_mock_provider():
    """Get mock camera provider."""
    try:
        from app.integrations.mock_camera_provider import MockCameraProvider
        logger.info("camera_provider.selected: legacy_mock_provider")
        return MockCameraProvider()
    except ImportError as e:
        logger.error("camera_provider.mock_import_failed: %s", e)
        raise


def _get_image_sequence_or_mock_provider():
    try:
        provider = ImageSequenceMockProvider(
            image_dir=edge_config.EDGE_IMAGE_MOCK_DIR,
            shuffle=edge_config.EDGE_IMAGE_MOCK_SHUFFLE,
        )
        logger.info("camera_provider.selected: image_sequence_mock_provider")
        return provider
    except Exception as e:
        logger.warning("camera_provider.image_sequence_unavailable: %s; falling back to legacy mock", e)
        return _get_mock_provider()


class ImageSequenceMockProvider:
    """Camera provider that loops through real images as a pseudo video stream."""

    def __init__(self, image_dir: str, shuffle: bool = True) -> None:
        self.image_dir = Path(image_dir)
        self.shuffle = shuffle
        self._closed = False
        self._image_paths: list[Path] = []
        self._index = 0
        self._target_size: tuple[int, int] | None = None
        self._load_images()

    def _load_images(self) -> None:
        if not self.image_dir.exists():
            raise RuntimeError(f"Image mock directory not found: {self.image_dir}")

        candidates = []
        for pattern in ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"):
            candidates.extend(self.image_dir.glob(pattern))

        valid_images: list[Path] = []
        for path in sorted(set(candidates)):
            frame = cv2.imread(str(path))
            if frame is None:
                logger.warning("camera_provider.image_mock_skip_unreadable: %s", path)
                continue
            if self._target_size is None:
                height, width = frame.shape[:2]
                self._target_size = (width, height)
            valid_images.append(path)

        if not valid_images:
            raise RuntimeError(f"No valid images found in {self.image_dir}")

        self._image_paths = valid_images
        self._shuffle_images(initial=True)
        logger.info(
            "camera_provider.image_mock_loaded: dir=%s images=%d target_size=%sx%s shuffle=%s",
            self.image_dir,
            len(self._image_paths),
            self._target_size[0] if self._target_size else 0,
            self._target_size[1] if self._target_size else 0,
            self.shuffle,
        )

    def _shuffle_images(self, initial: bool = False) -> None:
        if self.shuffle:
            random.shuffle(self._image_paths)
        self._index = 0
        if not initial:
            logger.info("camera_provider.image_mock_restart_cycle: images=%d", len(self._image_paths))

    def read_frame(self, timeout_seconds: float = 2.0):
        if self._closed:
            raise RuntimeError("Image sequence camera provider is closed")
        if not self._image_paths:
            raise RuntimeError("Image sequence provider has no images")

        attempts = 0
        while attempts < len(self._image_paths):
            if self._index >= len(self._image_paths):
                self._shuffle_images()

            path = self._image_paths[self._index]
            self._index += 1
            attempts += 1

            frame = cv2.imread(str(path))
            if frame is None:
                logger.warning("camera_provider.image_mock_skip_unreadable: %s", path)
                continue

            if self._target_size is not None and (frame.shape[1], frame.shape[0]) != self._target_size:
                frame = cv2.resize(frame, self._target_size, interpolation=cv2.INTER_AREA)

            return frame

        # If we somehow exhausted only unreadable frames, rescan once and try again.
        self._load_images()
        return self.read_frame(timeout_seconds=timeout_seconds)

    def close(self):
        self._closed = True


class OpenCVCameraProvider:
    """
    Real camera provider using OpenCV (RTSP or local video file).
    """
    
    def __init__(self, stream_url: str):
        """
        Initialize OpenCV camera provider.
        
        Args:
            stream_url: RTSP URL or local video file path
        """
        self.stream_url = stream_url
        self.cap = None
        self._init_stream()
    
    def _init_stream(self):
        """Initialize video capture."""
        try:
            import cv2
            self.cap = cv2.VideoCapture(self.stream_url)
            if not self.cap.isOpened():
                raise RuntimeError(f"Failed to open stream: {self.stream_url}")
            logger.info("camera_provider.opencv_stream_opened: %s", self.stream_url)
        except Exception as e:
            logger.error("camera_provider.opencv_init_failed: %s", e)
            raise
    
    def read_frame(self, timeout_seconds: float = 2.0):
        """
        Read frame from stream.
        
        Args:
            timeout_seconds: Timeout for reading frame (for compatibility)
            
        Returns:
            OpenCV frame (numpy array)
            
        Raises:
            RuntimeError if frame cannot be read
        """
        if self.cap is None:
            raise RuntimeError("Stream not initialized")
        
        try:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                raise RuntimeError("Failed to read frame from stream")
            return frame
        except Exception as e:
            logger.error("camera_provider.read_error: %s", e)
            raise
    
    def close(self):
        """Release stream resources."""
        if self.cap is not None:
            self.cap.release()
            logger.info("camera_provider.opencv_closed")
