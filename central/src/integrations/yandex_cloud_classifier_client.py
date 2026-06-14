from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import httpx

from src.db.supabase_client import supabase

logger = logging.getLogger(__name__)


class YandexCloudClassifierClientError(RuntimeError):
    pass


class YandexCloudClassifierClient:
    def __init__(
        self,
        base_url: str,
        bucket_name: str = "vegvision-images",
        timeout_seconds: float = 20.0,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.bucket_name = bucket_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries

    def health_check(self) -> bool:
        try:
            response = self._request("GET", "/health")
            return response.status_code == 200
        except Exception as error:
            logger.warning("classifier_container.health_check_failed: %s", error)
            return False

    def model_info(self) -> Dict[str, Any]:
        response = self._request("GET", "/model-info")
        return response.json()

    def predict(
        self,
        storage_path: str,
        mode: Optional[str] = None,
        image_bytes: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        payload_bytes = image_bytes or self._download_image(storage_path)
        file_name = Path(storage_path).name or "image.jpg"

        data: Dict[str, str] = {}
        if mode:
            data["mode"] = mode

        response = self._request(
            "POST",
            "/predict",
            data=data,
            files={"image": (file_name, payload_bytes, "image/jpeg")},
        )
        return response.json()

    def predict_batch(
        self,
        storage_paths: Iterable[str],
        mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        files = []
        for storage_path in storage_paths:
            payload_bytes = self._download_image(storage_path)
            file_name = Path(storage_path).name or "image.jpg"
            files.append(("image", (file_name, payload_bytes, "image/jpeg")))

        if not files:
            raise YandexCloudClassifierClientError("predict_batch requires at least one image")

        data: Dict[str, str] = {}
        if mode:
            data["mode"] = mode

        response = self._request("POST", "/predict/batch", data=data, files=files)
        return response.json()

    def _download_image(self, storage_path: str) -> bytes:
        try:
            downloaded = supabase.storage.from_(self.bucket_name).download(storage_path)
            if isinstance(downloaded, (bytes, bytearray)):
                return bytes(downloaded)
            if hasattr(downloaded, "read"):
                return downloaded.read()
            raise YandexCloudClassifierClientError("Unexpected Supabase download response type")
        except Exception as error:
            logger.exception("classifier_container.download_failed: storage_path=%s", storage_path)
            raise YandexCloudClassifierClientError(str(error)) from error

    def _request(
        self,
        method: str,
        path: str,
        *,
        data: Optional[Dict[str, str]] = None,
        files: Optional[Dict[str, tuple[str, bytes, str]] | list[tuple[str, tuple[str, bytes, str]]]] = None,
    ) -> httpx.Response:
        backoff = 1.0
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.request(
                        method,
                        f"{self.base_url}{path}",
                        data=data,
                        files=files,
                    )
                    response.raise_for_status()
                    logger.info(
                        "classifier_container.request_ok: method=%s path=%s status=%s",
                        method,
                        path,
                        response.status_code,
                    )
                    return response
            except Exception as error:
                last_error = error
                logger.warning(
                    "classifier_container.request_failed: attempt=%s method=%s path=%s error=%s",
                    attempt,
                    method,
                    path,
                    error,
                )
                if attempt == self.max_retries:
                    break
                time.sleep(backoff)
                backoff = min(backoff * 2, 10.0)

        raise YandexCloudClassifierClientError(str(last_error) if last_error else "request failed")