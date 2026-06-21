#!/bin/bash
set -e

BASE=/home/moustapha/Recommender-Engine/bank-advisor-mr

echo "[1/3] Starting FastAPI backend on port 8001..."
$HOME/anaconda3/bin/uvicorn main:app \
  --app-dir $BASE/backend \
  --host 0.0.0.0 --port 8001 \
  --log-level warning &
BACK_PID=$!
echo "  Backend PID=$BACK_PID"
sleep 3

echo "[2/3] Starting Voice Agent..."
$BASE/agent/.venv/bin/python $BASE/agent/main.py &
AGENT_PID=$!
echo "  Agent PID=$AGENT_PID"
sleep 5

echo ""
echo "[3/3] Status check:"
curl -s http://localhost:8001/health && echo " Backend ✅" || echo " Backend ❌"
curl -s http://localhost:7880 -o /dev/null && echo " LiveKit ✅" || echo " LiveKit ❌"
curl -s http://localhost:8880/v1/models -o /dev/null && echo " Whisper ✅" || echo " Whisper ❌"

echo ""
echo "All services running."
echo "PIDs: backend=$BACK_PID agent=$AGENT_PID"
echo ""
echo "Start frontend separately:"
echo "  cd $BASE/frontend && npm run dev"

# Keep script alive so processes stay up
wait
