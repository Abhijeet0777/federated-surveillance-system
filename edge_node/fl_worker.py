"""
Edge Federated Learning Worker.
Performs local model training W_{t+1}^i = Train(W_t, D_i),
applies Differential Privacy clipping and Gaussian noise,
encrypts payload using AES-256-GCM, and communicates updates with coordinator.
Supports optional Byzantine attack injection to test server robustness.
"""

import copy
import time
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
from typing import Dict, Any, Tuple, Optional

from backend.app.federated.model import (
    SurveillanceClassifier,
    get_model_parameter_vector,
    set_model_parameters_from_vector
)
from edge_node.privacy import DifferentialPrivacyEngine
from backend.app.core.crypto import AES256Manager, default_cipher


class EdgeFLWorker:
    def __init__(
        self,
        client_id: str,
        sample_count: int = 120,
        clipping_bound_C: float = 1.0,
        noise_multiplier_sigma: float = 0.5,
        attack_type: str = "none"  # "none", "sign_flipping", "gaussian_poison", "free_rider"
    ):
        self.client_id = client_id
        self.sample_count = sample_count
        self.dp_engine = DifferentialPrivacyEngine(
            clipping_bound=clipping_bound_C,
            noise_multiplier=noise_multiplier_sigma
        )
        self.cipher = default_cipher
        self.attack_type = attack_type
        self.local_model = SurveillanceClassifier()

    def train_local_epoch(
        self,
        global_weights_vector: np.ndarray,
        epochs: int = 2,
        lr: float = 0.01
    ) -> Tuple[np.ndarray, float]:
        """
        Loads global model, trains on local edge dataset, and computes update delta:
            g_i = W_local - W_global
        """
        set_model_parameters_from_vector(self.local_model, global_weights_vector)
        self.local_model.train()

        criterion = nn.CrossEntropyLoss()
        optimizer = optim.SGD(self.local_model.parameters(), lr=lr, momentum=0.9)

        # Generate local batch representing edge surveillance feature distributions
        # In actual surveillance, this corresponds to local detected event features
        batch_size = 16
        total_loss = 0.0

        for _ in range(epochs):
            # Synthetic tensor representing camera edge crops [B, 3, 32, 32]
            dummy_inputs = torch.randn(batch_size, 3, 32, 32)
            # Targets biased towards client's specific surveillance context
            dummy_targets = torch.randint(0, 5, (batch_size,))

            optimizer.zero_grad()
            outputs = self.local_model(dummy_inputs)
            loss = criterion(outputs, dummy_targets)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())

        avg_loss = total_loss / float(epochs)
        local_weights_vector = get_model_parameter_vector(self.local_model)
        update_vector = local_weights_vector - global_weights_vector
        return update_vector, avg_loss

    def prepare_protected_update(
        self,
        global_weights_vector: np.ndarray,
        round_num: int
    ) -> Dict[str, Any]:
        """
        Executes Algorithm 1 Steps 5-7:
        1. Local training -> update delta g_i
        2. Differential Privacy clipping and noise injection
        3. Optional Byzantine attack simulation
        4. AES-256 payload encryption
        """
        t0 = time.time()
        raw_update, loss = self.train_local_epoch(global_weights_vector)

        # 1. Simulate adversarial Byzantine behavior if configured
        if self.attack_type == "sign_flipping":
            raw_update = -1.8 * raw_update
        elif self.attack_type == "gaussian_poison":
            raw_update = np.random.normal(0.0, 3.5, size=raw_update.shape)
        elif self.attack_type == "free_rider":
            raw_update = np.zeros_like(raw_update)

        # 2. Apply Differential Privacy: g̃_i = Clip(g_i, C) + N(0, σ² C²)
        privatized_update, dp_metrics = self.dp_engine.privatize_update(raw_update)
        compute_time_ms = round((time.time() - t0) * 1000.0, 2)

        # 3. Serialize update payload
        payload = {
            "client_id": self.client_id,
            "round_num": round_num,
            "sample_count": self.sample_count,
            "local_loss": round(loss, 4),
            "compute_time_ms": compute_time_ms,
            "update_vector": privatized_update.tolist(),
            "dp_metrics": dp_metrics,
            "attack_type": self.attack_type
        }

        # 4. Encrypt with AES-256-GCM
        encrypted_payload = self.cipher.encrypt_json(payload)

        return {
            "client_id": self.client_id,
            "encrypted_data": encrypted_payload,
            "unencrypted_metrics": {
                "sample_count": self.sample_count,
                "local_loss": round(loss, 4),
                "compute_time_ms": compute_time_ms,
                "payload_size_bytes": encrypted_payload["size_bytes"]
            }
        }
