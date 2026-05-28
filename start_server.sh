#!/bin/bash
# Report Agent Backend Startup Script
# Usage: ./start_server.sh [--mock] [-p 8000]

set -e

MOCK_MODE=false
PORT=8000

while [[ $# -gt 0 ]]; do
  case $1 in
    --mock)
      MOCK_MODE=true
      shift
      ;;
    -p|--port)
      PORT="$2"
      shift 2
      ;;
    *)
      echo "Unknown option: $1"
      exit 1
      ;;
  esac
done

export PYTHONPATH=src
if [ "$MOCK_MODE" = true ]; then
  export MOCK_MODE=true
  echo "[INFO] Mock mode enabled"
fi

echo "[INFO] Starting Report Agent API on port $PORT..."
python -m uvicorn report_agent.api.server:app --host 0.0.0.0 --port "$PORT" --reload
