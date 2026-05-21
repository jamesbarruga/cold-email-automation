#!/usr/bin/env bash
# JoNex LeadGen cockpit — local, read-only. Like n8n: one command.
#   ./run.sh            -> http://localhost:8787
#   PORT=9000 ./run.sh  -> custom port
set -euo pipefail
cd "$(dirname "$0")"
PORT="${PORT:-8787}"
URL="http://localhost:${PORT}"

echo "Starting JoNex LeadGen cockpit (read-only) on ${URL}"
( sleep 1.2; command -v open >/dev/null && open "$URL" || true ) &
exec python3 server.py "$PORT"
