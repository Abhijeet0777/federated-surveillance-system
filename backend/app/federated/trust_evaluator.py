"""
Trust Evaluation Engine for Federated Edge Nodes.
Section V-E:
Evaluates client update consistency, gradient norm anomalies,
and historical reliability to compute trust score T_i in [0, 1].
Protects the global model against Byzantine attacks and poison updates.
"""

import numpy as np
from typing import Dict, List, Tuple, Any


class ClientTrustEvaluator:
    def __init__(self, history_decay: float = 0.7, min_trust: float = 0.05, anomaly_threshold: float = 0.35):
        """
        Args:
            history_decay (α): Weight for historical trust memory
            min_trust: Baseline minimal trust score
            anomaly_threshold: Score below which a client update is flagged as Byzantine
        """
        self.history_decay = history_decay
        self.min_trust = min_trust
        self.anomaly_threshold = anomaly_threshold
        # Stores historical trust scores for each registered client
        self.client_trust_scores: Dict[str, float] = {}
        # Stores historical flags and statistics
        self.client_history: Dict[str, List[Dict[str, Any]]] = {}

    def evaluate_updates(
        self,
        client_updates: Dict[str, np.ndarray],
        sample_counts: Dict[str, int]
    ) -> Tuple[Dict[str, float], Dict[str, Dict[str, Any]]]:
        """
        Evaluates a batch of client parameter updates for a federated round.

        Args:
            client_updates: Dict mapping client_id -> 1D flattened update vector
            sample_counts: Dict mapping client_id -> local sample count n_i

        Returns:
            trust_scores: Dict mapping client_id -> T_i in [min_trust, 1.0]
            diagnostics: Dict mapping client_id -> detailed evaluation metrics
        """
        client_ids = list(client_updates.keys())
        if not client_ids:
            return {}, {}

        if len(client_ids) == 1:
            cid = client_ids[0]
            self.client_trust_scores[cid] = self.client_trust_scores.get(cid, 1.0)
            return {cid: self.client_trust_scores[cid]}, {cid: {"cosine_sim": 1.0, "is_anomalous": False}}

        # 1. Compute consensus update direction using coordinate-wise median (Byzantine-resistant)
        stacked_vectors = np.vstack([client_updates[cid] for cid in client_ids])
        consensus_vector = np.median(stacked_vectors, axis=0)
        consensus_norm = np.linalg.norm(consensus_vector) + 1e-9

        # Compute median norm of updates
        norms = {cid: float(np.linalg.norm(client_updates[cid])) + 1e-9 for cid in client_ids}
        median_norm = float(np.median(list(norms.values()))) + 1e-9

        round_trust_scores: Dict[str, float] = {}
        diagnostics: Dict[str, Dict[str, Any]] = {}

        for cid in client_ids:
            vec = client_updates[cid]
            vec_norm = norms[cid]

            # 2. Update Consistency: Cosine similarity with consensus vector
            dot_product = float(np.dot(vec, consensus_vector))
            cosine_sim = dot_product / (vec_norm * consensus_norm)
            # Clip negative similarities (sign-flipping or orthogonal poisoning)
            direction_consistency = max(0.0, float(cosine_sim))

            # 3. Norm Anomaly Score: Penalize update scaling attacks
            norm_ratio = vec_norm / median_norm
            norm_score = float(np.exp(-0.5 * abs(np.log(max(1e-4, norm_ratio)))))

            # Round instantaneous quality score
            round_score = 0.7 * direction_consistency + 0.3 * norm_score

            # 4. Historical Reliability Update (Exponential Moving Average)
            prev_trust = self.client_trust_scores.get(cid, 1.0)
            new_trust = self.history_decay * prev_trust + (1.0 - self.history_decay) * round_score
            new_trust = float(np.clip(new_trust, self.min_trust, 1.0))
            self.client_trust_scores[cid] = new_trust

            is_anomalous = round_score < self.anomaly_threshold or cosine_sim < 0.1

            diag = {
                "cosine_similarity": round(float(cosine_sim), 4),
                "norm_ratio": round(norm_ratio, 3),
                "round_score": round(round_score, 4),
                "trust_score": round(new_trust, 4),
                "is_anomalous": bool(is_anomalous),
                "sample_count": sample_counts.get(cid, 1),
            }
            diagnostics[cid] = diag
            round_trust_scores[cid] = new_trust

            if cid not in self.client_history:
                self.client_history[cid] = []
            self.client_history[cid].append(diag)

        return round_trust_scores, diagnostics

    def get_client_trust(self, client_id: str) -> float:
        return self.client_trust_scores.get(client_id, 1.0)

    def reset(self):
        self.client_trust_scores.clear()
        self.client_history.clear()
