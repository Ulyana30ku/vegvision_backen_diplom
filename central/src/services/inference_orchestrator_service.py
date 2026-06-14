from __future__ import annotations

import base64
import binascii
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import UUID

from src.core.config import settings
from src.integrations.heavy_detector_client import HeavyDetectorClient
from src.integrations.yandex_cloud_classifier_client import YandexCloudClassifierClient
from src.integrations.unet_segmentation_client_1 import UNetSegmentationClient1
from src.integrations.unet_segmentation_client_2 import UNetSegmentationClient2
from src.repositories.model_inference_repository import ModelInferenceRepository
from src.services.notification_service import NotificationService
from src.services.analysis_result_service import AnalysisResultService
from src.services.frame_storage_service import FrameStorageService
from src.schemas.analysis_result import AnalysisResultCreate

logger = logging.getLogger(__name__)


class InferenceOrchestratorService:
    def __init__(self):

        self.heavy = HeavyDetectorClient(settings.heavy_detector_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.unet1 = UNetSegmentationClient1(settings.unet_segmentation_1_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.unet2 = UNetSegmentationClient2(settings.unet_segmentation_2_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.vit = YandexCloudClassifierClient(
            settings.classifier_container_url,
            timeout_seconds=settings.model_timeout_seconds,
            max_retries=settings.model_max_retries,
        )

        try:
            model_info = self.vit.model_info()
            logger.info("classifier_container.model_info: %s", model_info)
        except Exception as error:
            logger.warning("classifier_container.model_info_unavailable: %s", error)

        self.repo = ModelInferenceRepository()
        self.notification = NotificationService()
        self.analysis_service = AnalysisResultService()
        self.frame_storage = FrameStorageService()

    def _first_present(self, payload: dict, keys: tuple[str, ...]) -> str | None:
        if not isinstance(payload, dict):
            return None
        for key in keys:
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    def _decode_base64_asset(self, value: str) -> bytes | None:
        try:
            if "," in value:
                value = value.split(",", 1)[1]
            decoded = base64.b64decode(value, validate=True)
            return decoded if decoded else None
        except (binascii.Error, ValueError):
            return None

    def _save_asset_from_value(
        self,
        event_id: UUID,
        asset_type: str,
        value: str | None,
    ) -> str | None:
        if not value:
            return None
        if value.startswith(("http://", "https://", "raw/", "masks/", "visualizations/")):
            return value
        if asset_type == "mask":
            decoded = self._decode_base64_asset(value)
            if decoded is not None:
                return self.frame_storage.upload_bytes(
                    camera_id=UUID("00000000-0000-0000-0000-000000000000"),
                    image_bytes=decoded,
                    asset_type="mask",
                    event_id=event_id,
                    filename="mask.png",
                )
        if asset_type == "visualization":
            decoded = self._decode_base64_asset(value)
            if decoded is not None:
                return self.frame_storage.upload_bytes(
                    camera_id=UUID("00000000-0000-0000-0000-000000000000"),
                    image_bytes=decoded,
                    asset_type="visualization",
                    event_id=event_id,
                    filename="visualization.jpg",
                )
        path = Path(value)
        if path.exists() and path.is_file():
            return self.frame_storage.upload_bytes(
                camera_id=UUID("00000000-0000-0000-0000-000000000000"),
                image_bytes=path.read_bytes(),
                asset_type=asset_type,
                event_id=event_id,
                filename=path.name,
            )
        return value

    def _extract_asset_paths(
        self,
        event_id: UUID,
        downstream: dict,
    ) -> tuple[str | None, str | None]:
        if event_id is None:
            return None, None
        mask_keys = (
            "infected_area_mask_path",
            "mask_path",
            "mask_storage_path",
            "mask",
            "result_path",
            "output_path",
            "path",
        )
        visualization_keys = (
            "visualization_path",
            "visualization",
            "annotated_image_path",
            "result_image_path",
            "image_path",
            "output_image_path",
        )
        mask_path = None
        visualization_path = None
        for item in downstream.values():
            resp = item.get("resp") if isinstance(item, dict) else None
            if not isinstance(resp, dict):
                continue
            if mask_path is None:
                mask_path = self._save_asset_from_value(event_id, "mask", self._first_present(resp, mask_keys))
            if visualization_path is None:
                visualization_path = self._save_asset_from_value(event_id, "visualization", self._first_present(resp, visualization_keys))
        return mask_path, visualization_path

    def orchestrate(self, job) -> dict:
        job_id = job.id
        event_id = job.event_id
        storage_path = job.storage_path

        result_summary = {"job_id": str(job_id), "stages": {}}


        heavy_resp = None
        if settings.skip_heavy_detector:
            logger.info("orchestrator: heavy detector skipped by SKIP_HEAVY_DETECTOR=true")
            self.repo.create({
                "job_id": str(job_id),
                "event_id": str(event_id) if event_id else None,
                "model_name": "heavy_detector",
                "model_type": "detector",
                "status": "skipped",
                "started_at": None,
                "finished_at": None,
                "latency_ms": None,
                "response_payload": {"skipped": True},
                "error_message": None,
            })
        else:
            try:
                logger.info("orchestrator: calling heavy detector for job %s", job_id)
                heavy_resp = self.heavy.analyze(storage_path, job.payload or {})
                status = heavy_resp.get("status", "unknown")
                self.repo.create({
                    "job_id": str(job_id),
                    "event_id": str(event_id) if event_id else None,
                    "model_name": "heavy_detector",
                    "model_type": "detector",
                    "status": status,
                    "started_at": heavy_resp.get("started_at"),
                    "finished_at": heavy_resp.get("finished_at"),
                    "latency_ms": heavy_resp.get("latency_ms"),
                    "response_payload": heavy_resp,
                    "error_message": None,
                })
                result_summary["stages"]["heavy"] = heavy_resp
            except Exception as e:
                logger.exception("heavy detector failed for job %s: %s", job_id, e)
                self.repo.create({
                    "job_id": str(job_id),
                    "event_id": str(event_id) if event_id else None,
                    "model_name": "heavy_detector",
                    "model_type": "detector",
                    "status": "failed",
                    "started_at": None,
                    "finished_at": None,
                    "latency_ms": None,
                    "response_payload": None,
                    "error_message": str(e),
                })
                notif = {"message": "heavy detector failed, fallback notification sent"}
                self.notification.send_notification_once(job_id, event_id, "fallback", notif)
                return {"final": "fallback", "reason": "heavy_failed"}

            heavy_status = heavy_resp.get("decision") or heavy_resp.get("status")
            if heavy_status in ("negative", "no_issue", "clean"):
                self.analysis_service.create(AnalysisResultCreate(event_id=event_id, source_job_id=job_id, final_diagnosis="no_issue", confidence=0.0, status="completed"))
                return {"final": "rejected_or_no_issue"}

        downstream = {}
        if settings.use_combined_ml2_pipeline:
            try:
                logger.info("orchestrator: calling combined ml2 pipeline for job %s", job_id)
                resp = self.vit.predict(storage_path)
                status = resp.get("status", "success")
                self.repo.create({
                    "job_id": str(job_id),
                    "event_id": str(event_id) if event_id else None,
                    "model_name": "combined_ml2",
                    "model_type": "classification_segmentation",
                    "status": status,
                    "started_at": resp.get("started_at"),
                    "finished_at": resp.get("finished_at"),
                    "latency_ms": resp.get("latency_ms"),
                    "response_payload": resp,
                    "error_message": None,
                })
                downstream["combined_ml2"] = {"ok": True, "resp": resp}
            except Exception as e:
                logger.exception("orchestrator: combined ml2 pipeline failed for job %s: %s", job_id, e)
                self.repo.create({
                    "job_id": str(job_id),
                    "event_id": str(event_id) if event_id else None,
                    "model_name": "combined_ml2",
                    "model_type": "classification_segmentation",
                    "status": "failed",
                    "started_at": None,
                    "finished_at": None,
                    "latency_ms": None,
                    "response_payload": None,
                    "error_message": str(e),
                })
                downstream["combined_ml2"] = {"ok": False, "error": str(e)}
        else:
            for name, client in (("unet1", self.unet1), ("unet2", self.unet2), ("vit", self.vit)):
                try:
                    logger.info("orchestrator: calling %s for job %s", name, job_id)
                    if name.startswith("unet"):
                        resp = client.segment(storage_path, job.payload or {})
                    else:
                        resp = client.predict(storage_path)
                    status = resp.get("status", "success")
                    self.repo.create({
                        "job_id": str(job_id),
                        "event_id": str(event_id) if event_id else None,
                        "model_name": name,
                        "model_type": "segmentation" if name.startswith("unet") else "classification",
                        "status": status,
                        "started_at": resp.get("started_at"),
                        "finished_at": resp.get("finished_at"),
                        "latency_ms": resp.get("latency_ms"),
                        "response_payload": resp,
                        "error_message": None,
                    })
                    downstream[name] = {"ok": True, "resp": resp}
                except Exception as e:
                    logger.exception("orchestrator: %s failed for job %s: %s", name, job_id, e)
                    self.repo.create({
                        "job_id": str(job_id),
                        "event_id": str(event_id) if event_id else None,
                        "model_name": name,
                        "model_type": "segmentation" if name.startswith("unet") else "classification",
                        "status": "failed",
                        "started_at": None,
                        "finished_at": None,
                        "latency_ms": None,
                        "response_payload": None,
                        "error_message": str(e),
                    })
                    downstream[name] = {"ok": False, "error": str(e)}

        success_any = any(v.get("ok") for v in downstream.values())
        if success_any:
            vit = downstream.get("vit", {}).get("resp")
            diagnosis, confidence = self._extract_classifier_summary(vit)
            mask_path, visualization_path = self._extract_asset_paths(event_id, downstream)
            self.analysis_service.create(AnalysisResultCreate(event_id=event_id, source_job_id=job_id, final_diagnosis=diagnosis or "suspicious", confidence=confidence, status="completed", infected_area_mask_path=mask_path, visualization_path=visualization_path))
            notification_payload = {"type": "full", "models": downstream, "infected_area_mask_path": mask_path, "visualization_path": visualization_path}
            self.notification.send_notification_once(job_id, event_id, "full_analysis", notification_payload)
            return {"final": "full_analysis_ready", "downstream": downstream, "infected_area_mask_path": mask_path, "visualization_path": visualization_path}
        else:

            notification_payload = {"type": "fallback", "note": "downstream unavailable", "storage_path": storage_path}
            self.notification.send_notification_once(job_id, event_id, "fallback", notification_payload)
            return {"final": "suspicious_frame_only", "downstream": downstream}

    @staticmethod
    def _extract_classifier_summary(payload: object) -> tuple[str, float | None]:
        if not isinstance(payload, dict):
            return "suspicious", None

        diagnosis = (
            payload.get("final_diagnosis")
            or payload.get("disease")
            or payload.get("label")
            or payload.get("prediction")
            or payload.get("class_name")
            or payload.get("decision")
            or "suspicious"
        )
        confidence = payload.get("confidence")
        if confidence is None:
            confidence_percent = payload.get("confidence_percent")
            if confidence_percent is not None:
                try:
                    confidence = float(confidence_percent) / 100.0
                except (TypeError, ValueError):
                    confidence = None

        if confidence is None and isinstance(payload.get("model_outputs"), dict):
            model_outputs = payload["model_outputs"]
            for item in model_outputs.values():
                if isinstance(item, dict) and item.get("confidence") is not None:
                    confidence = item.get("confidence")
                    break

        return str(diagnosis), confidence
