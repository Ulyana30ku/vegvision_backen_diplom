from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from app.core.config import settings
from app.integrations.heavy_detector_client import HeavyDetectorClient
from app.integrations.unet_segmentation_client_1 import UNetSegmentationClient1
from app.integrations.unet_segmentation_client_2 import UNetSegmentationClient2
from app.integrations.vit_classifier_client import ViTClassifierClient
from app.repositories.model_inference_repository import ModelInferenceRepository
from app.services.notification_service import NotificationService
from app.services.analysis_result_service import AnalysisResultService
from app.schemas.analysis_result import AnalysisResultCreate

logger = logging.getLogger(__name__)


class InferenceOrchestratorService:
    def __init__(self):
        # clients
        self.heavy = HeavyDetectorClient(settings.heavy_detector_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.unet1 = UNetSegmentationClient1(settings.unet_segmentation_1_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.unet2 = UNetSegmentationClient2(settings.unet_segmentation_2_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)
        self.vit = ViTClassifierClient(settings.vit_classifier_url, timeout=settings.model_timeout_seconds, max_retries=settings.model_max_retries)

        self.repo = ModelInferenceRepository()
        self.notification = NotificationService()
        self.analysis_service = AnalysisResultService()

    def orchestrate(self, job) -> dict:
        job_id = job.id
        event_id = job.event_id
        storage_path = job.storage_path

        result_summary = {"job_id": str(job_id), "stages": {}}

        # Heavy detector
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
            # record failure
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
            # fallback: send notification and mark pipeline
            notif = {"message": "heavy detector failed, fallback notification sent"}
            self.notification.send_notification_once(job_id, event_id, "fallback", notif)
            return {"final": "fallback", "reason": "heavy_failed"}

        # heavy negative -> finish
        heavy_status = heavy_resp.get("decision") or heavy_resp.get("status")
        if heavy_status in ("negative", "no_issue", "clean"):
            # create analysis result as rejected
            self.analysis_service.create(AnalysisResultCreate(event_id=event_id, source_job_id=job_id, final_diagnosis="no_issue", confidence=0.0, status="completed"))
            return {"final": "rejected_or_no_issue"}

        # heavy positive -> call downstream models
        downstream = {}
        for name, client in (("unet1", self.unet1), ("unet2", self.unet2), ("vit", self.vit)):
            try:
                logger.info("orchestrator: calling %s for job %s", name, job_id)
                if name.startswith("unet"):
                    resp = client.segment(storage_path, job.payload or {})
                else:
                    resp = client.classify(storage_path, job.payload or {})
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

        # decide final
        success_any = any(v.get("ok") for v in downstream.values())
        if success_any:
            # create analysis_result summary (e.g., use vit result if present)
            vit = downstream.get("vit", {}).get("resp")
            diagnosis = vit.get("label") if vit and isinstance(vit, dict) else "suspicious"
            confidence = vit.get("confidence") if vit and isinstance(vit, dict) else None
            self.analysis_service.create(AnalysisResultCreate(event_id=event_id, source_job_id=job_id, final_diagnosis=diagnosis or "suspicious", confidence=confidence, status="completed"))
            notification_payload = {"type": "full", "models": downstream}
            self.notification.send_notification_once(job_id, event_id, "full_analysis", notification_payload)
            return {"final": "full_analysis_ready", "downstream": downstream}
        else:
            # fallback notification
            notification_payload = {"type": "fallback", "note": "downstream unavailable", "storage_path": storage_path}
            self.notification.send_notification_once(job_id, event_id, "fallback", notification_payload)
            return {"final": "suspicious_frame_only", "downstream": downstream}
