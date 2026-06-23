#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"

cleanup() {
    echo ""
    echo "Shutting down services..."
    [ -n "${BACKEND_PID:-}" ] && kill "$BACKEND_PID" 2>/dev/null && echo "  Backend (PID $BACKEND_PID) stopped"
    [ -n "${FRONTEND_PID:-}" ] && kill "$FRONTEND_PID" 2>/dev/null && echo "  Frontend (PID $FRONTEND_PID) stopped"
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "============================================"
echo "  AI Detector & Humanizer — Starting"
echo "============================================"
echo ""

if [ ! -d "$BACKEND_DIR/.venv" ]; then
    echo "ERROR: Backend not set up. Run ./setup.sh first."
    exit 1
fi

echo "[1/2] Starting backend API server (port $BACKEND_PORT)..."
fuser -k "$BACKEND_PORT"/tcp 2>/dev/null || true
cd "$BACKEND_DIR"
uv run ai-humanizer-api > /tmp/ai-humanizer-backend.log 2>&1 &
BACKEND_PID=$!

echo "  Waiting for backend to be ready (model downloads may take a few minutes)..."
echo "  Check progress: tail -f /tmp/ai-humanizer-backend.log"
for i in $(seq 1 600); do
    if curl -sf "http://localhost:$BACKEND_PORT/health" > /dev/null 2>&1; then
        echo "  Backend ready (${i}s)"
        break
    fi
    if [ "$i" -eq 600 ]; then
        echo "  ERROR: Backend failed to start within 10 minutes. Check /tmp/ai-humanizer-backend.log"
        kill "$BACKEND_PID" 2>/dev/null
        exit 1
    fi
    sleep 1
done

echo "  Backend PID: $BACKEND_PID"
echo "  Health:      http://localhost:$BACKEND_PORT/health"
echo "  API docs:    http://localhost:$BACKEND_PORT/docs"
echo ""

echo "[2/2] Starting frontend dev server (port $FRONTEND_PORT)..."
fuser -k "$FRONTEND_PORT"/tcp 2>/dev/null || true
cd "$FRONTEND_DIR"
./node_modules/.bin/next dev --port "$FRONTEND_PORT" &
FRONTEND_PID=$!

echo "  Frontend PID: $FRONTEND_PID"
echo "  URL:          http://localhost:$FRONTEND_PORT"
echo ""

echo "────────────────────────────────────────────"
echo "  Press Ctrl+C to stop all services"
echo "────────────────────────────────────────────"

wait
