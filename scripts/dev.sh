#!/usr/bin/env bash
# Run the backend (:8000) and frontend (:5180) together. Ctrl+C stops both.
# The database is started by `make dev` before this runs, and keeps running afterwards.
set -euo pipefail
cd "$(dirname "$0")/.."

for port in 8000 5180; do
  if pid=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | head -1) && [ -n "$pid" ]; then
    echo "Port $port is already in use by:"
    ps -o pid=,command= -p "$pid"
    echo "Stop it with 'kill $pid', then run 'make dev' again."
    exit 1
  fi
done

kill_tree() {
  local child
  for child in $(pgrep -P "$1" 2>/dev/null); do kill_tree "$child"; done
  kill "$1" 2>/dev/null || true
}

backend=""
frontend=""
cleanup() {
  trap - INT TERM EXIT
  [ -n "$backend" ] && kill_tree "$backend"
  [ -n "$frontend" ] && kill_tree "$frontend"
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

(cd backend && exec uv run uvicorn app.main:app --reload --port 8000) &
backend=$!
(cd frontend && exec npm run dev) &
frontend=$!

echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5180   (Ctrl+C stops both)"

# If either server exits on its own, stop the other one too.
while kill -0 "$backend" 2>/dev/null && kill -0 "$frontend" 2>/dev/null; do sleep 1; done
echo "A server stopped, so shutting down the other one."
