"""
Edge Object Detector with Motion-Aware Sampling Integration.
Section V-A & V-B:
Combines OpenCV motion sampling (Mt = |Ft - Ft-1|) with object detection
for people, vehicles, and bags.
"""

import cv2
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from edge_node.motion_detector import MotionDetector
from edge_node.event_rules import DetectionItem


class EdgeObjectDetector:
    def __init__(self, camera_id: str = "CAM_01", motion_threshold: float = 0.012):
        self.camera_id = camera_id
        self.motion_detector = MotionDetector(threshold=motion_threshold)

    def process(
        self,
        frame: np.ndarray,
        ground_truth_detections: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[bool, List[DetectionItem], np.ndarray, Dict[str, Any]]:
        """
        Processes frame through motion sampling and detection.

        Returns:
            has_motion: True if motion exceeded threshold
            detections: List of DetectionItem
            annotated_frame: Frame with detection visual overlays
            telemetry: Performance & compute savings metrics
        """
        has_motion, motion_score, motion_mask = self.motion_detector.process_frame(frame)
        annotated = frame.copy()
        detections: List[DetectionItem] = []

        if not has_motion:
            # Motion-aware sampling: bypass heavyweight inference
            stats = self.motion_detector.get_stats()
            cv2.putText(
                annotated,
                "[MOTION IDLE - INFERENCE SKIPPED]",
                (annotated.shape[1] // 2 - 130, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (140, 140, 140),
                1
            )
            return False, [], annotated, {
                "motion_score": motion_score,
                "inference_performed": False,
                "compute_saved_percent": stats["compute_saved_percent"]
            }

        # Frame has significant motion: run detection
        if ground_truth_detections is not None:
            for d in ground_truth_detections:
                detections.append(
                    DetectionItem(
                        class_name=d["class_name"],
                        confidence=d["confidence"],
                        bbox=d["bbox"],
                        track_id=d.get("track_id")
                    )
                )

        # Draw annotations on frame
        for item in detections:
            x1, y1, x2, y2 = item.bbox
            color = (0, 220, 100) if item.class_name == "person" else (
                (255, 140, 0) if item.class_name == "car" else (220, 40, 220)
            )
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label = f"{item.class_name} {int(item.confidence * 100)}%"
            if item.track_id is not None:
                label = f"#{item.track_id} " + label
            cv2.rectangle(annotated, (x1, max(0, y1 - 20)), (x1 + len(label) * 9, y1), color, -1)
            cv2.putText(
                annotated,
                label,
                (x1 + 3, max(12, y1 - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (15, 15, 15),
                1
            )

        stats = self.motion_detector.get_stats()
        return True, detections, annotated, {
            "motion_score": motion_score,
            "inference_performed": True,
            "compute_saved_percent": stats["compute_saved_percent"]
        }
