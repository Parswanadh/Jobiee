#!/usr/bin/env bash
# Jobiee dashboard launcher: bash start_dashboard.sh [PORT]  (default 8080)
set -euo pipefail
cd "$(dirname "$0")" || exit 1

PORT="${1:-8080}"
case "$PORT" in
  ''|*[!0-9]*) echo "error: port must be numeric, got '$PORT'" >&2; exit 1;;
esac
LOG="/tmp/jobiee-dashboard-$PORT.log"

# Stop any previous server on this port (only if something is listening).
if command -v lsof >/dev/null 2>&1; then
  OLDPIDS="$(lsof -ti:"$PORT" 2>/dev/null || true)"
  if [ -n "$OLDPIDS" ]; then
    # shellcheck disable=SC2086
    kill $OLDPIDS 2>/dev/null || true
    sleep 1
  fi
fi

# shellcheck disable=SC1091
[ -f .venv/bin/activate ] && source .venv/bin/activate
nohup python -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" > "$LOG" 2>&1 &
echo "Dashboard starting on http://localhost:$PORT (PID: $!, log: $LOG)"

# Health check: only claim success once it actually serves.
for _ in $(seq 1 20); do
  if curl -fs -o /dev/null "http://127.0.0.1:$PORT/" --max-time 2 2>/dev/null; then
    echo "Dashboard is up: http://localhost:$PORT"
    exit 0
  fi
  sleep 1
done
echo "Dashboard failed to start — see $LOG" >&2
exit 1
