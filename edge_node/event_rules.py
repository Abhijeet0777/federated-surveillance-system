"""
Suspicious Event Generation Rules and Risk Scoring Engine.
Section V-B:
Converts raw detections into structured security events:
1. Restricted-Area Trespassing
2. Crowd Formation
3. Loitering
4. Unattended / Abandoned Object
Calculates unified risk score (0-100) for operator dashboard prioritization.
"""

import time
import math
from typing import List, Dict, Any, Tuple, Optional
from pydantic import BaseModel


class DetectionItem(BaseModel):
    class_name: str
    confidence: float
    bbox: List[int]  # [x1, y1, x2, y2]
    track_id: Optional[int] = None


class SurveillanceAlert(BaseModel):
    alert_id: str
    camera_id: str
    timestamp: float
    event_type: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    risk_score: float  # 0 to 100
    object_class: str
    confidence: float
    bbox: List[int]
    description: str
    explanation_map_id: Optional[str] = None


class Point:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y


def is_point_in_polygon(point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
    """Ray casting algorithm to determine if point is inside polygon."""
    x, y = point
    n = len(polygon)
    inside = False
    p1x, p1y = polygon[0]
    for i in range(n + 1):
        p2x, p2y = polygon[i % n]
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y
    return inside


class SuspiciousEventEngine:
    def __init__(
        self,
        camera_id: str,
        restricted_zones: Optional[List[List[Tuple[float, float]]]] = None,
        crowd_threshold: int = 4,
        loiter_time_threshold: float = 8.0,
        unattended_time_threshold: float = 6.0,
        unattended_distance_threshold: float = 120.0,
    ):
        self.camera_id = camera_id
        # Default restricted zone (top-right quadrant / secure perimeter if none given)
        self.restricted_zones = restricted_zones or [
            [(380, 50), (620, 50), (620, 240), (380, 240)]
        ]
        self.crowd_threshold = crowd_threshold
        self.loiter_time_threshold = loiter_time_threshold
        self.unattended_time_threshold = unattended_time_threshold
        self.unattended_distance_threshold = unattended_distance_threshold

        # Tracking state
        self.object_first_seen: Dict[int, float] = {}
        self.object_last_seen: Dict[int, float] = {}
        self.bag_unattended_start: Dict[str, float] = {}
        self.alert_counter = 0

    def evaluate_frame_detections(
        self,
        detections: List[DetectionItem],
        current_time: Optional[float] = None
    ) -> List[SurveillanceAlert]:
        if current_time is None:
            current_time = time.time()

        alerts: List[SurveillanceAlert] = []

        persons = [d for d in detections if d.class_name == "person"]
        bags = [d for d in detections if d.class_name in ("backpack", "handbag", "suitcase")]
        vehicles = [d for d in detections if d.class_name in ("car", "truck", "motorcycle")]

        # 1. Restricted Area Entry / Trespassing
        for obj in persons + vehicles:
            x1, y1, x2, y2 = obj.bbox
            foot_center = ((x1 + x2) / 2.0, float(y2))
            for zone_idx, zone in enumerate(self.restricted_zones):
                if is_point_in_polygon(foot_center, zone):
                    risk_score = round(min(100.0, 75.0 + obj.confidence * 25.0), 1)
                    self.alert_counter += 1
                    alerts.append(
                        SurveillanceAlert(
                            alert_id=f"alt_{self.camera_id}_{self.alert_counter}",
                            camera_id=self.camera_id,
                            timestamp=current_time,
                            event_type="Restricted-Area Trespassing",
                            severity="CRITICAL" if risk_score >= 85 else "HIGH",
                            risk_score=risk_score,
                            object_class=obj.class_name,
                            confidence=obj.confidence,
                            bbox=obj.bbox,
                            description=f"Unauthorized {obj.class_name} breached restricted security zone #{zone_idx + 1}."
                        )
                    )

        # 2. Crowd Formation / Congestion
        if len(persons) >= self.crowd_threshold:
            crowd_factor = min(25.0, (len(persons) - self.crowd_threshold + 1) * 6.0)
            risk_score = round(min(100.0, 65.0 + crowd_factor), 1)
            self.alert_counter += 1
            # Combine bounding boxes of all crowd members
            min_x = min(p.bbox[0] for p in persons)
            min_y = min(p.bbox[1] for p in persons)
            max_x = max(p.bbox[2] for p in persons)
            max_y = max(p.bbox[3] for p in persons)
            alerts.append(
                SurveillanceAlert(
                    alert_id=f"alt_{self.camera_id}_{self.alert_counter}",
                    camera_id=self.camera_id,
                    timestamp=current_time,
                    event_type="Crowd Congestion",
                    severity="HIGH" if risk_score >= 75 else "MEDIUM",
                    risk_score=risk_score,
                    object_class="crowd",
                    confidence=0.92,
                    bbox=[min_x, min_y, max_x, max_y],
                    description=f"Abnormal crowd density detected: {len(persons)} persons gathered."
                )
            )

        # 3. Loitering Detection
        for p in persons:
            if p.track_id is not None:
                tid = p.track_id
                if tid not in self.object_first_seen:
                    self.object_first_seen[tid] = current_time
                self.object_last_seen[tid] = current_time
                duration = current_time - self.object_first_seen[tid]
                if duration >= self.loiter_time_threshold:
                    risk_score = round(min(100.0, 50.0 + min(40.0, (duration - self.loiter_time_threshold) * 5.0)), 1)
                    self.alert_counter += 1
                    alerts.append(
                        SurveillanceAlert(
                            alert_id=f"alt_{self.camera_id}_{self.alert_counter}",
                            camera_id=self.camera_id,
                            timestamp=current_time,
                            event_type="Loitering Activity",
                            severity="HIGH" if risk_score >= 70 else "MEDIUM",
                            risk_score=risk_score,
                            object_class="person",
                            confidence=p.confidence,
                            bbox=p.bbox,
                            description=f"Person (Track #{tid}) loitering in sector for {duration:.1f}s."
                        )
                    )

        # 4. Unattended / Abandoned Luggage Detection
        for bag in bags:
            bx = (bag.bbox[0] + bag.bbox[2]) / 2.0
            by = (bag.bbox[1] + bag.bbox[3]) / 2.0
            # Compute distance to closest person
            closest_dist = float("inf")
            for p in persons:
                px = (p.bbox[0] + p.bbox[2]) / 2.0
                py = (p.bbox[1] + p.bbox[3]) / 2.0
                dist = math.hypot(bx - px, by - py)
                if dist < closest_dist:
                    closest_dist = dist

            bag_key = f"{int(bx // 30)}_{int(by // 30)}"
            if closest_dist > self.unattended_distance_threshold:
                if bag_key not in self.bag_unattended_start:
                    self.bag_unattended_start[bag_key] = current_time
                elapsed = current_time - self.bag_unattended_start[bag_key]
                if elapsed >= self.unattended_time_threshold:
                    risk_score = round(min(100.0, 75.0 + min(25.0, elapsed * 3.0)), 1)
                    self.alert_counter += 1
                    alerts.append(
                        SurveillanceAlert(
                            alert_id=f"alt_{self.camera_id}_{self.alert_counter}",
                            camera_id=self.camera_id,
                            timestamp=current_time,
                            event_type="Abandoned Object",
                            severity="CRITICAL" if risk_score >= 85 else "HIGH",
                            risk_score=risk_score,
                            object_class=bag.class_name,
                            confidence=bag.confidence,
                            bbox=bag.bbox,
                            description=f"Unattended {bag.class_name} isolated for {elapsed:.1f}s without owner."
                        )
                    )
            else:
                if bag_key in self.bag_unattended_start:
                    del self.bag_unattended_start[bag_key]

        # Clean old tracks
        stale_threshold = 15.0
        stale_keys = [k for k, v in self.object_last_seen.items() if current_time - v > stale_threshold]
        for k in stale_keys:
            self.object_first_seen.pop(k, None)
            self.object_last_seen.pop(k, None)

        return alerts
