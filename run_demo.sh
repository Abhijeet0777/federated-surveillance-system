#!/usr/bin/env bash

# ==============================================================================
# Federated AI-Based Secure and Explainable Surveillance System
# One-Click Launch Script
# ==============================================================================

set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

echo "========================================================================"
echo " Starting Federated AI-Based Secure & Explainable Surveillance System"
echo "========================================================================"

# 1. Activate Python Virtual Environment
if [ -d "venv" ]; then
    echo "[1/3] Activating Python virtual environment..."
    source venv/bin/activate
else
    echo "Virtual environment not found! Please run: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

export PYTHONPATH="$DIR"

# 2. Check and start Backend Server
echo "[2/3] Launching FastAPI Backend & Edge Coordinator on http://localhost:8000 ..."
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# 3. Launch Frontend React Dashboard
echo "[3/3] Launching React Surveillance Dashboard on http://localhost:5173 ..."
cd frontend
npm run dev -- --host &
FRONTEND_PID=$!
cd ..

cleanup() {
    echo ""
    echo "Shutting down servers..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    echo "Services stopped cleanly."
    exit 0
}

trap cleanup SIGINT SIGTERM

echo "========================================================================"
echo " ✅ SYSTEM ONLINE AND STREAMING!"
echo " • Operator Dashboard:  http://localhost:5173"
echo " • FastAPI REST / Docs: http://localhost:8000/docs"
echo " • WebSocket Stream:   ws://localhost:8000/ws/live"
echo " Press Ctrl+C at any time to shut down."
echo "========================================================================"

wait $BACKEND_PID $FRONTEND_PID
