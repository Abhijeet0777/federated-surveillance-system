"""
Comprehensive Unit and Integration Test Suite.
Verifies all algorithmic components from the paper:
1. AES-256-GCM authenticated encryption
2. Differential Privacy clipping & noise
3. Client trust evaluation & anomaly detection
4. FedAvg vs Trust-Weighted vs Krum aggregation
5. Suspicious event rules & risk scoring
6. Grad-CAM visual explanation overlay
"""

import numpy as np
import torch
import pytest

from backend.app.core.crypto import AES256Manager
from backend.app.core.security import SecurityManager
from backend.app.federated.model import SurveillanceClassifier, get_model_parameter_vector
from backend.app.federated.trust_evaluator import ClientTrustEvaluator
from backend.app.federated.aggregation import (
    aggregate_fedavg,
    aggregate_trust_weighted,
    aggregate_krum,
)
from edge_node.privacy import DifferentialPrivacyEngine
from edge_node.motion_detector import MotionDetector
from edge_node.event_rules import SuspiciousEventEngine, DetectionItem
from edge_node.xai_explainer import GradCAMExplainer


def test_aes256_encryption_and_integrity():
    cipher = AES256Manager()
    data = {"round": 5, "weights": [0.12, -0.45, 0.98], "client": "CAM_01"}
    encrypted = cipher.encrypt_json(data)

    assert "nonce" in encrypted
    assert "ciphertext" in encrypted

    # Decrypt and verify identical content
    decrypted = cipher.decrypt_json(encrypted)
    assert decrypted == data


def test_differential_privacy():
    # Clipping bound C = 1.0, noise multiplier sigma = 0.5
    dp = DifferentialPrivacyEngine(clipping_bound=1.0, noise_multiplier=0.5)
    # Vector with L2 norm > 1.0
    large_vec = np.array([2.0, 2.0, 2.0], dtype=np.float32)
    clipped, original_norm = dp.clip_vector(large_vec)

    assert original_norm > 1.0
    assert np.isclose(np.linalg.norm(clipped), 1.0, atol=1e-5)

    privatized, metrics = dp.privatize_update(large_vec)
    assert metrics["clipping_bound_C"] == 1.0
    assert len(privatized) == len(large_vec)


def test_trust_evaluation_and_byzantine_defense():
    evaluator = ClientTrustEvaluator()

    # Honest clients share similar gradient update direction
    base_grad = np.random.normal(0.5, 0.1, size=(50,)).astype(np.float32)
    honest_1 = base_grad + np.random.normal(0.0, 0.05, size=(50,)).astype(np.float32)
    honest_2 = base_grad + np.random.normal(0.0, 0.05, size=(50,)).astype(np.float32)

    # Malicious Byzantine client (sign-flipping attack)
    byzantine = -2.0 * base_grad

    updates = {
        "CAM_01": honest_1,
        "CAM_02": honest_2,
        "CAM_03_BYZ": byzantine
    }
    sample_counts = {"CAM_01": 100, "CAM_02": 100, "CAM_03_BYZ": 100}

    trust_scores, diagnostics = evaluator.evaluate_updates(updates, sample_counts)

    # Byzantine client must be penalized with significantly lower trust score
    assert trust_scores["CAM_03_BYZ"] < trust_scores["CAM_01"]
    assert diagnostics["CAM_03_BYZ"]["is_anomalous"] is True


def test_aggregation_methods():
    w1 = np.array([1.0, 1.0, 1.0], dtype=np.float32)
    w2 = np.array([2.0, 2.0, 2.0], dtype=np.float32)
    w_bad = np.array([-10.0, -10.0, -10.0], dtype=np.float32)

    weights = {"c1": w1, "c2": w2, "c_bad": w_bad}
    counts = {"c1": 10, "c2": 10, "c_bad": 10}
    trusts = {"c1": 1.0, "c2": 1.0, "c_bad": 0.01}  # Severely penalized

    # FedAvg gets corrupted by w_bad
    avg_fed = aggregate_fedavg(weights, counts)
    assert avg_fed[0] < 0.0

    # Trust-weighted resists corruption
    avg_trust = aggregate_trust_weighted(weights, counts, trusts)
    assert avg_trust[0] > 1.2  # Close to the honest average 1.5

    # Krum selects honest candidate
    krum_res, sel_id = aggregate_krum(weights, num_byzantine=1)
    assert sel_id in ("c1", "c2")


def test_suspicious_event_rules():
    engine = SuspiciousEventEngine(
        camera_id="CAM_TEST",
        restricted_zones=[[(100, 100), (300, 100), (300, 300), (100, 300)]],
        crowd_threshold=3
    )

    # Intruder inside restricted zone
    intruder = DetectionItem(
        class_name="person",
        confidence=0.95,
        bbox=[150, 150, 200, 250],
        track_id=1
    )
    alerts = engine.evaluate_frame_detections([intruder])
    assert len(alerts) >= 1
    assert alerts[0].event_type == "Restricted-Area Trespassing"
    assert alerts[0].risk_score >= 80.0


def test_gradcam_explanation():
    model = SurveillanceClassifier()
    explainer = GradCAMExplainer(model)

    dummy_frame = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
    blended, data_uri = explainer.explain_alert(
        dummy_frame,
        target_class_idx=1,
        bbox=[20, 20, 80, 80]
    )

    assert blended.shape == (224, 224, 3)
    assert data_uri.startswith("data:image/jpeg;base64,")
