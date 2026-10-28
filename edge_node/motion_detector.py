"""
Motion-Aware Video Sampling for Edge Intelligence.
Implements Equation (1) from the paper:
    M_t = |F_t - F_{t-1}|
Filters redundant frames to reduce edge computation and power consumption.
"""

import numpy as np
import cv2
from typing import Tuple, Optional


class MotionDetector:
    def __init__(self, threshold: float = 0.015, blur_kernel: Tuple[int, int] = (21, 21), diff_threshold: int = 25):
        """
        Args:
            threshold: Minimum fraction of changed pixels to trigger detection (default: 1.5%)
            blur_kernel: Gaussian blur kernel to remove sensor noise
            diff_threshold: Pixel intensity difference threshold for binary delta
        """
        self.threshold = threshold
        self.blur_kernel = blur_kernel
        self.diff_threshold = diff_threshold
        self.prev_gray: Optional[np.ndarray] = None
        self.total_frames_processed = 0
        self.frames_dropped = 0

    def process_frame(self, frame: np.ndarray) -> Tuple[bool, float, np.ndarray]:
        """
        Analyzes a frame and returns whether motion exceeded the threshold.

        Returns:
            has_motion (bool): True if frame should be passed to detector
            motion_score (float): Fraction of pixels with significant motion (0.0 to 1.0)
            motion_mask (np.ndarray): Binary mask showing regions of motion
        """
        self.total_frames_processed += 1
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, self.blur_kernel, 0)

        if self.prev_gray is None:
            self.prev_gray = gray
            # Always process the first frame to establish baseline
            return True, 1.0, np.zeros_like(gray)

        # Compute M_t = |F_t - F_{t-1}|
        frame_diff = cv2.absdiff(self.prev_gray, gray)
        _, thresh = cv2.threshold(frame_diff, self.diff_threshold, 255, cv2.THRESH_BINARY)
        thresh = cv2.dilate(thresh, None, iterations=2)

        motion_pixels = np.count_nonzero(thresh)
        total_pixels = thresh.shape[0] * thresh.shape[1]
        motion_score = float(motion_pixels) / float(total_pixels)

        has_motion = motion_score >= self.threshold

        if not has_motion:
            self.frames_dropped += 1

        self.prev_gray = gray
        return has_motion, motion_score, thresh

    def get_stats(self) -> dict:
        efficiency = (
            (self.frames_dropped / self.total_frames_processed * 100.0)
            if self.total_frames_processed > 0 else 0.0
        )
        return {
            "total_frames": self.total_frames_processed,
            "frames_dropped": self.frames_dropped,
            "compute_saved_percent": round(efficiency, 2),
        }

    def reset(self):
        self.prev_gray = None
        self.total_frames_processed = 0
        self.frames_dropped = 0
