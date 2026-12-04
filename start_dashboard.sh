#!/bin/bash
cd "$(dirname "$0")" || exit 1
PORT="${1:-8080}"
kill $(lsof -ti:"$PORT") 2>/dev/null
nohup uvicorn app.main:app --host 0.0.0.0 --port "$PORT" > /tmp/dashboard.log 2>&1 &
echo "Dashboard started on http://localhost:$PORT (PID: $!)"
