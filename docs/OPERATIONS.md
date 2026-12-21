# Operations Guide

## Requirements

- Docker Engine with Compose v2
- Optional: [Ollama](https://ollama.com) on the host for meal parsing and coach summaries
- Optional: a Cloudflare Zero Trust tunnel (or VPN) for remote HTTPS access; Soma does not bundle a tunnel

## Published images

- **Docker Hub (primary):** `blackpool25/soma:latest`, `blackpool25/soma:1.2`, `blackpool25/soma:1.2.14`
- **GHCR (automatic mirror):** `ghcr.io/blackpool25/soma:latest`, `:1.2`, `:1.2.1`

Set `SOMA_IMAGE` in `.env` to pin a release or switch registry. `SOMA_PULL_POLICY=missing` pulls the published image when it is not present locally; use `SOMA_PULL_POLICY=build` only with the source overlay.

## Fresh install (published image)

```bash
mkdir soma && cd soma
curl -fsSLO https://raw.githubusercontent.com/BlackPool25/Soma-Fitness/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/BlackPool25/Soma-Fitness/main/.env.example -o .env
mkdir -p backups
docker compose pull
docker compose up -d
```

Open `http://localhost:8642` (or `http://<LAN-IP>:8642`). On first launch, create the single local account; after that registration is closed.

## Install from source

```bash
git clone https://github.com/BlackPool25/Soma-Fitness.git
cd Soma-Fitness
cp .env.example .env
./scripts/start.sh
```

`start.sh` builds the image using `docker-compose.build.yml`, starts `soma` and `soma-watchdog`, waits for `/api/health`, and tries to install the host backup timer. Equivalent manual commands:

```bash
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build --remove-orphans
docker compose ps
```

## Account and profile setup

- The first browser visit creates the single account; the onboarding wizard then sets profile, weight, goal, targets and optional lift baselines.
- Already signed in: **Settings → Profile & goal**, **Daily targets**, and **Account & data** (change sign-in email or password).
- **Account-only terminal helper** (email/password, never profile or logs):

  ```bash
  ./scripts/soma-setup.sh          # change/reset login email + password
  ./scripts/soma-setup.sh show     # current login email + baseline status
  ```

  On a fresh account it creates the login only; the app shows the baseline onboarding wizard after sign-in. Passwords are prompted hidden; changing the password revokes sessions.
- **Optional separate baseline CLI** (only if you prefer terminal over the in-app wizard/Settings):

  ```bash
  ./scripts/soma-baseline.sh
  ```

  Prompts for name, sex, age, height, weight, optional tape, goal, pace, activity and steps; current DB values are shown as defaults and Enter keeps them. Updates profile/targets and logs today's weight.

## Environment variables

| Variable | Default | Notes |
|---|---|---|
| `SOMA_PORT` | `8642` | Host port; app binds `0.0.0.0` |
| `SOMA_IMAGE` | `blackpool25/soma:latest` | Container image (Hub primary, GHCR mirror) |
| `SOMA_PULL_POLICY` | `missing` | Compose pull policy |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Host Ollama via host networking |
| `OLLAMA_TEXT_MODEL` | `qwen3.5:4b` | JSON meal parsing + coach |
| `OLLAMA_VISION_MODEL` | `qwen3-vl:8b-instruct` | Meal photo parsing |
| `SOMA_TZ` | `Asia/Kolkata` | Reminder schedule, "today", backup rotation day |
| `SOMA_COOKIE_SECURE` | `0` | Set `1` only when every access is HTTPS |
| `SOMA_VAPID_SUB` | `mailto:soma@localhost` | Web Push VAPID subject |
| `SOMA_TRUST_PROXY` | unset | Set `1` behind a trusted reverse proxy so rate limits use client IP headers |
| `SOMA_REMINDER_CATCHUP_MINUTES` | `120` | How late a scheduled reminder may still fire |
| `BACKUP_KEEP_DAILY/WEEKLY/MONTHLY` | `7/4/2` | Backup retention counts |

App-only variables (set in Compose): `SOMA_DATA_DIR=/app/data`, `SOMA_BACKUP_DIR=/backups`, `SOMA_BASE_DIR=/app`.

## Local AI setup

```bash
ollama pull qwen3.5:4b
ollama pull qwen3-vl:8b-instruct
curl http://127.0.0.1:11434/api/tags
```

Verify in **Settings → Local AI engine**. If models are missing the UI badge shows *Missing*; AI tabs return a clear error and the deterministic coach remains available.

## LAN and remote access

- App binds `0.0.0.0:${SOMA_PORT}`. Open `http://<host-LAN-IP>:8642` on the phone.
- **Service workers, offline caching and Web Push require a secure context (HTTPS)** except on `localhost`. For phone installs and push, terminate HTTPS with Cloudflare Zero Trust tunnel or another reverse proxy and point it to `http://127.0.0.1:8642`.
- If using HTTPS everywhere, set `SOMA_COOKIE_SECURE=1` and `SOMA_TRUST_PROXY=1` (only when requests only reach the app through the trusted proxy).
- Do not expose port 8642 directly to the public internet.

## Reminders and Web Push

- Reminders are stored per user with a time and weekday mask. The scheduler wakes periodically, sends any reminder inside the catch-up window (default 120 minutes) and dedupes by reminder + calendar day, so a short restart does not drop a reminder.
- Web Push requires HTTPS, browser permission, and the PC online. Android Chrome generally needs the PWA installed to the home screen. Delivery ultimately depends on the browser/push service; the Settings test reports how many pushes were accepted, not guaranteed device display.
- VAPID keys are generated into the data directory on first use. Backups include them, so restored installs keep existing subscriptions.

## Backups

Backups are compressed `tar.gz` archives in `./backups`, created by `scripts/backup.py`:

1. SQLite online backup snapshot (safe while the app runs) + `PRAGMA integrity_check`.
2. SHA-256 manifest with row counts and version.
3. Uploads and VAPID keys.
4. Rotation: 7 daily, 4 weekly, 2 monthly.

```bash
# Create a backup now + list archives
./scripts/backup-now.sh manual

# Verify the latest archive
docker compose --profile backup run --rm --no-deps backup --verify latest

# Restore the latest archive (stops the app, restores data, restarts)
./scripts/restore.sh latest

# Restore a named archive
./scripts/restore.sh soma-backup-2026-12-20_191856.tar.gz
```

### Automatic daily backups

```bash
./scripts/install-backup-timer.sh     # hourly user timer; creates at most one archive per day
systemctl --user list-timers soma-backup.timer
```

The timer uses `Persistent=true`, so if the PC was off at the scheduled moment the backup runs when the user manager starts. The guard script also skips when the app container is not running. To remove: `./scripts/install-backup-timer.sh --remove`.

### In-app backup status

`docker-compose.yml` mounts `./backups:/backups:ro` into the app. **Settings → Backups** shows the latest archive name, age, size, total archive count and a stale warning if the latest is older than 26 hours. If the folder is missing the card explains that the mount is not visible.

## Export and import

- **Settings → Account & data → Export ZIP** downloads every user-owned table as JSON plus progress photos under `uploads/`.
- **JSON** downloads the structured export without photo binaries.
- **Import** accepts a Soma ZIP or JSON export and replaces this account's logs, plan, measurements, station cards and reviews; the email/password stay unchanged. The import is transactional and reports counts of restored rows.
- Import requires a live server (not queued offline).

## Updates

```bash
# Published image
docker compose pull && docker compose up -d

# Source install
git pull
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build
```

Database and schema migrations run automatically at startup. Take a backup before major updates. The one-time plan template refresh in v1.2 updates seed plan days for existing users to the corrected Life Fitness volume; logged history is untouched. Users who heavily customised an old plan before upgrading may prefer to review Training → Edit plan after the update.

## Updating the image from a release tag

```bash
docker buildx build --platform linux/amd64,linux/arm64 \
  -t blackpool25/soma:1.2.14 -t blackpool25/soma:1.2 -t blackpool25/soma:latest \
  --push .
```

The GitHub release workflow does this automatically on `v*` tags and mirrors to `ghcr.io/blackpool25/soma`. Docker Hub login uses `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` repository secrets.

## Troubleshooting

| Symptom | Check |
|---|---|
| Container unhealthy | `docker compose logs --tail 100 app`; check `/api/health`; verify the data volume is writable |
| Phone cannot connect | Host firewall must allow TCP `${SOMA_PORT}` from LAN; confirm `http://<LAN-IP>:8642` from another device |
| Offline bar stuck | Check browser DevTools → Application → Local Storage `soma-outbox-v1`; reconnect and confirm `online` event; inspect queued writes |
| Offline pages blank after first visit | Service worker only caches pages/API routes you have opened while online; visit key pages once before going offline. Auth requests are never cached |
| AI tabs fail | Check Settings → Local AI engine; verify Ollama is listening on host `127.0.0.1:11434` and both models are pulled |
| No push reminders | Requires HTTPS, notification permission, an installed PWA on Android, and the PC online; run Settings → Send test |
| Backup card says folder not visible | Confirm `./backups:/backups:ro` is present in the running Compose config and the directory exists |
| Login rate-limited incorrectly behind proxy | Set `SOMA_TRUST_PROXY=1` only if the proxy strips/sets forwarding headers and is the sole entry point |
| Reminder missed | Check the catch-up window (default 120 min), timezone (`SOMA_TZ`) and that the app stayed running/caught up after restart |
| Photo upload fails | Progress photos are compressed to JPEG client-side, max 8 MB and JPEG/PNG/WebP only; private to the owner. If the camera does not open, use HTTPS and allow camera/file access for the browser/PWA |
| Forgot email or password | Run `./scripts/soma-setup.sh` on the host (works without signing in); it updates email/password only and signs out old sessions |
