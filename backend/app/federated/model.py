"""
Surveillance Feature and Anomaly Classifier Neural Network.
Designed for edge federated learning and Grad-CAM visual explainability.
"""

import io
import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from typing import Dict, List, Tuple


class SurveillanceClassifier(nn.Module):
    """
    Convolutional Neural Network for Edge Surveillance Anomaly Classification.
    Classes:
        0: Normal / Routine Activity
        1: Restricted-Area Trespassing
        2: Crowd Congestion / Assembly
        3: Loitering Activity
        4: Unattended / Abandoned Object
    """
    CLASSES = ["Normal", "Trespassing", "Crowd Congestion", "Loitering", "Abandoned Object"]

    def __init__(self, num_classes: int = 5):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, padding=1)
        self.bn1 = nn.BatchNorm2d(32)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, padding=1)
        self.bn2 = nn.BatchNorm2d(64)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, padding=1)
        self.bn3 = nn.BatchNorm2d(128)

        self.pool = nn.MaxPool2d(2, 2)
        self.adaptive_pool = nn.AdaptiveAvgPool2d((4, 4))

        self.fc1 = nn.Linear(128 * 4 * 4, 128)
        self.dropout = nn.Dropout(0.3)
        self.fc2 = nn.Linear(128, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Block 1
        x = self.pool(F.relu(self.bn1(self.conv1(x))))
        # Block 2
        x = self.pool(F.relu(self.bn2(self.conv2(x))))
        # Block 3 (target layer for Grad-CAM)
        x = self.pool(F.relu(self.bn3(self.conv3(x))))

        x = self.adaptive_pool(x)
        x = torch.flatten(x, 1)
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        logits = self.fc2(x)
        return logits


def get_model_parameter_vector(model: nn.Module) -> np.ndarray:
    """Flattens all trainable parameters into a single 1D numpy vector."""
    vectors = []
    for param in model.parameters():
        vectors.append(param.detach().cpu().numpy().flatten())
    return np.concatenate(vectors)


def set_model_parameters_from_vector(model: nn.Module, flat_vector: np.ndarray):
    """Restores model parameters from a single 1D numpy vector."""
    offset = 0
    with torch.no_grad():
        for param in model.parameters():
            numel = param.numel()
            chunk = flat_vector[offset : offset + numel]
            param.copy_(torch.from_numpy(chunk).view(param.shape))
            offset += numel


def serialize_model_weights(model: nn.Module) -> bytes:
    """Serializes model state_dict to bytes for encryption and transit."""
    buffer = io.BytesIO()
    torch.save(model.state_dict(), buffer)
    return buffer.getvalue()


def deserialize_model_weights(model: nn.Module, raw_bytes: bytes):
    """Loads state_dict from bytes into model."""
    buffer = io.BytesIO(raw_bytes)
    state_dict = torch.load(buffer, map_location=torch.device("cpu"))
    model.load_state_dict(state_dict)
