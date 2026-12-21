<p align="center">
  <img src="docs/brand/banner.webp" alt="Soma — a private body lab for food, training and body composition" width="100%" />
</p>

<h1 align="center">Soma</h1>

<p align="center">
  <strong>Your body, read plainly.</strong><br/>
  A private, local-first body lab for nutrition, training, body composition, cardio and weekly reviews.
</p>

<p align="center">
  <a href="https://github.com/BlackPool25/Soma-Fitness/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/BlackPool25/Soma-Fitness/actions/workflows/ci.yml/badge.svg" /></a>
  <a href="https://github.com/BlackPool25/Soma-Fitness/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/BlackPool25/Soma-Fitness?display_name=tag" /></a>
  <img alt="Version" src="https://img.shields.io/badge/version-1.2.14-ffae76" />
  <img alt="License" src="https://img.shields.io/badge/license-MIT-6fe3ff" />
</p>

<p align="center">
  <a href="#quick-start"><strong>Quick start</strong></a> ·
  <a href="#what-s-new-in-v120"><strong>What's new</strong></a> ·
  <a href="#screenshots"><strong>Screenshots</strong></a> ·
  <a href="#releases"><strong>Releases</strong></a> ·
  <a href="#documentation"><strong>Docs</strong></a>
</p>

---

## About

Soma is a self-hosted fitness companion that keeps your health data on your own computer. Log meals by searching, describing or photographing them. Follow a balanced five-day strength plan with per-machine Station Cards. Track your weight trend, body measurements, cardio and readiness. Then read a weekly brief that tells you what changed and the one thing worth adjusting next.

No cloud account. No subscription. No analytics or ad tech. Your logs, photos and models live in a local SQLite database inside a Docker volume you control. A local Ollama model is supported for text and photo meal parsing and the coach summary, with deterministic rules keeping every page useful when the model is unavailable.

**Built for one person on one machine** — with a phone-friendly PWA surface for the gym, a calm desktop layout for the weekly review, and automatic compressed backups.

### At a glance

| | |
|---|---|
| **Nutrition** | Food database, barcode lookup, AI text/photo parsing, recipes, custom foods, quick macros, recents, usual meals and copy-yesterday |
| **Training** | 5-day plan, editable sets/reps/RIR, Life Fitness Station Cards, warm-up sets, add/swap exercise, rest timer, PRs and next-session targets |
| **Body** | Kalman trend weight, adaptive TDEE, Monte-Carlo forecast, scenario planner, tape measurements and private progress photos |
| **Cardio** | Incline walks, runs, steps, ACSM calorie estimates and VDOT race projections |
| **Insights** | Weekly Body Lab Brief, weekly scorecard, Momentum, readiness/ACWR, local coach, model registry and plateau diagnostics |
| **Life happens** | Exam, fest, travel and sick life modes soften scores during crunch weeks without guilt |
| **Your data** | Offline outbox + read cache, full ZIP/JSON export and import, in-app backup health, daily compressed backups |

---

## What's new in v1.2.x

- **Offline outbox & read cache** — open the PWA on a flaky gym connection, keep reading saved pages, and queue food/water/set/check-in writes for automatic replay when you're back online.
- **Weekly Body Lab Brief** — a guided seven-day letter: wins, weight trend, waist, protein, TDEE confidence and one priority change, with a saved weekly review and copyable recap.
- **Station Cards, pain flags & Life Modes** — save seat/pad settings, base loads and increments per machine; flag a painful exercise with an optional swap; enable exam/fest/travel/sick grace modes.
- **Plan control UI** — edit sets, reps, RIR, rest, notes, swap or remove exercises, add from the library, and set the training block start date (deload weeks apply automatically).
- **Full export/import & backup status** — download a ZIP containing every record plus progress photos, restore a ZIP/JSON export into your account, and see backup health in Settings.
- **Nutrition shortcuts** — quick macros, recent foods, usual meal combinations and copy-yesterday.
- **Engine corrections** — protein/calorie mission accuracy, timezone-aware "today", no fabricated 80 kg defaults, signed-pace calorie targets, fuller Life Fitness plan volume, improved strength progression for machines, assisted and bodyweight work, and a deterministic calibration harness for the TDEE and forecast models.
- **Design & accessibility** — warmer graphite palette with ember actions and ice data, clearer type scale, legible mobile charts, compressed mobile headers, accessible dialogs with focus trapping/restore and inert backgrounds.

See [CHANGELOG.md](CHANGELOG.md) for the complete list.

