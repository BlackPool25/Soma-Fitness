#!/usr/bin/env bash
# Verify + restore a compressed backup into the osmium_data volume, then restart the app.
# Usage: ./scripts/restore.sh [latest | osmium-backup-YYYY-MM-DD_HHMMSS.tar.gz | partial-name]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
PORT="${OSMIUM_PORT:-8642}"
REF="${1:-latest}"
echo "[restore] verifying ${REF}..."
docker compose --profile backup run --rm --no-deps backup --verify "$REF"
echo "[restore] stopping app + watchdog to freeze writes..."
docker compose stop app watchdog
trap 'docker compose up -d >/dev/null; exit 130' INT TERM
echo "[restore] restoring ${REF} into volume osmium_data..."
docker compose --profile backup run --rm --no-deps backup --restore "$REF" --force
trap - INT TERM
echo "[restore] starting stack..."
docker compose up -d
for i in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:${PORT}/api/health" >/dev/null 2>&1; then
    echo "[restore] complete — app healthy on port ${PORT}"
    exit 0
  fi
  sleep 1
done
echo "[restore] app did not become healthy; check: docker compose logs app" >&2
exit 1
