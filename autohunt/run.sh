#!/usr/bin/env bash
# AutoHunt — single script to install, start API and launch TUI
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🔍 Checking Python environment..."
if ! command -v python3 &>/dev/null; then
    echo "❌ Python3 not found. Please install Python 3.11+"
    exit 1
fi

# Install dependencies if needed
if [ ! -d ".venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv .venv
fi

source .venv/bin/activate

echo "📦 Installing dependencies..."
pip install -q -r requirements.txt

# Install Playwright browsers (only if not already installed)
python -m playwright install chromium --with-deps 2>/dev/null || true

echo ""
echo "🚀 Starting AutoHunt API on http://localhost:8000 ..."
echo "   API docs: http://localhost:8000/docs"
echo ""

# Start FastAPI in background
uvicorn autohunt.main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

# Wait for API to be ready
echo "⏳ Waiting for API..."
for i in {1..20}; do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        break
    fi
    sleep 1
done

echo "✅ API ready!"
echo ""
echo "🖥️  Launching AutoHunt TUI..."
echo ""

# Launch TUI
python -m autohunt.tui.app

# Cleanup: kill API when TUI exits
kill $API_PID 2>/dev/null || true
echo "👋 AutoHunt stopped."
