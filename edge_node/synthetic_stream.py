"""
Surveillance Video Stream Simulator.
Provides continuous video streams for simulated edge camera nodes
(e.g., Camera 1: Main Gate, Camera 2: Restricted Vault, Camera 3: Perimeter).
Supports dynamic injection of suspicious events (trespassing, crowd, abandoned bag),
as well as optional real webcam or video file inputs.
"""

import math
import random
import time
import cv2
import numpy as np
from typing import Tuple, List, Dict, Optional, Any


class SimulatedEntity:
    def __init__(self, entity_id: int, entity_type: str, x: float, y: float, vx: float, vy: float, color: Tuple[int, int, int]):
        self.entity_id = entity_id
        self.entity_type = entity_type  # 'person', 'car', 'backpack'
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.width = 40 if entity_type == "person" else (65 if entity_type == "car" else 26)
        self.height = 70 if entity_type == "person" else (45 if entity_type == "car" else 28)
        self.creation_time = time.time()


class SyntheticCameraStream:
    def __init__(
        self,
        camera_id: str = "CAM_01",
        camera_name: str = "Perimeter Entrance",
        width: int = 640,
        height: int = 360,
        fps: int = 15,
        restricted_polygon: Optional[List[Tuple[float, float]]] = None
    ):
        self.camera_id = camera_id
        self.camera_name = camera_name
        self.width = width
        self.height = height
        self.fps = fps
        self.restricted_polygon = restricted_polygon or [
            (380, 50), (620, 50), (620, 220), (380, 220)
        ]

        self.entities: List[SimulatedEntity] = []
        self.next_entity_id = 1
        self.last_frame_time = time.time()
        self.frame_count = 0

        # Pre-seed initial entities
        self._init_entities()

    def _init_entities(self):
        # Normal pedestrian
        self.entities.append(
            SimulatedEntity(
                entity_id=self.next_entity_id,
                entity_type="person",
                x=80, y=260,
                vx=1.2, vy=-0.3,
                color=(60, 180, 75)
            )
        )
        self.next_entity_id += 1

        # Moving vehicle on roadway
        self.entities.append(
            SimulatedEntity(
                entity_id=self.next_entity_id,
                entity_type="car",
                x=50, y=310,
                vx=2.5, vy=0.0,
                color=(200, 100, 50)
            )
        )
        self.next_entity_id += 1

    def inject_event(self, event_type: str):
        """
        Dynamically triggers a security event in the simulated stream:
        'trespassing', 'crowd', 'abandoned_bag', or 'loitering'.
        """
        if event_type == "trespassing":
            # Spawn intruder directly inside or heading into restricted area
            rx = random.uniform(410, 580)
            ry = random.uniform(80, 190)
            self.entities.append(
                SimulatedEntity(
                    entity_id=self.next_entity_id,
                    entity_type="person",
                    x=rx, y=ry,
                    vx=0.4, vy=0.2,
                    color=(0, 0, 220)  # Red warning tint
                )
            )
            self.next_entity_id += 1

        elif event_type == "abandoned_bag":
            # Spawn backpack without nearby person
            rx = random.uniform(180, 320)
            ry = random.uniform(200, 270)
            bag = SimulatedEntity(
                entity_id=self.next_entity_id,
                entity_type="backpack",
                x=rx, y=ry,
                vx=0.0, vy=0.0,
                color=(180, 50, 180)
            )
            # Backdate to simulate unattended duration
            bag.creation_time = time.time() - 8.0
            self.entities.append(bag)
            self.next_entity_id += 1

        elif event_type == "crowd":
            # Spawn cluster of pedestrians
            for _ in range(5):
                self.entities.append(
                    SimulatedEntity(
                        entity_id=self.next_entity_id,
                        entity_type="person",
                        x=random.uniform(220, 310),
                        y=random.uniform(210, 280),
                        vx=random.uniform(-0.4, 0.4),
                        vy=random.uniform(-0.4, 0.4),
                        color=(50, 150, 240)
                    )
                )
                self.next_entity_id += 1

    def read_frame(self) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        Generates next surveillance video frame and ground truth detection objects.
        Returns:
            frame: BGR numpy image (height, width, 3)
            detections: List of detection dictionaries
        """
        self.frame_count += 1
        now = time.time()
        dt = min(0.2, now - self.last_frame_time)
        self.last_frame_time = now

        # Create dark CCTV-styled background
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:] = (32, 34, 38)  # Sleek dark tarmac/concrete

        # Draw road / walkway lanes
        cv2.line(frame, (0, 280), (self.width, 280), (60, 65, 75), 2)
        cv2.line(frame, (0, 345), (self.width, 345), (60, 65, 75), 2)

        # Draw Restricted Zone ROI Overlay (Semi-transparent red dashed border)
        pts = np.array(self.restricted_polygon, np.int32).reshape((-1, 1, 2))
        overlay = frame.copy()
        cv2.fillPoly(overlay, [pts], (20, 20, 80))
        cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
        cv2.polylines(frame, [pts], True, (0, 70, 230), 2)
        cv2.putText(
            frame,
            "RESTRICTED ZONE (TRESPASS WARNING)",
            (self.restricted_polygon[0][0] + 10, self.restricted_polygon[0][1] + 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (50, 80, 255),
            1
        )

        detections = []

        # Update and render entities
        surviving_entities = []
        for ent in self.entities:
            # Physics update
            ent.x += ent.vx * (dt * 30.0)
            ent.y += ent.vy * (dt * 30.0)

            # Bounce or remove at edges
            if ent.x < 10 or ent.x > self.width - 10:
                ent.vx = -ent.vx
            if ent.y < 40 or ent.y > self.height - 40:
                ent.vy = -ent.vy

            # Bounding box coordinates
            x1 = int(max(0, ent.x - ent.width // 2))
            y1 = int(max(0, ent.y - ent.height // 2))
            x2 = int(min(self.width, ent.x + ent.width // 2))
            y2 = int(min(self.height, ent.y + ent.height // 2))

            # Visual representation
            if ent.entity_type == "person":
                # Head & Torso
                cv2.circle(frame, (int(ent.x), int(y1 + 12)), 9, ent.color, -1)
                cv2.rectangle(frame, (int(ent.x - 12), int(y1 + 22)), (int(ent.x + 12), int(y2)), ent.color, -1)
            elif ent.entity_type == "car":
                # Car body & wheels
                cv2.rectangle(frame, (x1, y1), (x2, y2), ent.color, -1)
                cv2.circle(frame, (x1 + 15, y2), 6, (10, 10, 10), -1)
                cv2.circle(frame, (x2 - 15, y2), 6, (10, 10, 10), -1)
            elif ent.entity_type == "backpack":
                # Bag pack with strap
                cv2.rectangle(frame, (x1, y1), (x2, y2), ent.color, -1)
                cv2.ellipse(frame, (int(ent.x), y1), (8, 5), 0, 180, 360, (220, 220, 220), 2)

            # Confidence with natural jitter
            confidence = round(random.uniform(0.88, 0.98), 2)
            detections.append({
                "class_name": ent.entity_type,
                "confidence": confidence,
                "bbox": [x1, y1, x2, y2],
                "track_id": ent.entity_id,
            })
            surviving_entities.append(ent)

        self.entities = surviving_entities

        # CCTV timestamp and camera header OSD (On-Screen Display)
        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S")
        cv2.putText(frame, f"LIVE • {self.camera_id} [{self.camera_name}]", (16, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 255, 120), 1)
        cv2.putText(frame, f"{timestamp_str}.{int((now % 1) * 100):02d}", (16, self.height - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (220, 220, 220), 1)
        cv2.putText(frame, f"FPS: {self.fps} | MOTION: ACTIVE", (self.width - 170, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 220, 255), 1)

        return frame, detections
