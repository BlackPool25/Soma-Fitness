#!/usr/bin/env bash
# Soma launcher: build + start the app and watchdog; schedule daily backups.
# Auto-start: containers use `restart: unless-stopped`; Docker is enabled at boot.
# Backups run from a host systemd user timer (hourly guard, max one archive/day).
# The app binds 0.0.0.0:8642 for LAN access and your own Cloudflare Zero Trust tunnel.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -f .env ]; then set -a; . ./.env; set +a; fi
PORT="${SOMA_PORT:-8642}"
mkdir -p backups

if ! command -v docker >/dev/null 2>&1 || ! docker info >/dev/null 2>&1; then
  echo "[soma] Docker is not available/running. Start Docker and retry." >&2
  exit 1
fi

echo "[soma] building and starting app + watchdog..."
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build --remove-orphans

healthy=0
for i in $(seq 1 75); do
  if curl -fsS "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then healthy=1; break; fi
  sleep 1
done
if [ "$healthy" != "1" ]; then
  echo "[soma] app did not become healthy in time; recent logs:" >&2
  docker compose logs --tail 40 app >&2 || true
  exit 1
fi
echo "[soma] app healthy on host port ${PORT}"

# Register the host-side daily backup timer when systemd user services are available.
if [ -x "$ROOT/scripts/install-backup-timer.sh" ]; then
  "$ROOT/scripts/install-backup-timer.sh" >/dev/null 2>&1 || echo "[soma] backup timer not installed — run ./scripts/install-backup-timer.sh manually"
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "[soma] local UI: http://localhost:${PORT}  •  LAN: http://${LAN_IP:-<pc-ip>}:${PORT}"
echo "[soma] bound on 0.0.0.0:${PORT} — point your Cloudflare Zero Trust tunnel at http://127.0.0.1:${PORT} or http://${LAN_IP:-<pc-ip>}:${PORT}"
echo "[soma] backups: ./backups (daily compressed tar.gz via host timer; keep 7 daily + 4 weekly + 2 monthly)"
echo "[soma] restore: ./scripts/restore.sh [latest|archive-name]"
