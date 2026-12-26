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

# 2. Check frontend dependencies before launching either service
if [ ! -x "frontend/node_modules/.bin/vite" ]; then
    echo "Frontend dependencies missing. Run: cd frontend && npm ci"
    exit 1
fi

# Start Backend Server
echo "[2/3] Launching FastAPI Backend & Edge Coordinator on http://localhost:8000 ..."
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# 3. Launch Frontend React Dashboard
echo "[3/3] Launching React Surveillance Dashboard on http://localhost:5173 ..."
(cd frontend && exec ./node_modules/.bin/vite --host 127.0.0.1 --strictPort) &
FRONTEND_PID=$!

cleanup() {
    echo ""
    echo "Shutting down servers..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
    echo "Services stopped."
}

trap cleanup EXIT
trap 'exit 130' SIGINT
trap 'exit 143' SIGTERM

echo "========================================================================"
echo " Services launched; allow startup to finish before opening the dashboard."
echo " • Operator Dashboard:  http://localhost:5173"
echo " • FastAPI REST / Docs: http://localhost:8000/docs"
echo " • WebSocket Stream:   ws://localhost:8000/ws/live"
echo " Press Ctrl+C at any time to shut down."
echo "========================================================================"

# Poll both children rather than waiting on one while the other has failed.
# This is compatible with macOS Bash 3 (which lacks wait -n).
while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$FRONTEND_PID" 2>/dev/null; do
    sleep 1
done
if ! kill -0 "$BACKEND_PID" 2>/dev/null; then wait "$BACKEND_PID"; else wait "$FRONTEND_PID"; fi
