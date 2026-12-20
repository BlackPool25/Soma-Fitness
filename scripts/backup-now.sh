#!/usr/bin/env bash
# Create a compressed backup immediately (also verifies + prunes via the service).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
LABEL="${1:-manual}"
if docker compose ps --status running --services 2>/dev/null | grep -qx backup; then
  docker compose exec -T backup python /app/scripts/backup.py --once --label "$LABEL"
else
  docker compose run --rm --no-deps backup --once --label "$LABEL"
fi
echo "Backups:"; docker compose run --rm --no-deps backup --list
