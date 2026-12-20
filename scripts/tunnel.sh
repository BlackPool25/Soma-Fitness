#!/usr/bin/env bash
# Recreate the containerised Cloudflare Quick Tunnel and print its new HTTPS URL.
# For a stable hostname, configure a named Cloudflare Tunnel instead (see README).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
docker compose rm -sf cloudflared >/dev/null 2>&1 || true
docker compose up -d cloudflared

URL=""
for i in $(seq 1 50); do
  URL=$(docker compose logs --no-color cloudflared 2>/dev/null | grep -Eo 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' | tail -1 || true)
  [ -n "$URL" ] && break
  sleep 1
done
if [ -z "$URL" ]; then
  echo "Tunnel URL not ready; inspect: docker compose logs cloudflared" >&2
  exit 1
fi
echo "$URL" | tee "$ROOT/tunnel-url.txt"