---

## Screenshots

<p align="center">
  <img src="docs/screenshots/today-desktop.webp" alt="Soma Today dashboard on desktop" width="49%" />
  <img src="docs/screenshots/nutrition-desktop.webp" alt="Soma nutrition log on desktop" width="49%" />
</p>
<p align="center">
  <img src="docs/screenshots/training-desktop.webp" alt="Soma training plan with Life Fitness station guidance" width="49%" />
  <img src="docs/screenshots/insights-desktop.webp" alt="Soma insights and weekly brief" width="49%" />
</p>
<p align="center">
  <img src="docs/screenshots/body-desktop.webp" alt="Soma body trajectory and composition" width="49%" />
  <img src="docs/screenshots/session-desktop.webp" alt="Soma live workout session logger" width="49%" />
</p>
<p align="center">
  <img src="docs/screenshots/today-mobile.webp" alt="Soma Today on mobile" width="18%" />
  <img src="docs/screenshots/training-mobile.webp" alt="Soma training plan on mobile" width="18%" />
  <img src="docs/screenshots/session-mobile.webp" alt="Soma workout logger on mobile" width="18%" />
  <img src="docs/screenshots/body-mobile.webp" alt="Soma body lab on mobile" width="18%" />
  <img src="docs/screenshots/settings-mobile.webp" alt="Soma settings on mobile" width="18%" />
</p>

More screenshots: [nutrition](docs/screenshots/nutrition-mobile.webp) · [cardio](docs/screenshots/cardio-desktop.webp) · [insights](docs/screenshots/insights-mobile.webp) · [login](docs/screenshots/login-desktop.webp) · [settings](docs/screenshots/settings-desktop.webp).

---

## Quick start

### Docker (recommended)

You need Docker with the Compose plugin. The published image is `blackpool25/soma` on Docker Hub, mirrored automatically to `ghcr.io/blackpool25/soma`.

```bash
mkdir soma && cd soma
curl -fsSLO https://raw.githubusercontent.com/BlackPool25/Soma-Fitness/main/docker-compose.yml
curl -fsSL https://raw.githubusercontent.com/BlackPool25/Soma-Fitness/main/.env.example -o .env
mkdir -p backups

# Optional: local AI meal parsing and coach summary (otherwise rules-only)
ollama pull qwen3.5:4b
ollama pull qwen3-vl:8b-instruct

docker compose pull
docker compose up -d
```

Open **http://localhost:8642** (or `http://<your-pc-ip>:8642` from your phone on the same Wi-Fi). The first visit asks you to create the single local account.

> **Images:** `blackpool25/soma:latest` (Docker Hub primary) and `ghcr.io/blackpool25/soma:latest` (GitHub mirror). Pin a release with `SOMA_IMAGE=blackpool25/soma:1.2.14`.

### From source

```bash
git clone https://github.com/BlackPool25/Soma-Fitness.git
cd Soma-Fitness
cp .env.example .env
./scripts/start.sh
```

`scripts/start.sh` builds the image locally, starts the app and watchdog, waits for health, and installs the host daily backup timer when systemd user services are available.

### Account & profile setup

- **Fresh install:** open the site, create the single local account (email + password, min 8 chars), then complete the five-step onboarding wizard (profile, weight, goal, targets, optional strength baselines).
- **Everyday edits:** **Settings → Profile & goal / Daily targets** for body details and targets; **Settings → Account & data** for changing the sign-in email or password.
- **Account-only terminal shortcut:** change/reset login email + password without touching profile, targets or logs:

  ```bash
  ./scripts/soma-setup.sh          # account email + password only
  ./scripts/soma-setup.sh show     # current login email + baseline status
  ```

  It runs inside the app container, never echoes passwords, writes only to the local account row, and signs out old sessions when the password changes. On a fresh account it leaves baseline setup to the in-app onboarding wizard.
- **Optional CLI baseline:** if you cannot use the browser wizard, `./scripts/soma-baseline.sh` explicitly runs the separate profile/targets setup. Running the account script never prompts for baseline values.

### Local AI (optional)

