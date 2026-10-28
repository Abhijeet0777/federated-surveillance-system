"""
Database persistence layer supporting MongoDB with automatic local fallback.
Stores surveillance alerts, camera metadata, device health telemetry,
and federated learning rounds.
"""

import time
import json
import sqlite3
import os
from typing import List, Dict, Any, Optional

DB_DIR = os.path.dirname(os.path.abspath(__file__))
SQLITE_PATH = os.path.join(DB_DIR, "surveillance_local.db")


class DatabaseManager:
    def __init__(self, mongo_uri: Optional[str] = None):
        self.mongo_client = None
        self.mongo_db = None
        self.is_mongo = False

        # Attempt MongoDB connection if pymongo is installed
        try:
            import pymongo
            uri = mongo_uri or os.getenv("MONGO_URI", "mongodb://localhost:27017")
            client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=800)
            client.server_info()  # triggers exception if cannot connect
            self.mongo_client = client
            self.mongo_db = client["surveillance_system"]
            self.is_mongo = True
            print("[Database] Successfully connected to live MongoDB server.")
        except Exception:
            # Fall back to SQLite local store
            self.is_mongo = False
            self._init_sqlite()
            print(f"[Database] Using SQLite fallback store at: {SQLITE_PATH}")

    def _init_sqlite(self):
        conn = sqlite3.connect(SQLITE_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                alert_id TEXT PRIMARY KEY,
                camera_id TEXT,
                timestamp REAL,
                event_type TEXT,
                severity TEXT,
                risk_score REAL,
                object_class TEXT,
                confidence REAL,
                bbox TEXT,
                description TEXT,
                explanation_map_id TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS fl_rounds (
                round INTEGER PRIMARY KEY,
                strategy TEXT,
                latency_ms REAL,
                average_loss REAL,
                estimated_accuracy REAL,
                data_json TEXT,
                timestamp REAL
            )
        """)
        conn.commit()
        conn.close()

    def insert_alert(self, alert_dict: Dict[str, Any]):
        if self.is_mongo:
            self.mongo_db.alerts.insert_one(alert_dict.copy())
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            c = conn.cursor()
            c.execute("""
                INSERT OR REPLACE INTO alerts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                alert_dict["alert_id"],
                alert_dict["camera_id"],
                alert_dict["timestamp"],
                alert_dict["event_type"],
                alert_dict["severity"],
                alert_dict["risk_score"],
                alert_dict["object_class"],
                alert_dict["confidence"],
                json.dumps(alert_dict["bbox"]),
                alert_dict["description"],
                alert_dict.get("explanation_map_id", "")
            ))
            conn.commit()
            conn.close()

    def get_recent_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        if self.is_mongo:
            cursor = self.mongo_db.alerts.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
            return list(cursor)
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT ?", (limit,))
            rows = c.fetchall()
            alerts = []
            for r in rows:
                item = dict(r)
                item["bbox"] = json.loads(item["bbox"])
                alerts.append(item)
            conn.close()
            return alerts

    def insert_round(self, round_summary: Dict[str, Any]):
        if self.is_mongo:
            self.mongo_db.fl_rounds.insert_one(round_summary.copy())
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            c = conn.cursor()
            c.execute("""
                INSERT OR REPLACE INTO fl_rounds VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                round_summary["round"],
                round_summary["strategy"],
                round_summary["latency_ms"],
                round_summary["average_loss"],
                round_summary["estimated_accuracy"],
                json.dumps(round_summary),
                round_summary["timestamp"]
            ))
            conn.commit()
            conn.close()

    def get_rounds(self, limit: int = 30) -> List[Dict[str, Any]]:
        if self.is_mongo:
            cursor = self.mongo_db.fl_rounds.find({}, {"_id": 0}).sort("round", -1).limit(limit)
            return list(cursor)
        else:
            conn = sqlite3.connect(SQLITE_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT data_json FROM fl_rounds ORDER BY round ASC LIMIT ?", (limit,))
            rows = c.fetchall()
            rounds = [json.loads(r["data_json"]) for r in rows]
            conn.close()
            return rounds


db_manager = DatabaseManager()
