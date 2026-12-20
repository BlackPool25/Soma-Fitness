#!/usr/bin/env bash
# Install/refresh the host systemd user timer that runs the daily backup guard.
# Usage: ./scripts/install-backup-timer.sh [--remove]
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
SERVICE="soma-backup.service"
TIMER="soma-backup.timer"

if [ "${1:-}" = "--remove" ]; then
  systemctl --user disable --now "$TIMER" >/dev/null 2>&1 || true
  rm -f "$UNIT_DIR/$SERVICE" "$UNIT_DIR/$TIMER"
  systemctl --user daemon-reload >/dev/null 2>&1 || true
  echo "Removed Soma backup timer."
  exit 0
fi

if ! command -v systemctl >/dev/null 2>&1 || ! systemctl --user show-environment >/dev/null 2>&1; then
  echo "systemd user manager is not available; schedule ./scripts/backup-daily.sh yourself." >&2
  exit 1
fi

mkdir -p "$UNIT_DIR" "$ROOT/backups"
cat > "$UNIT_DIR/$SERVICE" <<EOF
[Unit]
Description=Soma daily compressed backup (skipped if today's archive exists)

[Service]
Type=oneshot
WorkingDirectory=$ROOT
ExecStart=$ROOT/scripts/backup-daily.sh
Nice=10
EOF

cat > "$UNIT_DIR/$TIMER" <<EOF
[Unit]
Description=Hourly Soma backup catch-up timer

[Timer]
OnCalendar=hourly
Persistent=true
Unit=$SERVICE

[Install]
WantedBy=timers.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now "$TIMER" >/dev/null
echo "Installed Soma backup timer (hourly check, max one archive per day, Persistent=true)."
systemctl --user list-timers "$TIMER" --no-pager
