#!/usr/bin/env bash
# AutoHunt — Start Script for Backend (FastAPI) and Frontend (Vite)
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🔍 Checking environment..."

# 1. Start Backend
echo "🚀 Starting Backend (FastAPI)..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python -m playwright install chromium --with-deps
else
    source .venv/bin/activate
fi

# Run backend in background
uvicorn autohunt.main:app --host 0.0.0.0 --port 8001 --reload &
BACKEND_PID=$!

# 2. Start Frontend
echo "🚀 Starting Frontend (Vite)..."
cd autohunt-web
if [ ! -d "node_modules" ]; then
    npm install
fi

# Run frontend in background
VITE_API_BASE_URL="http://localhost:8001/api/v1" npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ AutoHunt is running!"
echo "   - Backend API: http://localhost:8001/docs"
echo "   - Frontend UI: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop both services."

# Wait for Ctrl+C
cleanup() {
    echo ""
    echo "👋 Stopping services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
    echo "Done."
    exit
}

trap cleanup INT TERM

# Keep script alive
wait
