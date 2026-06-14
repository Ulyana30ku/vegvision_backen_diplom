from __future__ import annotations

from src.integrations.base_ml_client import BaseMLClient


class UNetSegmentationClient2(BaseMLClient):
    def segment(self, storage_path: str, metadata: dict | None = None) -> dict:
        payload = {"storage_path": storage_path, "metadata": metadata or {}}
        return self.post("/segment", payload)