Soma is fully usable without a language model. Food search, barcode lookup, recipes, quick macros, all analytics, the weekly brief and the training engine work offline. For natural-language and photo meal parsing plus the coach summary, install [Ollama](https://ollama.com) on the host and pull the two models in `.env.example`. If Ollama is offline, the AI tabs show a clear error and the deterministic coach/rules keep working.

### Phone + reminders

- **Android / desktop PWA:** open the site over HTTPS and install it to your home screen for offline caching and Web Push reminders.
- **Camera:** meal photos and progress photos use the Android camera through the system file picker (`capture="environment"`); progress photos are resized and re-encoded to JPEG in the browser before upload (strips EXIF, stays under the 8 MB limit). The barcode scanner requests a live camera stream, which requires HTTPS and camera permission; manual barcode entry is the fallback.
- **LAN HTTP** works for browsing and logging, but service workers, offline caching, push and live barcode camera need HTTPS (a secure context).
- **Remote access:** Soma intentionally ships no tunnel container. Put your own Cloudflare Zero Trust tunnel or VPN in front of port `8642`. Do not expose it directly to the public internet without HTTPS and authentication.
- Push notifications and reminders need the PC online. A reminder still catches up if the scheduler stalls briefly.

---

## Features

### Today
A single focal plate for trend weight and fuel, a joined metric rail (readiness, steps, water, sleep), today's training with next targets, Coach Signal insights, Momentum missions and a one-tap quick log. Life modes show a calm banner instead of a failing grade.

### Nutrition
Search a curated food database, scan barcodes (Open Food Facts), describe a meal, snap a plate, build recipes, or enter quick macros. Recent foods and usual meal combinations sit one tap away. Edit or delete any entry. Favourites are per user. Averages are computed over the full seven-day window so unlogged days are not hidden.

### Training
A five-day muscle-first split built around Life Fitness-style machines and free weights, with targets derived from your logged sets. Each exercise has a recommendation (calibrate / hold / increase / decrease / deload), a reason, per-set targets, technique cues and machine setup. Log warm-up and working sets, add or swap exercises mid-session, use the rest timer (survives refresh), and finish to unlock PRs and updated targets.

- **Station Cards** store per-machine gym, seat/pad settings, lowest achievable load, smallest increment, notes, pain flags and preferred swaps. They feed rounding and load prescription.
- **Plan editor** lets you change sets, reps, RIR, rest, notes, swap movements, add from the library or remove an exercise.
- **Block settings** set the start date and block length; deload weeks automatically prescribe 2 sets, ~20% lighter, RIR 3.

### Body
Trend weight from a two-state Kalman filter, adaptive TDEE with a confidence band, a 12-week Monte-Carlo forecast cone and a scenario planner. Body composition uses US Navy tape measurements with a clearly labelled BMI/Deurenberg fallback and an uncertainty range. Log only what you measured — untouched fields stay blank. Progress photos are private to your account and can be exported in the full backup.

### Cardio
Incline walks (including a 9/6 treadmill preset), runs, cycling, stairs and steps. Calorie burns use ACSM equations where possible. Run projections use Daniels VDOT with Riegel comparisons only inside Riegel's supported 0.5×–2× distance range; efforts under 1 km are rejected for race projections.

### Insights
The **Weekly Body Lab Brief** summarises the last seven days as a short letter, shows wins and watch items, and asks you to pick one priority for next week. Save the review to keep a weekly journal. Below it: the scorecard, signal feed, adaptive TDEE, calorie recommendation, readiness breakdown, trajectory forecast, model registry and anti-plateau protocol.

### Settings
Profile, goal pace, daily targets, strength baselines, reminders, push subscriptions, local AI status, life modes, account/password, full export/import and backup health.

### Offline behaviour
- **Read cache:** API GET responses and the app shell are cached; previously visited pages open from the last saved snapshot.
- **Writes:** food/water/set/check-in/plan/station/brief changes made offline are queued and replayed in order when the connection returns. A visible bar shows offline state and queued count.
- Actions that need the server immediately (AI parsing, login/password, full import/export, finishing a workout) show an explicit message instead of pretending to succeed.

---

## Releases

- **Docker Hub:** [`blackpool25/soma`](https://hub.docker.com/r/blackpool25/soma) — primary tags `latest`, `1.2`, `1.2.14`.
- **GitHub Container Registry:** `ghcr.io/blackpool25/soma` — automatic mirror of the same tags.
- **GitHub Releases:** [BlackPool25/Soma-Fitness/releases](https://github.com/BlackPool25/Soma-Fitness/releases) with notes and source archives.

Tags are built for `linux/amd64` and `linux/arm64` by [`.github/workflows/release.yml`](.github/workflows/release.yml). Docker Hub publishing requires repository secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`; the GHCR mirror uses the built-in `GITHUB_TOKEN`.

---

## Your data, backups and privacy

- **Local by default.** All personal data is stored in the `soma_data` Docker volume (`/app/data`). The public repository contains no personal records or credentials.
- **Backups.** `scripts/backup-now.sh` and the host `soma-backup.timer` create compressed `tar.gz` archives in `./backups` using SQLite's online backup API, verify integrity, and rotate daily/weekly/monthly copies. Settings → Backups shows the latest archive age and size.
- **Export / import.** Settings → Account & data downloads a full ZIP (JSON + progress photos) or JSON-only export, and imports a Soma ZIP/JSON export into the signed-in account.
- **Private media.** Progress photos are served only to their owner.
- **Network calls.** The app talks to your local Ollama (if enabled) and, only when you look up a packaged barcode, Open Food Facts. Nothing else leaves your machine.
- **Security basics.** Single-user registration is locked after the first account; sessions are HTTP-only cookies with expiry checks; password changes revoke other sessions; login failures are rate-limited by actual client address (enable `SOMA_TRUST_PROXY=1` only behind a trusted proxy); photo uploads and numeric inputs are bounded and validated.

Full operations guide, restore steps and troubleshooting: [docs/OPERATIONS.md](docs/OPERATIONS.md).

---

## How the models work

Soma favours transparent, testable models over black boxes:

- **Energy balance:** a two-state Kalman filter (trend weight + adaptive expenditure) with a formula prior, missing-day imputation, robust scale noise handling and a 90% credible band. Tested with rolling-origin backtests in `backend/tests/test_calibration.py`.
- **Targets:** signed-pace deficit/surplus clipped to a safe band, a 1400 kcal floor with an explicit warning, and protein targets anchored at 1.8 g/kg.
- **Strength:** RIR-adjusted Epley e1RM for loaded lifts, separate progression for machines/cables/barbells/dumbbells, assisted machines (lower assistance = harder) and bodyweight work. Increases require all planned sets at the top of the rep range with target RIR; station increments round half-up from the lowest achievable load. Low readiness holds load and keeps RIR 3; deloads prescribe 2 sets at ~20% lighter.
- **Forecasting:** Monte-Carlo energy partition with protein/training protection and adaptive thermogenesis. The forecast cone is wide by design and is a guide, not a guarantee.
- **Readiness:** composite of sleep, soreness, energy, mood and ACWR; missing check-in fields or no training history are not replaced with fake neutral scores.
- **Honest limits:** body-fat formulas carry ±3–4% (Navy) or ±5–6% (BMI fallback) uncertainty; TDEE can read low when unlogged snacks are missed; VDOT and Riegel projections assume similar training. Nothing here is medical advice.

Read the model details in [docs/MODELS.md](docs/MODELS.md) and the evidence notes in [docs/EVIDENCE.md](docs/EVIDENCE.md).

---

## Documentation

| Document | Contents |
|---|---|
| [DESIGN.md](DESIGN.md) | Brand, palette tokens, typography, layout grammar, components, motion and accessibility |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Stack, repository layout, data model, API groups, offline architecture and security model |
| [docs/OPERATIONS.md](docs/OPERATIONS.md) | Install, updates, backups/restore, LAN/tunnel, environment variables, troubleshooting |
| [docs/MODELS.md](docs/MODELS.md) | TDEE Kalman filter, forecasts, strength progression, body composition, running, readiness and calibration harness |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Scientific background and reference list |
| [CHANGELOG.md](CHANGELOG.md) | Release history |

---

## Project layout

```text
backend/            FastAPI app, SQLite schema, ML models, routers, tests
frontend/           React + Vite PWA (TypeScript, Instrument/Geist typography)
scripts/            Start, backup, restore and backup-timer helpers
docs/               Brand assets, screenshots and deep documentation
docker-compose.yml  App, watchdog, backup profile, read-only backup mount
Dockerfile          Multi-stage frontend build + slim Python runtime
CHANGELOG.md        Release history and notes
```

---

## Development

```bash
# Backend tests (including rolling-origin calibration harness)
cd backend && pip install -r requirements-dev.txt && pytest tests -q

# Frontend typecheck + production build
cd frontend && pnpm install --frozen-lockfile && pnpm typecheck && pnpm build
```

CI runs both on every push and pull request. Release images are built on version tags (`v*`).

---

## License

MIT — see [LICENSE](LICENSE). Soma is a personal tracking tool, not a medical device. Estimates are statistical guides; consult a qualified professional for medical or nutrition advice.
