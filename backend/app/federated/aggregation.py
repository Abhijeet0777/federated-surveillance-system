"""
Federated Learning Aggregation Strategies.
Implements:
1. Conventional FedAvg (Baseline, McMahan et al. 2017)
2. Trust-Weighted Robust Aggregation (Equation 4: W_{t+1} = sum(T_i * n_i * W_i) / sum(T_i * n_i))
3. Krum Byzantine-Resilient Aggregation (Blanchard et al., NeurIPS 2017)
"""

import numpy as np
from typing import Dict, List, Tuple, Optional


class AggregationStrategy:
    FEDAVG = "FedAvg"
    TRUST_WEIGHTED = "TrustWeighted"
    KRUM = "Krum"


def aggregate_fedavg(
    client_weights: Dict[str, np.ndarray],
    sample_counts: Dict[str, int]
) -> np.ndarray:
    """
    Standard Federated Averaging:
        W_{t+1} = sum( (n_i / N) * W_i )
    """
    client_ids = list(client_weights.keys())
    if not client_ids:
        raise ValueError("Cannot aggregate empty client weights.")

    total_samples = sum(sample_counts.get(cid, 1) for cid in client_ids)
    aggregated_vector = np.zeros_like(client_weights[client_ids[0]], dtype=np.float64)

    for cid in client_ids:
        weight = sample_counts.get(cid, 1) / float(total_samples)
        aggregated_vector += weight * client_weights[cid]

    return aggregated_vector.astype(np.float32)


def aggregate_trust_weighted(
    client_weights: Dict[str, np.ndarray],
    sample_counts: Dict[str, int],
    trust_scores: Dict[str, float]
) -> np.ndarray:
    """
    Trust-Aware Aggregation (Equation 4):
        W_{t+1} = sum( T_i * n_i * W_i ) / sum( T_i * n_i )
    Downweights or neutralizes malicious or low-quality edge clients.
    """
    client_ids = list(client_weights.keys())
    if not client_ids:
        raise ValueError("Cannot aggregate empty client weights.")

    weighted_sum = np.zeros_like(client_weights[client_ids[0]], dtype=np.float64)
    total_effective_weight = 0.0

    for cid in client_ids:
        t_i = max(1e-4, float(trust_scores.get(cid, 1.0)))
        n_i = float(sample_counts.get(cid, 1))
        eff_weight = t_i * n_i

        weighted_sum += eff_weight * client_weights[cid]
        total_effective_weight += eff_weight

    if total_effective_weight == 0.0:
        return aggregate_fedavg(client_weights, sample_counts)

    aggregated_vector = weighted_sum / total_effective_weight
    return aggregated_vector.astype(np.float32)


def aggregate_krum(
    client_weights: Dict[str, np.ndarray],
    num_byzantine: int = 1
) -> Tuple[np.ndarray, str]:
    """
    Krum Byzantine-Resilient Aggregation (Blanchard et al., 2017).
    Selects the client vector that is closest to its m - f - 2 neighbors in L2 distance.

    Returns:
        aggregated_vector: Selected resilient vector
        selected_client_id: Client ID whose update was selected
    """
    client_ids = list(client_weights.keys())
    m = len(client_ids)
    if m <= 2:
        # Fall back to coordinate median if client pool is too small for standard Krum bounds
        stacked = np.vstack([client_weights[cid] for cid in client_ids])
        return np.median(stacked, axis=0).astype(np.float32), client_ids[0]

    f = min(num_byzantine, max(0, (m - 3) // 2))
    # Number of neighbors to sum distances to
    nb_neighbors = max(1, m - f - 2)

    # Compute pairwise Euclidean distance matrix
    dist_matrix = np.zeros((m, m), dtype=np.float64)
    for i in range(m):
        for j in range(i + 1, m):
            d = float(np.linalg.norm(client_weights[client_ids[i]] - client_weights[client_ids[j]]))
            dist_matrix[i, j] = d
            dist_matrix[j, i] = d

    # For each client, sum distances to its closest nb_neighbors
    scores = []
    for i in range(m):
        row_distances = np.sort(dist_matrix[i])
        # Skip distance to self (index 0 is 0.0)
        closest_sum = np.sum(row_distances[1 : nb_neighbors + 1])
        scores.append(closest_sum)

    best_idx = int(np.argmin(scores))
    selected_cid = client_ids[best_idx]
    return client_weights[selected_cid].copy().astype(np.float32), selected_cid
