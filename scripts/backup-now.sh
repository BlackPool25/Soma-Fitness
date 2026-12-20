#!/usr/bin/env bash
# Create a compressed backup immediately using a short-lived container.
# Usage: ./scripts/backup-now.sh [label]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
LABEL="${1:-manual}"
docker compose --profile backup run --rm --no-deps backup --once --label "$LABEL"
echo "Backups:"
docker compose --profile backup run --rm --no-deps backup --list
