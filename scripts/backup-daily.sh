#!/usr/bin/env bash
# Host-side daily guard: run at most one compressed backup per day while the app is up.
# Intended for a systemd user timer (hourly, Persistent=true) so missed runs catch up
# on the next boot/login without keeping a second always-on container.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
TZ_NAME="${OSMIUM_TZ:-Asia/Kolkata}"
TODAY="$(TZ="$TZ_NAME" date +%F)"
mkdir -p backups
if compgen -G "backups/osmium-backup-${TODAY}_*.tar.gz" >/dev/null; then
  exit 0
fi
# Do nothing if the app stack is not running (e.g. timer fired during boot before start).
if ! docker ps --format '{{.Names}}' | grep -qx 'osmium'; then
  exit 0
fi
echo "[backup-daily] no archive for ${TODAY}; creating scheduled backup"
./scripts/backup-now.sh scheduled
