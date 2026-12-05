#!/usr/bin/env bash
# Starts an installed Kindred without opening a window and checks that it answers.
# The AI model isn't downloaded in CI (no graphics card, 6 GB), so only speech recognition
# is expected to become ready.  Usage: smoke-test.sh APP_DIR
set -euo pipefail
APP="$1"
cd "$APP"
export ELENA_NO_BROWSER=1
.venv/bin/python server.py > "$RUNNER_TEMP/kindred.log" 2>&1 &
pid=$!
trap 'kill $pid 2>/dev/null || true' EXIT

status=""
for _ in $(seq 1 150); do
    if status="$(curl -fsS http://127.0.0.1:8765/api/status 2>/dev/null)"; then
        echo "$status" | grep -q '"stt":"ready"' && break
    fi
    kill -0 $pid 2>/dev/null || { echo "Kindred exited early:"; cat "$RUNNER_TEMP/kindred.log"; exit 1; }
    sleep 2
done
echo "status: $status"
echo "$status" | grep -q '"stt":"ready"' || { echo "Speech recognition never became ready"; cat "$RUNNER_TEMP/kindred.log"; exit 1; }

curl -fsS http://127.0.0.1:8765/ | grep -q '<title>Kindred</title>' || { echo "The page didn't load"; exit 1; }
opts="$(curl -fsS http://127.0.0.1:8765/api/options)"
for lang in '"es"' '"en"' '"fr"'; do
    echo "$opts" | grep -q "$lang" || { echo "Language $lang missing from /api/options"; exit 1; }
done
want="$(tr -d '[:space:]' < VERSION)"
echo "$opts" | grep -q "\"app_version\":\"$want\"" || { echo "/api/options doesn't report version $want"; exit 1; }
if grep -E 'Traceback|Exception in ASGI' "$RUNNER_TEMP/kindred.log"; then
    echo "Errors in Kindred's log:"; cat "$RUNNER_TEMP/kindred.log"; exit 1
fi
echo "Kindred started and answered correctly."
