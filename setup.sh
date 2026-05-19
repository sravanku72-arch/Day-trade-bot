#!/usr/bin/env bash
# ═══════════════════════════════════════════
# DayTrader Bot — Setup & Launch Script
# ═══════════════════════════════════════════
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}
╔═══════════════════════════════════╗
║       DayTrader Bot v1.0          ║
║   Automated Paper Trading System  ║
╚═══════════════════════════════════╝${NC}"

# ── Backend ──────────────────────────────
echo -e "\n${GREEN}[1/4] Setting up Python backend...${NC}"
cd "$BACKEND"

# Create venv if needed
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Backend dependencies installed${NC}"

# ── Frontend ─────────────────────────────
echo -e "\n${GREEN}[2/4] Installing frontend dependencies...${NC}"
cd "$FRONTEND"
npm install --silent
echo -e "${GREEN}✓ Frontend dependencies installed${NC}"

# ── Launch ───────────────────────────────
echo -e "\n${GREEN}[3/4] Starting backend (FastAPI on :8000)...${NC}"
cd "$BACKEND"
source .venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
sleep 2

echo -e "\n${GREEN}[4/4] Starting frontend (Vite on :5173)...${NC}"
cd "$FRONTEND"
npm run dev &
FRONTEND_PID=$!
sleep 2

echo -e "\n${YELLOW}
══════════════════════════════════════════
 ✅  DayTrader Bot is running!
──────────────────────────────────────────
  Dashboard:  http://localhost:5173
  API Docs:   http://localhost:8000/docs
  WS:         ws://localhost:8000/ws
══════════════════════════════════════════
  Press Ctrl+C to stop all services
${NC}"

# Cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}Shutting down...${NC}"
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 0
}
trap cleanup SIGINT SIGTERM

wait
