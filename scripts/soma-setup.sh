#!/usr/bin/env bash
# Account-only helper: create or update login email + password.
# Baseline/profile setup happens in the app onboarding wizard, Settings, or scripts/soma-baseline.sh.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ "${1:-}" = "show" ]; then
  exec docker exec soma python -m app.manage show
fi
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  echo "Usage: ./scripts/soma-setup.sh          change login email / password (account only)"
  echo "       ./scripts/soma-setup.sh show     show current login email and baseline status"
  echo "Baseline/profile setup: sign in and use the onboarding wizard/Settings, or ./scripts/soma-baseline.sh"
  exit 0
fi
if ! docker ps --format '{{.Names}}' | grep -qx 'soma'; then
  echo "Soma is not running. Start it first: ./scripts/start.sh (or docker compose up -d)" >&2
  exit 1
fi
if [ ! -t 0 ] || [ ! -t 1 ]; then
  echo "Run this in an interactive terminal so passwords can be entered securely." >&2
  exit 1
fi
exec docker exec -it soma python -m app.manage account
