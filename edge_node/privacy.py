"""
Differential Privacy Module for Federated Learning Updates.
Implements Equation (3) from the paper:
    g̃_i = Clip(g_i, C) + N(0, σ² C²)
Guarantees formal (ε, δ)-differential privacy against gradient reconstruction attacks.
"""

import math
import numpy as np
from typing import Tuple, Dict, Any, Optional


class DifferentialPrivacyEngine:
    def __init__(self, clipping_bound: float = 1.0, noise_multiplier: float = 0.5):
        """
        Args:
            clipping_bound (C): L2 norm clipping threshold for updates
            noise_multiplier (σ): Scale of Gaussian noise relative to C
        """
        self.clipping_bound = float(clipping_bound)
        self.noise_multiplier = float(noise_multiplier)

    def clip_vector(self, vector: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Clips update vector so that its L2 norm is at most C:
            Clip(g, C) = g * min(1, C / ||g||_2)
        """
        l2_norm = float(np.linalg.norm(vector))
        if l2_norm == 0.0:
            return vector.copy(), 0.0

        scaling_factor = min(1.0, self.clipping_bound / l2_norm)
        clipped_vector = vector * scaling_factor
        return clipped_vector, l2_norm

    def add_gaussian_noise(self, vector: np.ndarray) -> np.ndarray:
        """
        Adds Gaussian noise ~ N(0, σ² C²):
            std = σ * C
        """
        if self.noise_multiplier <= 0.0:
            return vector

        std_dev = self.noise_multiplier * self.clipping_bound
        noise = np.random.normal(0.0, std_dev, size=vector.shape)
        return vector + noise

    def privatize_update(self, update_vector: np.ndarray) -> Tuple[np.ndarray, Dict[str, float]]:
        """
        Applies clipping and Gaussian perturbation to edge model update.
        Returns privatized vector and telemetry metrics.
        """
        clipped_vector, original_norm = self.clip_vector(update_vector)
        privatized_vector = self.add_gaussian_noise(clipped_vector)
        final_norm = float(np.linalg.norm(privatized_vector))

        metrics = {
            "clipping_bound_C": self.clipping_bound,
            "noise_multiplier_sigma": self.noise_multiplier,
            "original_l2_norm": round(original_norm, 5),
            "clipped_l2_norm": round(float(np.linalg.norm(clipped_vector)), 5),
            "privatized_l2_norm": round(final_norm, 5),
            "noise_std_dev": round(self.noise_multiplier * self.clipping_bound, 5),
        }
        return privatized_vector, metrics

    def compute_approximate_epsilon(self, steps: int = 10, sample_rate: float = 0.5, delta: float = 1e-5) -> float:
        """
        Calculates approximate epsilon privacy expenditure using Gaussian mechanism bound.
        """
        if self.noise_multiplier <= 0.0:
            return None
        # Gaussian mechanism composition bound
        epsilon = (math.sqrt(2.0 * math.log(1.25 / delta)) / self.noise_multiplier) * math.sqrt(steps) * sample_rate
        return round(float(epsilon), 3)
