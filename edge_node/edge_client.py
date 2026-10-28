"""
Integrated Edge Client Node.
Runs:
1. Video capture & motion-aware sampling (Mt = |Ft - Ft-1|)
2. YOLO detection & visual bounding box rendering
3. Suspicious event rules (trespassing, crowd, loitering, abandoned bag)
4. Configurable risk scoring (0-100)
5. Grad-CAM visual explanation generation for operators
"""

import time
import base64
import cv2
import numpy as np
from typing import Dict, Any, List, Optional, Tuple

from edge_node.synthetic_stream import SyntheticCameraStream
from edge_node.detector import EdgeObjectDetector
from edge_node.event_rules import SuspiciousEventEngine, SurveillanceAlert
from edge_node.xai_explainer import GradCAMExplainer
from backend.app.federated.model import SurveillanceClassifier


class EdgeClientNode:
    def __init__(
        self,
        camera_id: str,
        camera_name: str,
        restricted_polygon: Optional[List[tuple]] = None
    ):
        self.camera_id = camera_id
        self.camera_name = camera_name

        self.stream = SyntheticCameraStream(
            camera_id=camera_id,
            camera_name=camera_name,
            restricted_polygon=restricted_polygon
        )
        self.detector = EdgeObjectDetector(camera_id=camera_id)
        self.event_engine = SuspiciousEventEngine(
            camera_id=camera_id,
            restricted_zones=[self.stream.restricted_polygon]
        )

        # Grad-CAM explainer
        self.classifier_model = SurveillanceClassifier()
        self.explainer = GradCAMExplainer(self.classifier_model)

        # In-memory storage of recent frames and explanation maps
        self.latest_frame_bgr: Optional[np.ndarray] = None
        self.latest_frame_base64: str = ""
        self.recent_alerts: List[SurveillanceAlert] = []
        self.explanation_cache: Dict[str, str] = {}  # alert_id -> base64 data URI

    def trigger_simulation_event(self, event_type: str):
        """Allows dashboard to inject trespassing, crowd, or abandoned bag into this camera."""
        self.stream.inject_event(event_type)

    def process_tick(self) -> Tuple[str, List[SurveillanceAlert], Dict[str, Any]]:
        """
        Processes one video frame:
        1. Capture frame
        2. Check motion
        3. Run detection
        4. Evaluate event rules & risk score
        5. If alert detected, generate Grad-CAM visual explanation
        """
        raw_frame, ground_truth = self.stream.read_frame()
        has_motion, detections, annotated, telemetry = self.detector.process(
            raw_frame, ground_truth
        )

        alerts = self.event_engine.evaluate_frame_detections(detections)

        # For any new alerts, generate Grad-CAM explainability visual
        for alert in alerts:
            # Map event type to model class index for XAI attribution
            class_map = {
                "Restricted-Area Trespassing": 1,
                "Crowd Congestion": 2,
                "Loitering Activity": 3,
                "Abandoned Object": 4,
            }
            target_class_idx = class_map.get(alert.event_type, 1)

            # Generate Grad-CAM saliency overlay
            _, data_uri = self.explainer.explain_alert(
                raw_frame,
                target_class_idx=target_class_idx,
                bbox=alert.bbox
            )
            alert.explanation_map_id = alert.alert_id
            self.explanation_cache[alert.alert_id] = data_uri
            self.recent_alerts.append(alert)

        # Keep recent alerts bounded
        if len(self.recent_alerts) > 60:
            self.recent_alerts = self.recent_alerts[-60:]

        self.latest_frame_bgr = annotated
        # Encode annotated frame as JPEG for WebSocket streaming
        _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 70])
        self.latest_frame_base64 = f"data:image/jpeg;base64,{base64.b64encode(buf).decode('utf-8')}"

        return self.latest_frame_base64, alerts, telemetry
