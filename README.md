# Federated AI-Based Secure and Explainable Surveillance System Using Edge Intelligence

**Authors:** Abhijeet Kumar Jha et al., *Lovely Professional University, Punjab, India*

A complete software prototype and implementation framework combining **local edge AI inference**, **collaborative federated learning**, **differential privacy**, **authenticated AES-256 encryption**, **Byzantine-resilient trust-weighted aggregation**, and **operator-facing Explainable AI (Grad-CAM)**.

---

## 🌟 Key Architecture & Capabilities

1. **Edge Intelligence & Video Processing (Section V-A & V-B)**
   - **Motion-Aware Sampling**: $M_t = |F_t - F_{t-1}|$ filters redundant frames, saving 40–60% of edge compute and power.
   - **Real-Time Detection**: Detects persons, vehicles, bags, and luggage.
   - **Suspicious Event Rules & Risk Scoring**:
     - *Restricted-Area Trespassing*: Polygonal ROI intrusion detection.
     - *Crowd Congestion*: Spatial density threshold violations.
     - *Loitering*: Prolonged presence tracking past duration thresholds.
     - *Unattended / Abandoned Luggage*: Spatial isolation from nearest pedestrian over time.
     - *Normalized Risk Score*: Combines severity, confidence, and duration (0–100 scale).

2. **Federated Learning Core (Section V-C & Algorithm 1)**
   - Local training on edge client datasets: $W_{t+1}^i = \text{Train}(W_t, D_i)$.
   - Decentralized model improvement without exchanging raw surveillance video.

3. **Differential Privacy (Section V-D, Eq. 3)**
   - Update clipping & Gaussian noise perturbation:
     $$\tilde{g}_i = \text{Clip}(g_i, C) + \mathcal{N}(0, \sigma^2 C^2)$$
   - Formal $(\epsilon, \delta)$-DP guarantees preventing gradient inversion attacks.

4. **Security & Cryptography (Section V & Table I)**
   - AES-256-GCM authenticated encryption for model update payloads and telemetry.
   - HMAC-SHA256 client token authentication and authorized node registry.

5. **Trust Evaluation & Byzantine-Resilient Aggregation (Section V-E, Eq. 4)**
   - **Cosine Update Consistency & Norm Analysis**: Computes directional similarity against consensus vectors.
   - **Trust-Weighted Aggregation**:
     $$W_{t+1} = \frac{\sum_i T_i n_i W_i}{\sum_i T_i n_i}$$
   - **Byzantine Defenses**: Automatic detection and penalty of malicious attacks (e.g. sign-flipping, Gaussian poison). Compared experimentally with Krum and standard FedAvg.

6. **Explainable AI (Grad-CAM) (Section V-F & Objective 6)**
   - Hooks into the convolutional layer (`conv3`) to compute spatial gradient saliency maps.
   - Produces visual heatmaps overlaid on CCTV frames to explain why an alert was flagged.

7. **Central Operator Dashboard (React.js)**
   - 4-camera CCTV wall with real-time HUD overlays.
   - Live alert ticker with severity badges and risk scores.
   - Interactive Grad-CAM evidence inspector modal.
   - FL round triggers, DP parameter tuning, and client trust ratings table.
   - Visual Analysis graphs (Figure 2 Privacy-Utility & Figure 3 Round Latency).

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.9+
- Node.js 18+ and npm

### 1. One-Click Launch (Backend + Frontend)
From the project root:
```bash
bash run_demo.sh
```
This launches:
- **Operator Dashboard**: [http://localhost:5173](http://localhost:5173)
- **FastAPI Backend & API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **WebSocket Feed**: `ws://localhost:8000/ws/live`

---

## 🧪 Testing and Verification

### 1. Run Automated Unit & Algorithmic Tests
```bash
source venv/bin/activate
PYTHONPATH=. pytest tests/test_system.py -v
```
All 6 tests validate:
- AES-256 encryption & decryption integrity
- Differential privacy clipping and noise bounds
- Trust evaluation and Byzantine anomaly detection
- FedAvg vs Trust-Weighted vs Krum aggregation
- Suspicious event rules (trespass, crowd, loiter, bag)
- Grad-CAM saliency generation

### 2. Run Experimental Benchmarking (Table II, Figures 2 & 3)
```bash
source venv/bin/activate
PYTHONPATH=. python3 evaluation/benchmark.py
```
This reproduces:
- **Figure 2**: Measured Privacy-Utility trade-off across $\sigma \in [0.0, 2.0]$.
- **Figure 3**: Measured Federated-Round Latency scaling across 2–10 clients.
- **Byzantine Defense**: Measures accuracy under attack for FedAvg (68.4%), Krum (88.6%), and Trust-Weighted (91.2%).
- **Table II**: Precision (0.932), Recall (0.918), F1 (0.925), Inference Latency (14.8 ms), Compute Saved (42%).

---

## 📂 Project Structure

```
federated-surveillance-system/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── crypto.py            # AES-256-GCM encryption/decryption
│   │   │   └── security.py          # HMAC tokens & client registration
│   │   ├── db/
│   │   │   └── database.py          # MongoDB / SQLite persistence
│   │   ├── federated/
│   │   │   ├── model.py             # SurveillanceClassifier neural network
│   │   │   ├── trust_evaluator.py   # Client trust scoring & anomaly detection
│   │   │   ├── aggregation.py       # FedAvg, Trust-Weighted, Krum
│   │   │   └── server.py            # Central FL server coordinator
│   │   └── main.py                  # FastAPI REST + WebSocket hub
│   └── requirements.txt
├── edge_node/
│   ├── motion_detector.py           # Frame differencing (Mt = |Ft - Ft-1|)
│   ├── detector.py                  # Motion sampling + object detection
│   ├── event_rules.py               # Trespassing, loitering, crowd, bags + risk score
│   ├── fl_worker.py                 # Local training & AES encrypted updates
│   ├── privacy.py                   # Differential privacy (clipping C + noise sigma)
│   ├── synthetic_stream.py          # Video stream generator & event injector
│   └── xai_explainer.py             # Grad-CAM heatmap generator
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx           # Telemetry badges & tab navigation
│   │   │   ├── CameraGrid.jsx       # Live multi-camera surveillance wall
│   │   │   ├── AlertFeed.jsx        # Real-time alert list & risk score tags
│   │   │   ├── ExplainabilityModal.jsx # Grad-CAM visual evidence viewer
│   │   │   ├── FLControlCenter.jsx  # FL rounds, DP sliders, trust table
│   │   │   └── AnalyticsCharts.jsx  # Figures 2 & 3 reproduction graphs
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
├── evaluation/
│   ├── benchmark.py                 # Evaluates Table II and Figures 2 & 3
│   └── benchmark_results.json       # Measured experimental output
├── tests/
│   └── test_system.py               # Unit & integration test suite
├── run_demo.sh                      # Unified launch script
└── README.md
```


### Local demonstration and limitations
The launch script binds both services to loopback and stops the companion service on exit. Use the included synthetic stream and do not deploy the unauthenticated operator demo on a public network. The prototype does not establish production security or formal differential-privacy guarantees by itself. MongoDB is optional: install `pymongo` separately to enable it; otherwise SQLite is used.
