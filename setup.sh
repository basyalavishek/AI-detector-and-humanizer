#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

echo "============================================"
echo "  AI Detector & Humanizer — Setup"
echo "============================================"
echo ""

echo "[1/3] Creating .env from .env.example (if missing)..."
if [ ! -f "$SCRIPT_DIR/.env" ]; then
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo "  Created .env from .env.example"
else
    echo "  .env already exists, skipping."
fi

echo ""
echo "[2/3] Setting up Python backend..."
cd "$BACKEND_DIR"
uv venv 2>/dev/null || true
uv sync
echo "  Backend ready."

echo ""
echo "[3/3] Installing frontend dependencies..."
cd "$FRONTEND_DIR"
npm install
echo "  Frontend ready."

echo ""
echo "============================================"
echo "  Setup complete! Run ./start.sh to launch."
echo "============================================"
