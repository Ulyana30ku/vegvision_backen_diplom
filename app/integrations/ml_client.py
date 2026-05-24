"""ML Client for backend integration with external ML service.

This module handles communication with an external ML inference service.
The backend does NOT implement or run ML models internally.
ML models are deployed separately by the ML team.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger(__name__)


class MLServiceError(Exception):
    """Raised when ML service is unavailable or returns an error."""


class MLClient:
    """Client to communicate with external ML service.

    Contract with external ML service:
    - POST /analyze endpoint (or similar)
    - Input: storage_path (path in Supabase Storage bucket), event_id, metadata
    - Output: {
        "final_diagnosis": str,
        "confidence": float,
        "model_outputs": dict (arbitrary),
        "infected_area_mask_path": str or null,
        "visualization_path": str or null,
        "status": str
      }
    """

    def __init__(self, ml_service_url: str, timeout_seconds: float = 30.0):
        """Initialize ML client.

        Args:
            ml_service_url: Base URL of ML service, e.g. 'http://ml-service:8000'
            timeout_seconds: HTTP request timeout in seconds
        """
        self.ml_service_url = ml_service_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def analyze_image(
        self,
        storage_path: str,
        event_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send image to ML service for analysis.

        Args:
            storage_path: Path to image in Supabase Storage bucket
            event_id: Optional event ID for tracking
            metadata: Optional metadata to pass to ML service

        Returns:
            Response dict with keys: final_diagnosis, confidence, model_outputs,
            infected_area_mask_path, visualization_path, status

        Raises:
            MLServiceError: If service is unavailable or returns error
        """
        endpoint = f"{self.ml_service_url}/analyze"
        payload = {
            "storage_path": storage_path,
            "event_id": event_id,
            "metadata": metadata or {},
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(endpoint, json=payload)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            error_msg = f"ML service returned status {e.response.status_code}: {e.response.text}"
            logger.error(error_msg)
            raise MLServiceError(error_msg) from e
        except httpx.RequestError as e:
            error_msg = f"Failed to connect to ML service {endpoint}: {e}"
            logger.error(error_msg)
            raise MLServiceError(error_msg) from e
        except Exception as e:
            error_msg = f"Unexpected error calling ML service: {e}"
            logger.error(error_msg)
            raise MLServiceError(error_msg) from e

    def health_check(self) -> bool:
        """Check if ML service is available.

        Returns:
            True if service is healthy, False otherwise
        """
        endpoint = f"{self.ml_service_url}/health"
        try:
            with httpx.Client(timeout=5.0) as client:
                response = client.get(endpoint)
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"ML service health check failed: {e}")
            return False