"""
Central FastAPI Backend Server for Federated AI Surveillance System.
Provides REST APIs, WebSocket live telemetry streaming,
operator alert management, and federated learning orchestration.
"""

import asyncio
import time
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from edge_node.edge_client import EdgeClientNode
from backend.app.federated.server import federated_server
from backend.app.federated.aggregation import AggregationStrategy
from backend.app.db.database import db_manager


app = FastAPI(
    title="Federated AI Surveillance System API",
    description="Backend API for edge video analytics, federated learning, and explainable AI alerts.",
    version="1.0.0"
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# In-memory edge camera network
edge_cameras: Dict[str, EdgeClientNode] = {
    "CAM_01": EdgeClientNode("CAM_01", "Perimeter Entrance", [(360, 40), (620, 40), (620, 200), (360, 200)]),
    "CAM_02": EdgeClientNode("CAM_02", "Restricted Server Vault", [(280, 60), (590, 60), (590, 240), (280, 240)]),
    "CAM_03": EdgeClientNode("CAM_03", "Main Public Lobby", [(400, 80), (610, 80), (610, 260), (400, 260)]),
    "CAM_04": EdgeClientNode("CAM_04", "Logistics Loading Dock", [(300, 50), (600, 50), (600, 210), (300, 210)]),
}


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast_json(self, message: dict):
        stale = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for s in stale:
            self.disconnect(s)


ws_manager = ConnectionManager()


# Background edge video loop running at ~10 FPS
async def edge_streaming_loop():
    while True:
        try:
            frames_payload = {}
            new_alerts_payload = []

            for cam_id, camera in edge_cameras.items():
                frame_b64, alerts, telemetry = camera.process_tick()
                frames_payload[cam_id] = {
                    "image": frame_b64,
                    "telemetry": telemetry
                }
                for alert in alerts:
                    alert_dict = alert.model_dump()
                    new_alerts_payload.append(alert_dict)
                    db_manager.insert_alert(alert_dict)

            # Broadcast to active frontend operators
            if ws_manager.active_connections:
                packet = {
                    "type": "CAMERA_STREAM_UPDATE",
                    "timestamp": time.time(),
                    "frames": frames_payload,
                    "new_alerts": new_alerts_payload
                }
                await ws_manager.broadcast_json(packet)

        except Exception as e:
            print(f"[Loop Error]: {e}")

        await asyncio.sleep(0.1)  # ~10 FPS


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(edge_streaming_loop())
    print("[Server] Edge streaming task initialized.")


@app.get("/api/health")
def get_health():
    return {
        "status": "ONLINE",
        "service": "Federated AI Surveillance Backend",
        "timestamp": time.time(),
        "active_cameras": len(edge_cameras),
        "fl_round": federated_server.current_round,
        "database": "MongoDB" if db_manager.is_mongo else "SQLite Local Fallback"
    }


@app.get("/api/cameras")
def get_cameras():
    data = []
    for cam_id, cam in edge_cameras.items():
        stats = cam.detector.motion_detector.get_stats()
        data.append({
            "camera_id": cam.camera_id,
            "camera_name": cam.camera_name,
            "restricted_polygon": cam.stream.restricted_polygon,
            "compute_saved_percent": stats["compute_saved_percent"],
            "total_alerts": len(cam.recent_alerts),
            "status": "STREAMING"
        })
    return data


@app.get("/api/cameras/{camera_id}/frame")
def get_camera_frame(camera_id: str):
    if camera_id not in edge_cameras:
        raise HTTPException(status_code=404, detail="Camera not found")
    cam = edge_cameras[camera_id]
    return {
        "camera_id": camera_id,
        "frame": cam.latest_frame_base64
    }


class InjectRequest(BaseModel):
    event_type: str  # "trespassing", "crowd", "abandoned_bag"


@app.post("/api/cameras/{camera_id}/inject")
def inject_event(camera_id: str, req: InjectRequest):
    if camera_id not in edge_cameras:
        raise HTTPException(status_code=404, detail="Camera not found")
    edge_cameras[camera_id].trigger_simulation_event(req.event_type)
    return {
        "status": "SUCCESS",
        "message": f"Injected event '{req.event_type}' into {camera_id}"
    }


@app.get("/api/alerts")
def get_alerts(limit: int = 50):
    return db_manager.get_recent_alerts(limit=limit)


@app.get("/api/alerts/{alert_id}/explanation")
def get_alert_explanation(alert_id: str):
    # Search across camera explanation caches
    for cam in edge_cameras.values():
        if alert_id in cam.explanation_cache:
            return {
                "alert_id": alert_id,
                "found": True,
                "explanation_image": cam.explanation_cache[alert_id]
            }
    raise HTTPException(status_code=404, detail="Explanation visual for alert not found")


class FLRoundRequest(BaseModel):
    strategy: Optional[str] = AggregationStrategy.TRUST_WEIGHTED
    clipping_bound_C: Optional[float] = 1.0
    noise_multiplier_sigma: Optional[float] = 0.5


@app.post("/api/federated/round")
def run_fl_round(req: FLRoundRequest):
    federated_server.set_clipping_and_noise(req.clipping_bound_C, req.noise_multiplier_sigma)
    round_result = federated_server.execute_round(strategy_override=req.strategy)
    db_manager.insert_round(round_result)
    return round_result


@app.get("/api/federated/status")
def get_fl_status():
    summary = federated_server.get_summary()
    client_trusts = {
        cid: federated_server.trust_evaluator.get_client_trust(cid)
        for cid in federated_server.workers
    }
    client_attacks = {
        cid: federated_server.workers[cid].attack_type
        for cid in federated_server.workers
    }
    return {
        **summary,
        "client_trusts": client_trusts,
        "client_attacks": client_attacks,
    }


class AttackConfigRequest(BaseModel):
    client_id: str
    attack_type: str  # "none", "sign_flipping", "gaussian_poison", "free_rider"


@app.post("/api/federated/set-attack")
def set_client_attack(req: AttackConfigRequest):
    if req.client_id not in federated_server.workers:
        raise HTTPException(status_code=404, detail="Worker client not found")
    federated_server.set_worker_attack(req.client_id, req.attack_type)
    return {
        "status": "SUCCESS",
        "client_id": req.client_id,
        "attack_type": req.attack_type
    }


@app.get("/api/federated/history")
def get_fl_history():
    return federated_server.round_history


@app.get("/api/telemetry")
def get_system_telemetry():
    total_saved = [cam.detector.motion_detector.get_stats()["compute_saved_percent"] for cam in edge_cameras.values()]
    avg_saved = round(sum(total_saved) / len(total_saved), 1) if total_saved else 0.0
    return {
        "average_compute_saved_percent": avg_saved,
        "active_edge_nodes": len(edge_cameras),
        "total_fl_rounds": federated_server.current_round,
        "network_security": "AES-256-GCM + Token Auth",
        "explainability": "Grad-CAM Enabled"
    }


@app.get("/api/benchmark/results")
def get_benchmark_results():
    import os
    bench_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "evaluation", "benchmark_results.json")
    if os.path.exists(bench_path):
        import json
        with open(bench_path) as f:
            return json.load(f)
    return {"status": "NOT_GENERATED"}


@app.websocket("/ws/live")
async def websocket_live_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, listen for ping or client messages
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
