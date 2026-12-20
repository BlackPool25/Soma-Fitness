#!/usr/bin/env bash
# OSMIUM launcher: build + start app, backup service and Cloudflare Tunnel.
# Auto-start: every container uses `restart: unless-stopped`, and Docker is
# enabled at boot on this host, so the stack comes back after a reboot.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -f .env ]; then set -a; . ./.env; set +a; fi
PORT="${OSMIUM_PORT:-8787}"
mkdir -p backups

if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
  echo "[osmium] Docker is not available/running. Start Docker and retry." >&2
  exit 1
fi

echo "[osmium] building and starting app + backup + tunnel..."
docker compose up -d --build

healthy=0
for i in $(seq 1 75); do
  if curl -fsS "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then healthy=1; break; fi
  sleep 1
done
if [ "$healthy" != "1" ]; then
  echo "[osmium] app did not become healthy in time; recent logs:" >&2
  docker compose logs --tail 40 app >&2 || true
  exit 1
fi
echo "[osmium] app healthy on host port ${PORT}"

# Extract the fresh quick-tunnel URL from the cloudflared container logs
URL=""
for i in $(seq 1 50); do
  URL=$(docker compose logs --no-color cloudflared 2>/dev/null | grep -Eo 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' | tail -1 || true)
  [ -n "$URL" ] && break
  sleep 1
done
if [ -n "$URL" ]; then
  echo "$URL" > "$ROOT/tunnel-url.txt"
  echo "[osmium] public HTTPS URL: $URL"
else
  echo "[osmium] tunnel URL not ready yet — check: docker compose logs cloudflared"
fi
LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "[osmium] local UI: http://localhost:${PORT}  •  LAN: http://${LAN_IP:-<pc-ip>}:${PORT}"
echo "[osmium] backups: ./backups (daily 03:30; keep 7 daily + 4 weekly + 2 monthly, gzip)"
echo "[osmium] restore: ./scripts/restore.sh [latest|archive-name]"
