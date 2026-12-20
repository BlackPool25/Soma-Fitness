#!/usr/bin/env bash
# Interactive, local setup for the single Soma account and profile.
# Creates the account on a fresh install, or updates email, password and profile.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! docker ps --format '{{.Names}}' | grep -qx 'soma'; then
  echo "Soma is not running. Start it first: ./scripts/start.sh (or docker compose up -d)" >&2
  exit 1
fi
if [ "${1:-}" = "show" ]; then
  exec docker exec soma python -m app.manage show
fi
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  echo "Usage: ./scripts/soma-setup.sh          interactive account/profile setup or update"
  echo "       ./scripts/soma-setup.sh show     show current login email and profile targets"
  exit 0
fi
if [ ! -t 0 ] || [ ! -t 1 ]; then
  echo "Run this in an interactive terminal so passwords can be entered securely." >&2
  exit 1
fi
exec docker exec -it soma python -m app.manage setup
