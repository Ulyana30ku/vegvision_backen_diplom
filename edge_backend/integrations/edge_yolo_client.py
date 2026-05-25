

import logging
from typing import Optional, Tuple
import numpy as np
from datetime import datetime

logger = logging.getLogger(__name__)


class EdgeYOLOClient:


    def __init__(self, model_path: str = "yolov5s.pt", confidence_threshold: float = 0.5):

        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.model = None
        self._load_model()

    def _load_model(self):

        try:
            import torch
            import yolov5
            self.model = yolov5.load(self.model_path)
            logger.info("edge_yolo.model_loaded: model_path=%s", self.model_path)
        except ImportError as e:
            logger.warning("edge_yolo.import_failed: yolov5 not installed, will use fallback. error=%s", e)
            self.model = None
        except Exception as e:
            logger.warning("edge_yolo.model_load_failed: error=%s, will use fallback", e)
            self.model = None

    def is_suspicious(self, frame) -> Tuple[bool, dict]:

        if self.model is None:
            # Fallback: no model available, consider all frames suspicious (conservative)
            logger.debug("edge_yolo.no_model: using fallback (conservative)")
            return True, {"fallback": True, "reason": "model_not_loaded"}

        try:
            start_time = datetime.utcnow()
            results = self.model(frame, conf=self.confidence_threshold)
            latency_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            detections = results.xyxy[0] if hasattr(results, 'xyxy') and len(results.xyxy) > 0 else []
            num_detections = len(detections)
            
            is_suspicious = num_detections > 0
            
            metadata = {
                "detections_count": num_detections,
                "latency_ms": latency_ms,
                "threshold": self.confidence_threshold,
            }
            
            if is_suspicious:
                confidences = []
                if hasattr(results, 'xyxy') and len(results.xyxy) > 0:
                    confidences = results.xyxy[0][:, 4].tolist() if results.xyxy[0].shape[1] >= 5 else []
                metadata["max_confidence"] = max(confidences) if confidences else None
                metadata["confidences"] = confidences
            
            logger.debug("edge_yolo.inference: is_suspicious=%s detections=%d latency_ms=%d", 
                        is_suspicious, num_detections, latency_ms)
            
            return is_suspicious, metadata
            
        except Exception as e:
            logger.exception("edge_yolo.inference_failed: error=%s", e)
            # Fallback: on error, be conservative and mark as suspicious
            return True, {"model_error": str(e), "fallback": True}

    def inference_batch(self, frames: list) -> list:

        if not frames:
            return []
        
        results = []
        for frame in frames:
            is_susp, meta = self.is_suspicious(frame)
            results.append((is_susp, meta))
        return results
