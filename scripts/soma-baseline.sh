#!/usr/bin/env bash
# Optional CLI baseline setup. Normal way: sign in and use the onboarding wizard / Settings.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! docker ps --format '{{.Names}}' | grep -qx 'soma'; then
  echo "Soma is not running. Start it first: ./scripts/start.sh (or docker compose up -d)" >&2
  exit 1
fi
if [ ! -t 0 ] || [ ! -t 1 ]; then
  echo "Run this in an interactive terminal." >&2
  exit 1
fi
exec docker exec -it soma python -m app.manage baseline
