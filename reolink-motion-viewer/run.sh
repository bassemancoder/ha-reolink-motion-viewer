#!/usr/bin/env sh
# Entrypoint for the Reolink Motion Viewer add-on.
# Settings are read from /data/options.json by the backend at startup.
set -e

cd /app

# If the user set a timezone option, apply it to the container clock too so the
# whole app (event list window, logs) shares the NVR's local time. Left blank, the
# backend auto-detects the timezone from the NVR.
TZ_OPT="$(python3 -c "import json;print(json.load(open('/data/options.json')).get('timezone','') or '')" 2>/dev/null || true)"
if [ -n "$TZ_OPT" ]; then
    export TZ="$TZ_OPT"
fi

exec python3 -m uvicorn backend.app:app \
    --host 0.0.0.0 \
    --port 8099 \
    --proxy-headers \
    --no-access-log
