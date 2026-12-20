<!-- Soma — Body Lab -->
<p align="center">
  <img src="docs/brand/banner.webp" alt="Soma — Your body is a system. Read it. Local-first body lab." width="100%" />
</p>

<p align="center">
  <strong>A local-first body lab for training, nutrition &amp; strength.</strong><br/>
  Soma (σῶμα, “body”) turns everyday logs into a calm, calibrated picture of what is actually working — and what to do next.
</p>

<p align="center">
  <a href="https://github.com/BlackPool25/Soma-Fitness/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/BlackPool25/Soma-Fitness/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=141517&color=6FE3FF"></a>
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/LICENSE-MIT-6FE3FF?style=for-the-badge&labelColor=141517"></a>
  <img alt="Tests 10 passing" src="https://img.shields.io/badge/TESTS-10%20PASSING-67E0AE?style=for-the-badge&labelColor=141517">
  <img alt="Docker Compose" src="https://img.shields.io/badge/DOCKER-COMPOSE%20READY-2496ED?style=for-the-badge&labelColor=141517&logo=docker&logoColor=white">
</p>
<p align="center">
  <img alt="PWA installable" src="https://img.shields.io/badge/PWA-INSTALLABLE-FFAE76?style=for-the-badge&labelColor=141517">
  <img alt="Local AI" src="https://img.shields.io/badge/AI-LOCAL%20OLLAMA-6FE3FF?style=for-the-badge&labelColor=141517">
  <img alt="Zero cloud" src="https://img.shields.io/badge/CLOUD-ZERO%20TELEMETRY-B4AEA4?style=for-the-badge&labelColor=141517">
</p>
<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/PYTHON-3.12-3776AB?style=flat-square&labelColor=141517&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FASTAPI-0.115+-009688?style=flat-square&labelColor=141517&logo=fastapi&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/REACT-19-61DAFB?style=flat-square&labelColor=141517&logo=react&logoColor=white">
  <img alt="Vite 8" src="https://img.shields.io/badge/VITE-8-646CFF?style=flat-square&labelColor=141517&logo=vite&logoColor=white">
  <img alt="TypeScript" src="https://img.shields.io/badge/TYPESCRIPT-STRICT-3178C6?style=flat-square&labelColor=141517&logo=typescript&logoColor=white">
  <img alt="Tailwind CSS 4" src="https://img.shields.io/badge/TAILWIND-4-38BDF8?style=flat-square&labelColor=141517&logo=tailwindcss&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLITE-WAL-003B57?style=flat-square&labelColor=141517&logo=sqlite&logoColor=white">
</p>

<p align="center">
  <a href="#why-soma"><b>Why Soma</b></a> ·
  <a href="#screenshots"><b>Screenshots</b></a> ·
  <a href="#design-system"><b>Design</b></a> ·
  <a href="#architecture"><b>Architecture</b></a> ·
  <a href="#features"><b>Features</b></a> ·
  <a href="#models--accuracy"><b>Models</b></a> ·
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#operations"><b>Operations</b></a> ·
  <a href="#backups--restore"><b>Backups</b></a> ·
  <a href="#docs"><b>Docs</b></a>
</p>

> **Demo data notice:** every screenshot, test fixture and sample value in this repository uses a fictional demo account (Alex Rao). No real health records, credentials, personal statistics or user data are stored in git. Runtime data lives in a Docker volume and `./backups` (both gitignored).

---

## Why Soma

Most fitness apps show you a scale weight and a calorie number. **Soma asks one better question: is what I’m doing actually working — and what should I change next?**

- **Adaptive, not static** — maintenance calories are learned from your logged intake vs. smoothed scale weight instead of a fixed formula.
- **Prescriptive** — every exercise gets a concrete weight × reps × RIR target for the next session, updated from your last performance and today’s readiness.
- **Honest about uncertainty** — forecast cones, TDEE confidence intervals and AI estimates are clearly labelled, never silently trusted, always editable.
- **Score-driven** — Momentum (0–100), a weekly scorecard out of 30, seven progress metrics, daily missions with XP, readiness, streaks, e1RM trends and plateau alerts give you things to chase that aren’t just the scale.
- **Periodised** — 12-week block map with planned deloads (weeks 5 & 10), week-7 diet break, finish phase, and grow phases (weeks 13–28) with a built-in playbook for plateaus, exam weeks and travel.
- **Local-first & private** — single-user, self-hosted, local LLM on your own GPU, SQLite in a Docker volume, zero paid APIs, zero telemetry.
- **Actually pleasant to use** — a warm editorial body lab: serif headlines, Graphite + Ice Cyan + apricot accents, phone-first PWA with Web Push reminders.

### At a glance

| | |
|---|---|
| **Runtime** | Docker Compose: one `soma` app container + `soma-watchdog`, host networking on **`:8642`**, SQLite WAL in volume `soma_data` |
| **AI** | Local Ollama — `qwen3.5:4b` (meal text + coach) and `qwen3-vl:8b-instruct` (food photos); deterministic rules fallback when Ollama is offline |
| **Frontend** | React 19 · Vite 8 · TypeScript · Tailwind v4 · Phosphor icons · Fontsource variable fonts · hand-built SVG charts |
| **Backend** | FastAPI · SQLite · stdlib-only ML models · bcrypt auth · Web Push (VAPID) · gzip + immutable asset caching |
| **Backups** | Host systemd timer → short-lived one-shot container → compressed, verified, rotated `.tar.gz` in `./backups` (one/day, 7 daily + 4 weekly + 2 monthly) |
| **Design** | **Graphite + Ice Cyan + Warmth** — Instrument Serif, Instrument Sans, Geist Mono · WCAG 2.2 AA palette · reduced-motion support |
| **Network** | App binds `0.0.0.0:8642` for LAN + your own Cloudflare Zero Trust tunnel (no bundled tunnel container) |

---

## Screenshots

> Rendered from the production build using the fictional demo account, at **1440×1000** desktop and **390×844 @2x** mobile.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/today-desktop.webp" alt="Soma Today dashboard — greeting, trend weight, 12-week forecast, fuel ring, readiness, Momentum, missions" /><br/><sub><b>Today</b> — a human greeting, trajectory, fuel ring, readiness rail, Momentum &amp; daily missions</sub></td>
<td width="50%"><img src="docs/screenshots/nutrition-desktop.webp" alt="Soma Nutrition — calorie ring, macro bars, meal timeline, water, 7-day chart" /><br/><sub><b>Nutrition</b> — macro ring, colour-coded fuel bars, editorial meal timeline, water &amp; 7-day intake</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/training-desktop.webp" alt="Soma Training — 5-day split, program block, next-session targets with RIR autoregulation" /><br/><sub><b>Training</b> — periodised block, 5-day split, next-session targets, rationale &amp; machine guides</sub></td>
<td><img src="docs/screenshots/body-desktop.webp" alt="Soma Body — trajectory chart with forecast cone, composition, scenario planner, measurements" /><br/><sub><b>Body</b> — trajectory forecast cone, composition, Monte-Carlo scenario planner, measurements</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/insights-desktop.webp" alt="Soma Insights — local LLM coach, weekly scorecard, seven progress metrics, model lab" /><br/><sub><b>Insights</b> — warm local coach card, weekly scorecard /30, seven progress metrics &amp; model lab</sub></td>
<td><img src="docs/screenshots/session-desktop.webp" alt="Soma session logger — per-set targets, RIR selector, rest timer, finish flow" /><br/><sub><b>Session logger</b> — live timer, RIR selector, per-set targets, rest countdown, finish &amp; PR detection</sub></td>
</tr>
</table>

<table>
<tr>
<td width="25%"><img src="docs/screenshots/today-mobile.webp" alt="Soma Today on phone" /><br/><sub><b>Today</b> — greeting &amp; trend</sub></td>
<td width="25%"><img src="docs/screenshots/nutrition-mobile.webp" alt="Soma Nutrition on phone" /><br/><sub><b>Nutrition</b> — fuel &amp; meals</sub></td>
<td width="25%"><img src="docs/screenshots/training-mobile.webp" alt="Soma Training on phone" /><br/><sub><b>Training</b> — block &amp; split</sub></td>
<td width="25%"><img src="docs/screenshots/insights-mobile.webp" alt="Soma Insights on phone" /><br/><sub><b>Insights</b> — coach &amp; scores</sub></td>
</tr>
</table>

<details>
<summary><b>More screens</b> — Login, Body, Cardio, Settings &amp; mobile extras</summary>
<br/>
<table>
<tr>
<td width="50%"><img src="docs/screenshots/login-desktop.webp" alt="Soma login — editorial serif statement on warm graphite with sculpted Soma logo mark" /><br/><sub><b>Login</b> — “Your body is a system. Read it.” in Instrument Serif beside the sculpted Soma mark</sub></td>
<td width="50%"><img src="docs/screenshots/login-mobile.webp" alt="Soma login on phone" /><br/><sub><b>Login (mobile)</b> — compact serif hero above the access form</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/cardio-desktop.webp" alt="Soma Cardio — incline walks, steps, VDOT run projections" /><br/><sub><b>Cardio</b> — 9/6 incline preset, steps chart, activity log, Daniels VDOT race projections</sub></td>
<td><img src="docs/screenshots/settings-desktop.webp" alt="Soma Settings — profile, targets, reminders, local AI, export" /><br/><sub><b>Settings</b> — profile, targets, reminders, local AI status, baselines, export</sub></td>
</tr>
</table>
<table>
<tr>
<td width="25%"><img src="docs/screenshots/session-mobile.webp" alt="Soma session on phone" /><br/><sub>Session</sub></td>
<td width="25%"><img src="docs/screenshots/body-mobile.webp" alt="Soma Body on phone" /><br/><sub>Body</sub></td>
<td width="25%"><img src="docs/screenshots/cardio-mobile.webp" alt="Soma Cardio on phone" /><br/><sub>Cardio</sub></td>
<td width="25%"><img src="docs/screenshots/settings-mobile.webp" alt="Soma Settings on phone" /><br/><sub>Settings</sub></td>
</tr>
</table>
</details>

---

## Design system — **Graphite + Ice Cyan + Warmth** (v6)

<p align="center">
  <img src="docs/brand/palette.webp" alt="Soma palette — Graphite + Ice Cyan + Warmth" width="100%" />
</p>

**A warm editorial body lab — not a cold dashboard, not AI slop.** Soma treats tracking as a daily ritual of self-knowledge rather than surveillance. Warm graphite surfaces replace crushed black; warm bone copy replaces blue-white terminal text; **Ice Cyan** carries precision, actions and data; a restrained **Sun / apricot** accent appears in human moments — rest days, streak badges, the coach’s voice, a warm glow. Full contract in [`DESIGN.md`](DESIGN.md).

### Logo & identity

<p align="center">
  <img src="docs/brand/soma-mark.webp" alt="Soma logo mark — sculpted bone S ribbon with an Ice Cyan light seam and apricot orb on a graphite squircle" width="168" />
</p>

- **The mark — a body in motion, measured.** A soft-sculpted bone **S** ribbon flows through a warm graphite squircle. A frozen **Ice Cyan** light seam traces the body of the S and a single **apricot orb** rests near its base — the human signal inside the measurement. Cool ice light from the upper-right and warm sun light from the lower-left tie it directly to the Soma palette.
- **Wordmark:** monochrome **Instrument Serif** `Soma` with a Geist Mono `BODY LAB` tag; live text in the app, paired with the rendered mark at 34–38 px in the sidebar, mobile top bar and login.
- **Logo system & formats:** the supplied 2048 px master was cropped to the squircle tile, corners masked to 342 px radius, and exported as optimised assets — `frontend/src/assets/soma-mark.webp` (256 px UI), `docs/brand/soma-mark.webp` (512 px brand), `icon-192/512.png` (transparent rounded), `apple-touch-icon.png` (180 px), `icon-maskable-512.png` (full-bleed safe zone) and `docs/screenshots/soma-icon.png`. Banner, palette artwork and all README renders use the same mark.

### Typography — the best of editorial + functional

| Family | Role | Why it earns its place |
|---|---|---|
| **Instrument Serif** (400 + true italic) | Wordmark, login statement, page/sheet/empty/meal titles | High-contrast editorial display from Instrument; italic adds warmth (`system.`) without a second display font |
| **Instrument Sans** (variable 400–700) | Body, card titles, buttons, forms, metric numerals & gauges (tabular) | Same foundry pedigree as the serif; calm, readable UI at dense data sizes |
| **Geist Mono** (variable 500–600) | Overlines, field labels, badges, chart axes, nav indices, status strips | Clean telemetry legend — reserved for real instrumentation, never headings |

### Color system

| Role | Token | Hex |
|---|---|---|
| Page ink | `--bg` | `#0C0D0E` |
| Surface | `--surface` | `#141517` |
| Surface raised | `--surface-raised` | `#1B1D20` |
| Surface hover | `--surface-hover` | `#25272B` |
| Field | `--field` | `#0E1012` |
| Hairline | `--line` | `#2B2E33` |
| Hairline strong | `--line-strong` | `#41464D` |
| Text primary (warm bone) | `--text` | `#F5EFE6` |
| Text secondary (warm grey) | `--text-2` | `#B4AEA4` |
| Text muted | `--text-3` | `#8F897E` |
| **Ice Cyan — precision** | `--ice` | `#6FE3FF` |
| Ice hover / ink | `--ice-hover` / `--ice-ink` | `#9DEEFF` / `#04171D` |
| **Sun — human warmth** | `--sun` | `#FFAE76` |
| Sun hover / ink | `--sun-hover` / `--sun-ink` | `#FFC092` / `#291205` |
| Success | `--ok` | `#67E0AE` |
| Warning / carbs | `--warn` | `#F2C95E` |
| Danger / fat | `--bad` | `#FF6F82` |
| Info / water | `--info` | `#8CA0FF` |
| Sleep / violet | `--violet` | `#B9A4FF` |

### What makes the layouts feel human

- **Editorial hierarchy** — sentence-case serif page titles (“Today”, “Insights”), serif meal headings (Breakfast / Lunch / Snack), Instrument Sans card copy, Geist Mono only for real telemetry.
- **Human copy** — time-aware greeting on Today (`Good evening, Alex`), “Welcome back.”, “One more weigh-in” instead of dead empty space, `+ Add` instead of an ambiguous floating icon.
- **Rhythm, not card soup** — primary data surfaces keep their hairline cards; secondary Today sections (Coach signal, This week, Quick log) go borderless (`.card-quiet`) with a single hairline, while human moments glow warm (`.card-warm`).
- **Colour with meaning** — Ice Cyan for actions and data; Sun for rest/streak/coach; protein / carbs / fat / fibre bars each carry their own semantic hue; sleep is lavender.
- **No overlapping FAB** — the mobile top bar carries a compact `+ Add` pill inside a 44 px target, leaving card content untouched.
- **Motion with restraint** — page enter, staged login reveal, one-shot trajectory draw-in, sparkline/area fade, 240 ms nav-rail scale, 0.96–0.985 touch press. `prefers-reduced-motion` disables all of it; no decorative loops.
- **Accessible by numbers** — `--text` on surface ≈ 16.0:1, `--text-2` ≈ 8.3:1, `--text-3` ≈ 5.3:1, Ice on ink ≈ 13.1:1, Sun on ink ≈ 10.7:1, Ice ink on Ice ≈ 12.3:1, Sun ink on Sun ≈ 9.8:1. Zero horizontal overflow from 320 px up.

---

## Architecture

```mermaid
flowchart LR
    Phone["Phone / browser<br/>(HTTPS via your Zero Trust hostname)"] -->|HTTPS| CF["Your Cloudflare Zero Trust tunnel<br/>(managed by you, outside compose)"]
    Desktop["Desktop / LAN browser<br/>http://<host-LAN-IP>:8642"] --> App
    CF -->|HTTP to host port 8642| App["soma app container<br/>FastAPI + React dist<br/>host network 0.0.0.0:8642"]
    App --> DB[("soma_data volume<br/>SQLite WAL")]
    App --> OLLAMA["Host Ollama :11434<br/>qwen3.5:4b · qwen3-vl:8b"]
    Timer["soma-backup.timer<br/>host systemd user timer<br/>hourly guard · max 1 archive/day"] -->|backup-daily.sh| Backup["short-lived backup container<br/>one-shot · online .backup · gzip · verify"]
    Backup -->|reads live DB| DB
    Backup -->|tar.gz · 0600| Backups["./backups<br/>7 daily · 4 weekly · 2 monthly"]
    Watchdog["soma-watchdog<br/>20s health/state loop"] -.->|restart if stopped/unhealthy| App
```

| Container | Image | Role | Resources (measured idle) |
|---|---|---|---|
| `soma` | `soma-fitness:latest` (342 MB multi-stage build) | FastAPI API + static PWA, bound on **`0.0.0.0:8642`** for LAN + your tunnel, host networking for local Ollama | ~54 MiB / 1 GiB limit |
| `soma-watchdog` | `docker:27-cli` | Restarts `soma` if exited or unhealthy | <1 MiB / 64 MiB limit |

**Backups are not a running service.** The host `soma-backup.timer` triggers `scripts/backup-daily.sh` hourly; it skips when today’s archive already exists or Soma is not running, otherwise it starts a short-lived `backup` container (`--profile backup`) that exits in about a second. One always-on Soma app process.

**No built-in tunnel.** Soma listens on LAN port **8642** for your own Cloudflare Zero Trust tunnel (`http://127.0.0.1:8642` for a host connector, or `http://<host-LAN-IP>:8642` from the LAN).

- **Persistent volume:** Docker named volume `soma_data` → `/app/data` (SQLite DB `soma.db` + WAL, progress photo uploads, VAPID keys). Survives container recreation and upgrades.
- **Auto-start:** `restart: unless-stopped` on `soma` and `soma-watchdog`; Docker enabled at boot; watchdog recovers a crashed/stopped app; `soma-backup.timer` is `Persistent=true` under the systemd user manager (lingering enabled), so missed daily backups catch up after boot/login. Run `./scripts/start.sh` after a fresh clone or to rebuild.
- **Port:** host **`8642`** on `0.0.0.0` (`SOMA_PORT` in `.env` to change). Chosen away from common dev defaults (3000, 5173, 8000, 8080, 8787 Wrangler) and occupied local ports; on this Fedora host firewalld already allows `8097–65535/tcp`.
- **Health:** `/api/health` every 30 s (15 s start period, 3 retries, `{"ok":true,"service":"soma","version":"1.0.0"}`).
- **Logging:** json-file driver capped at 10 MB × 3 files per container.

### Backend & frontend

- **FastAPI** app in `backend/app` — routers for auth, profile, nutrition, workouts, body, cardio, daily, dashboard, insights, AI, push and reminders.
- **SQLite** (WAL) with schema in `backend/app/schema.sql`: 19 tables covering users/sessions, profile, foods/food_logs/recipes, body_logs/daily_logs/cardio_logs/photos, exercises/plan/sessions/sets/baselines, reminders/push subscriptions, AI cache.
- **ML modules** (`backend/app/ml`): `tdee.py` (Kalman, forecast, recommendation), `strength.py` (e1RM, progression, plateau), `readiness.py`, `bodycomp.py`, `running.py`, `coach.py`.
- **Services:** `analytics.py` (daily series, TDEE orchestrator, readiness, momentum), `llm.py` (Ollama client, model resolver, prompts), `push.py` (VAPID, Web Push, scheduler loop), seed catalogues (`foods_seed.py` 123 foods, `plan_seed.py` 57 exercises + 5-day plan).
- **Auth:** single-user first registration (blocked afterwards), bcrypt (cost 12), opaque 256-bit session tokens stored hashed, httpOnly SameSite=Lax cookie, 180-day expiry, login rate limit, security headers, CORS restricted to localhost dev/prod origins.
- **Performance pragmas:** WAL, `synchronous=NORMAL`, 20 MB page cache, `temp_store=MEMORY`, `busy_timeout=5000`, 128 MB mmap; gzip for responses ≥800 B; immutable cache headers on hashed assets, no-cache on `index.html` and `sw.js`.
- **Frontend:** React 19 + Vite 8 + TypeScript + Tailwind v4, Phosphor icons, `@zxing/browser` (lazy-loaded only when barcode tab opens), self-hosted Fontsource fonts, hand-built SVG charts (no chart library). Route-level code splitting: main bundle ~407 KB (123 KB gzip) + per-page chunks 6–27 KB.

---

## Features

### Today
- Trend weight with 12-week forecast range and goal progress; calendar-aware snapshot and sparkline draw-in.
- Fuel ring: calories remaining/over, colour-coded protein/carbs/fat/fibre bars.
- Readiness score (0–100) + ACWR zone, steps, water and sleep tiles.
- Today’s workout card (rest-day handling, next-session preview, in-progress resume, done state).
- **Momentum score (0–100)** with six visible components, **daily missions / 100 XP**, weekly **scorecard out of 30** badge, warm streak badge.
- Top coach signals, weekly summary, quick log actions.

### Nutrition & AI food logging
- **123 curated foods** with per-100 g kcal, protein, carbs, fat, fibre, sugar, sodium — built around Indian staples (roti, dal, soya chunks, paneer, tofu, curd, milk, cooked dishes, snacks, fruit, seeds, whey) plus common packaged items.
- **Search + portion picker** (servings or grams, live macro preview), favourites.
- **AI text meal entry** — type or dictate *“2 roti, 100g paneer, 1 katori dal, 1 scoop whey with 250ml milk”* → local model splits items, converts portions to grams, matches against the food database, shows an editable confirmation, then logs.
- **AI photo meal entry** — snap a plate → client compresses to ≤1024 px JPEG → local **Qwen3-VL 8B** estimates items & grams → same editable confirmation.
- **Barcode scan** — camera scanner (`@zxing/browser`) + Open Food Facts lookup, cached locally.
- **Custom foods** (per-serving label → stored per-100 g) and **recipe builder** (ingredients × grams → per-serving macros, one-tap log).
- **Water tracker** (+250 / +500 / +1 L quick adds), **7-day kcal/protein chart**, protein hit days, daily target tracking.
- Full food log editing & deletion with snapshotted macros.

### Training
- Preloaded **5-day muscle-first recomp split** — Mon Upper A · Tue Lower A · Wed Rest · Thu Push · Fri Pull + Arms · Sat Lower B + Core/Neck · Sun Rest (~60–75 min/session, 5:00 pm slot). Every muscle 2×/week, arms 2–3×/week, machine-first legs (no squat rack or deadlift required), RIR 2–3 compounds and RIR 1 last isolation set.
- **57-exercise library** with search & muscle filters — dumbbells, barbell, cables, bodyweight, and **Life Fitness machines** (including Hip Adduction, Single-Leg Press and machine alternatives) with machine-specific setup guidance.
- **Program block dashboard**: week counter from your program start date, current phase, planned deload and diet-break flags, guidance for training/food/checkpoint, expandable **weeks 1–28 block map** and the full **playbook** (3-week plateau rule, fix order, exam/fest minimum sessions A/B, travel day, 10-minute rule, 80/20 & diet breaks, recovery flags, glow-up checklist, vegetarian watch-list).
- **Next-session targets** per exercise: suggested load × per-set reps × target RIR, action badge (`Increase` / `Hold` / `Reduce` / `Calibrate`), confidence, plain-English rationale.
- **Live session logger**: timer, rest countdown, per-set weight/reps/RIR entry, delete/edit sets, exercise setup & cues, finish sheet with session RPE + notes, automatic **PR detection**.
- **Analytics**: e1RM trends, slope (kg/week), weekly volume, muscle-group set balance, recent sessions, plateau watch, week streak, 90-day tonnage.
- Edit the plan (sets/reps/RIR/notes/exercise swaps, add/remove exercises) through the plan API; edit strength baselines in Settings.

### Body
- **Trajectory chart** — raw weigh-in dots, Kalman trend line, dashed 12-week forecast cone (p10–p90), goal line, hover/tap tooltips, one-shot draw-in.
- **Body composition** — US Navy tape estimate (waist + neck [+ hip]) with Deurenberg BMI fallback, lean/fat mass, BMI, FFMI.
- **Scenario planner** — calorie & weeks sliders re-run 400 Monte-Carlo futures live.
- **9 tape measurements** (weight, waist, neck, hip, chest, arm, forearm, thigh, calf) with first-vs-latest deltas.
- **Progress photos** (front/side/back, dated, delete, local uploads served only to the signed-in owner).
- Adaptive TDEE card with confidence state and 90% CI.

### Cardio
- Log incline walks / walks / runs / cycling / elliptical / stairs / sports / other — duration, distance, incline, **speed**, average HR, notes; **ACSM equation calorie estimation** when calories are blank; one-tap **9/6 incline walk** preset (9% incline, 6 km/h, 25 min — Life Fitness treadmill).
- Steps logging and 14-day steps chart, weekly duration chart, activity log.
- **Run projection** — Daniels VDOT from your best logged run → equivalent 5K / 10K / half / marathon times, Riegel secondary, pace/km.

### Insights
- **Local LLM coach summary** (`qwen3.5:4b`) — headline, 2–3 sentence readout grounded in real numbers, 3 actions; content-addressed cache invalidates when logged data changes. Warm Sun-accented coach card.
- **Weekly scorecard out of 30** — training sessions (5) · protein days (6) · sleep 7h+ nights (5) · 8k+ step days (6) · food-log days (4) · at least one rep/weight PR (4); zones 24–30 green / 18–23 amber / <18 simplify / no-data state on fresh installs.
- **Seven progress metrics** — strength log (+PR), 7-day weight average, waist at navel, progress photos, flexed arm tape, gym feel (energy), weekly habit score. Flat scale + smaller waist + stronger lifts = recomposition working; don’t cut calories.
- **Anti-plateau protocol** — 3-week rule, one-change-at-a-time fix order (sleep → log accuracy → steps → trim 100–150 kcal → training variation/deload), recovery flags.
- **Signal feed** — deterministic rule insights (trend pace, protein, calorie budget, training consistency, sleep, steps, plateaus, body-fat reality check).
- **Adaptive TDEE lab**, **calorie recommendation**, **trajectory forecast**, **readiness breakdown** and **model registry** — every model documented with method, status and inputs.

### Body, habit & daily tracking
- Daily check-in: sleep hours & quality, soreness, energy, mood (1–5), steps, creatine.
- Water quick-adds, body weight quick-add, logging streak, 7-day averages.
- **Momentum score** + **daily missions**: workout/rest-day steps, protein, calories, water, steps, sleep, weigh-in, creatine, check-in.

### Settings & platform
- Profile, goal weight, rate, activity, bedtime/wake, daily targets with **Auto-fill from model**; strength baselines editor.
- **Web Push reminders** — VAPID keys auto-generated, subscription management, test push, editable times/enable toggles for weigh-in, breakfast, gym, dinner, wind-down and weekly review.
- Local AI status (Ollama online, text/vision models ready).
- **Change password** (requires current password), JSON export of everything, logout. Progress photos are private via authenticated `/uploads/{filename}`.

---

## Trackers & scores

| Metric | Where | What it tells you |
|---|---|---|
| Trend weight + rate (kg/wk) | Today / Body | True direction after water noise |
| 12-week forecast range | Today / Body / Insights | Expected trajectory with uncertainty |
| Adaptive TDEE + 90% CI + confidence | Insights / Today | Learned maintenance and how sure the model is |
| Calorie recommendation | Insights / Settings | Intake for your goal rate |
| **Momentum score (0–100)** | Today | 7-day weighted adherence (training 25 · protein 25 · calories 15 · sleep 15 · steps 10 · weigh-ins 10) |
| **Daily missions / XP** | Today | 9 concrete actions worth 100 XP/day |
| **Weekly scorecard /30** | Today / Insights | Sessions + protein days + sleep nights + step days + food logs + rep/weight PR; green 24–30 / amber 18–23 / simplify <18 |
| **Seven progress metrics** | Insights | Strength log, 7-day weight average, waist at navel, photos, flexed arm tape, gym feel, habit score |
| **Program block week & phase** | Training | Foundation → Deload week 5 → Build (diet break week 7) → Deload week 10 → Finish → Grow weeks 13–28 |
| **Readiness score (0–100)** | Today / Insights | Sleep, freshness, energy, mood, load balance |
| ACWR | Today / Insights | Acute:chronic workload ratio (0.8–1.3 optimal) |
| Next-session target | Training / Session | Weight × reps × RIR per set + rationale |
| e1RM, slope, PRs, plateau | Training / exercise detail | Per-exercise strength trajectory |
| Sets per muscle/week | Training | Volume balance vs. 10–20 set target |
| Protein/calorie hit days | Nutrition / Insights | Adherence to targets |
| Steps, water, sleep, creatine | Today / Cardio | Daily habit levers |
| Body fat, lean/fat mass, FFMI, waist | Body | Composition direction |
| VDOT + race predictions | Cardio | Running fitness |

---

## Models & accuracy

| Model | Approach | Notes |
|---|---|---|
| **Adaptive TDEE** | Two-state Kalman filter `[true weight, expenditure]`; 7700 kcal/kg; robust to scale outliers; imputes missing intake with trailing 7-day mean; inflation of process noise on partial days | Blends 60/40 with Mifflin–St Jeor prior until calibrated; confidence `calibrating → building → calibrated` (21+ paired days, SD ≤ 180 kcal) |
| **Trajectory forecast** | 400 Monte-Carlo futures; intake noise N(0,110 kcal); adaptive thermogenesis −18 kcal per kg lost; Forbes-style lean/fat partition | Weekly median + p10–p90, end weight/BF/lean |
| **Calorie recommendation** | Energy balance solved for goal rate, clamped to 150–700 kcal deficit, ≥1450 kcal, rounded to 10 | Shows range + expected kg/wk |
| **Next-session targets** | RIR-adjusted e1RM (Epley + RIR), recency-weighted slope (half-life 3 sessions), double progression with per-station increments, readiness autoregulation (`<55` downgrades increases to hold + 3 RIR), baseline calibration | Confidence low/medium/high by history count; every action has a one-sentence reason |
| **Plateau detector** | ≥4 sessions, slope ≤ 0.05 kg/wk, ≥18 days since last all-time e1RM improvement | Surfaces in Training + Insights with fix options |
| **Readiness & ACWR** | Foster session-RPE load; 7-day ÷ mean 28-day weekly load; weighted composite of sleep duration/quality, inverse soreness, energy, mood, load balance | No check-in → readiness `null`, not fabricated |
| **Momentum** | Weighted 7-day adherence score + daily XP missions | Every component score is visible |
| **Weekly scorecard & seven metrics** | Sessions (5) + protein days (6) + sleep 7h+ nights (5) + 8k step days (6) + food-log days (4) + rep/weight PR (4) = 30; PRs detected by e1RM vs prior finished sessions | No-data state until the first week is logged; flat-scale coach signal checks waist + strength before warning |
| **Program block** | Date-derived phases over a configurable start date: 12-week block map + grow weeks 13–28, deload/diet-break detection, protocols | `GET/PUT /api/program` |
| **Body composition** | US Navy circumference formula; Deurenberg BMI fallback | ±3–4% vs DEXA; use waist trend + photos |
| **Running** | Daniels–Gilbert VDOT with binary-searched equivalent times; Riegel `T2 = T1(D2/D1)^1.06` | Uses best logged run |
| **Coach** | Deterministic rule engine always on; local LLM (`qwen3.5:4b`, JSON mode, no chain-of-thought) writes summary/actions from a numeric digest; content-addressed cache | Falls back to `rules` if Ollama is offline; scale-flat signal checks waist/strength so recomposition isn’t misread as a plateau |
| **AI meal parsing** | Local LLM extracts items with per-100 g macros; deterministic fuzzy matcher prefers cooked dishes for cooked-intent words and exact/substring matches; user confirms/edits before logging | Unmatched items marked `AI estimate — not in database` |

**Honest accuracy notes**

- **Adaptive TDEE** takes ~10 paired days to become informative and is labelled calibrated at 21+; expect ±150–300 kcal. Consistent logging bias cancels out because targets are expressed in logged units.
- **Calories**: home-cooked oil, ghee, paneer and soya portions dominate error — weigh them for 2–4 weeks. Every food logs per-100 g values and snapshots macros per entry.
- **AI parsing** is a first-pass estimate, never silently logged. Text parsing matches known foods against the database; photo portions are estimated by vision and should be confirmed.
- **Body fat** and **forecast** numbers are statistical estimates, not medical measurements.
- Nothing in Soma is medical advice.

Full equations and limitations: [`docs/MODELS.md`](docs/MODELS.md). Evidence & sources: [`docs/RESEARCH.md`](docs/RESEARCH.md).

---

## Quick start

### Prerequisites

- Docker Engine + Compose v2 (Docker service enabled at boot for auto-start)
- Optional: [Ollama](https://ollama.com) on the host for local AI (all ML models and app features work without it; AI parsing and coach summaries gracefully fall back)

### 1. Local LLM models (optional, recommended)

```bash
ollama pull qwen3.5:4b             # text meal parsing + coach summaries (~3.3 GB)
ollama pull qwen3-vl:8b-instruct   # food photo estimation (~6.2 GB)
```

The app resolves `OLLAMA_TEXT_MODEL` / `OLLAMA_VISION_MODEL` from env and automatically falls back to any compatible installed model if the configured one is missing.

### 2. Clone & launch

```bash
git clone https://github.com/BlackPool25/Soma-Fitness.git
cd Soma-Fitness
cp .env.example .env   # optional: change SOMA_PORT, timezone, backup retention
./scripts/start.sh
```

`start.sh` builds the image, starts `soma` + `soma-watchdog`, installs/refreshes the host backup timer (`soma-backup.timer`), waits for health and prints the local + LAN URLs.

- **Local/LAN:** `http://localhost:8642` or `http://<host-LAN-IP>:8642` (binds `0.0.0.0:8642`, no built-in tunnel container)
- **Your Cloudflare Zero Trust tunnel:** create the public hostname in Cloudflare and point its service at `http://127.0.0.1:8642` (connector on this host) or `http://<host-LAN-IP>:8642` (connector elsewhere on the LAN). Port `8642` is left open for it.
- **Firewall:** on Fedora firewalld, allow the port with `sudo firewall-cmd --add-port=8642/tcp --permanent && sudo firewall-cmd --reload` (already open on the reference host).
- **Phone / PWA / Notifications:** service workers, install and Web Push need HTTPS (or localhost) — open your Zero Trust HTTPS hostname in Android Chrome → **Install app / Add to Home screen**, then Settings → **Enable notifications on this device** → **Send test**.
- **First visit:** **Welcome to Soma** (email + password) → complete the 5-step baseline wizard → log a weigh-in + check-in.
- **Cookies:** keep `SOMA_COOKIE_SECURE=0` while you use both LAN HTTP and HTTPS; set it to `1` only if every browser reaches Soma through HTTPS.

### 3. First-week checklist

1. Weigh in each morning after the toilet, before food (the trend model loves data).
2. Use **AI text** or **search** for meals; confirm/adjust grams before logging.
3. Start the day’s session from **Training**; log RIR on every set.
4. Do the **check-in** (sleep, soreness, energy, mood) so Readiness and next-session targets adapt.
5. Check **Momentum** and daily missions — the goal is 80+ by hitting behaviours, not starving.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `SOMA_PORT` | `8642` | LAN port for the app (`0.0.0.0`, host networking) |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Host Ollama endpoint |
| `OLLAMA_TEXT_MODEL` | `qwen3.5:4b` | Text model for meal parsing + coach |
| `OLLAMA_VISION_MODEL` | `qwen3-vl:8b-instruct` | Vision model for photo meals |
| `SOMA_TZ` | `Asia/Kolkata` | Reminder + backup timezone |
| `SOMA_COOKIE_SECURE` | `0` | Set `1` only when every browser uses HTTPS (breaks direct LAN HTTP login) |
| `SOMA_VAPID_SUB` | `mailto:soma@localhost` | Web Push VAPID subject |
| `BACKUP_KEEP_DAILY/WEEKLY/MONTHLY` | `7` / `4` / `2` | Retention buckets |

Backup timing is managed by the host systemd user timer installed by `scripts/install-backup-timer.sh`: it checks hourly (`Persistent=true`) and creates at most one archive per day while Soma is running.

Runtime DB/secrets (`soma_data` volume), backups (`backups/`), `.env` and generated keys are excluded from git.

---

## Operations

All commands run from the repo root. Docker Compose is required.

```bash
# Start/rebuild everything, wait for health, print local + LAN URLs
./scripts/start.sh

# Status / logs / health
docker compose ps
docker compose logs -f app
journalctl --user -u soma-backup.service -n 30 --no-pager
curl -s http://localhost:8642/api/health

# Backup timer + manual backup now
systemctl --user list-timers soma-backup.timer
./scripts/backup-now.sh manual

# Verify + restore latest (or a named archive)
./scripts/restore.sh latest
./scripts/restore.sh soma-backup-2026-12-20_191856.tar.gz
```

| Topic | Detail |
|---|---|
| **Auto-start** | `restart: unless-stopped` on `soma` and `soma-watchdog`; `docker` service enabled at boot; watchdog loop restarts an exited/unhealthy app every 20 s; `soma-backup.timer` is `Persistent=true` (hourly catch-up guard, max one archive/day) |
| **Port** | Host **`8642`** on `0.0.0.0`, host networking; change with `SOMA_PORT` in `.env` then `docker compose up -d`. TLS/Zero Trust handled by you |
| **Volumes** | `soma_data` (DB `soma.db`, uploads, VAPID keys); `./backups` host directory mounted only into the short-lived backup container |
| **Upgrades** | `git pull && docker compose up -d --build --remove-orphans` — named volume and backups persist |
| **Health** | App `/api/health` every 30 s; compose waits for healthy before starting watchdog |
| **Resources** | idle ≈ 55 MB RAM across the two running containers, <0.1% CPU (idle), 342 MB image; limits 1 GiB / 64 MiB (short-lived backup job 256 MiB) |
| **Logs** | json-file capped 10 MB × 3 files per container |
| **Dev mode** | `cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --port 8642` + `cd frontend && pnpm install && pnpm dev` (Vite on 5173 proxies `/api` & `/uploads` to 8642) |
| **Tests** | `cd backend && pytest tests -q` · `cd frontend && pnpm typecheck && pnpm build` |

---

## Backups & restore

**Design:** small, regular, compressed, verified, boring to operate.

- **What:** consistent SQLite snapshot via SQLite’s online backup API (safe while the app is running / WAL mode), all of `uploads/`, VAPID keys, and a `manifest.json` (schema counts, DB SHA-256, integrity result, app version, label, created_at).
- **Format:** `backups/soma-backup-YYYY-MM-DD_HHMMSS.tar.gz` — gzip level 6, mode `0600`. Empty install compresses to ~17 KB; a year of logs is still a few MB.
- **When:** host systemd user timer `soma-backup.timer` checks hourly (`OnCalendar=hourly`, `Persistent=true`); `scripts/backup-daily.sh` creates at most **one backup per calendar day** (`SOMA_TZ`) and only while `soma` is running. Missed runs catch up on next boot/login. No always-on backup container.
- **Retention:** newest always kept + up to **7 daily** + **4 weekly** + **2 monthly** buckets (deduplicated, max ~13 archives, usually 7–11). Old archives rotate automatically.
- **Verification:** `--verify` checks manifest, DB SHA-256 and `PRAGMA integrity_check` without touching live data.
- **Restore:** `./scripts/restore.sh latest` verifies the archive, stops app + watchdog to freeze writes, restores `soma.db` + uploads + VAPID keys atomically into `soma_data`, restarts the stack and waits for `/api/health`.
- **Offsite copy (optional):** `./backups` is a normal host directory — sync it to encrypted cloud storage or a second disk for 3-2-1 safety.
- **Privacy:** backups contain personal health data and the VAPID private key. Never commit `backups/`, `data/` or `.env` (already gitignored).

```bash
./scripts/backup-now.sh pre-upgrade                            # one compressed backup + prune
./scripts/install-backup-timer.sh                              # install/refresh hourly catch-up timer
systemctl --user list-timers soma-backup.timer                 # inspect schedule
docker compose --profile backup run --rm --no-deps backup --list
docker compose --profile backup run --rm --no-deps backup --verify latest
docker compose --profile backup run --rm --no-deps backup --prune
./scripts/restore.sh latest                                    # verify -> stop -> restore -> start -> health check
```

---

## Security & privacy

- **Local by default:** DB, uploads, VAPID keys, logs and backups stay on your machine; no analytics, telemetry or third-party calls except an optional Open Food Facts lookup when you scan a barcode and local Ollama requests to `127.0.0.1`.
- **Account:** single user; registration closes after the first account; bcrypt hashes (cost 12); hashed opaque session tokens; httpOnly SameSite=Lax cookie; login rate-limiting (8 failures / 5 min per IP); change-password endpoint verifies current password; security headers (`nosniff`, `DENY` frame, referrer policy, camera constrained to self). **Progress photos are private:** `/uploads/{filename}` checks the session and photo ownership before serving.
- **Network:** the app binds `0.0.0.0:8642` for LAN and your own Cloudflare Zero Trust tunnel; use a strong password before exposing beyond LAN. Set `SOMA_COOKIE_SECURE=1` only when every browser reaches Soma over HTTPS (otherwise direct LAN HTTP login fails). TLS terminates at your Zero Trust tunnel. Single-user — never leave registration open on an untrusted network.
- **Repo hygiene:** `.gitignore` and `.dockerignore` exclude `data/`, `backups/`, `.env`, keys, logs; demo screenshots/tests use fictional data.
- **Model safety:** LLM prompts constrain output to JSON schemas; parsed meals always require confirmation; no patient/medical advice claims.

---

## Project layout

```
Soma-Fitness/
├── DESIGN.md                     # Soma design system — Graphite + Ice + Warmth (tokens, type, motion, a11y)
├── Dockerfile                    # multi-stage Node 24 build → Python 3.12 slim, non-root uid 1000 (soma)
├── docker-compose.yml            # soma app 0.0.0.0:8642 · soma-watchdog · one-shot backup profile · soma_data volume
├── docs/
│   ├── MODELS.md                 # equations, calibration, limitations
│   ├── RESEARCH.md               # evidence + sources behind programming, nutrition & ML choices
│   ├── brand/                    # Soma banner + palette artwork (webp)
│   └── screenshots/              # sanitised demo renders (webp) + Soma icon
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, gzip, cache headers, SPA serving, lifespan
│   │   ├── schema.sql            # SQLite schema (WAL)
│   │   ├── db.py / security.py / config.py
│   │   ├── ml/                   # tdee · strength · readiness · bodycomp · running · coach
│   │   ├── services/             # analytics · program · llm · push · seed catalogues (123 foods, 57 exercises, plan template)
│   │   └── routers/              # auth · profile · nutrition · workouts · body · cardio · daily · dashboard · insights · program · ai · push
│   ├── tests/                    # 9 ML unit tests + full API integration test
│   ├── requirements.txt          # runtime (lean: no scipy/sklearn)
│   └── requirements-dev.txt      # + pytest
├── frontend/
│   ├── public/                   # manifest.webmanifest, sw.js, Soma icons
│   ├── src/
│   │   ├── components/           # ui primitives, charts, shell, sheets, quick add
│   │   ├── pages/                # Login, Onboarding, Today, Nutrition, Training, Session, Body, Cardio, Insights, Settings, Primitives
│   │   ├── lib/                  # api, types, format, useFetch
│   │   └── state/                # auth + toasts
│   └── package.json / vite.config.ts / tsconfig.json
├── scripts/
│   ├── start.sh                  # build + up + wait healthy + print local/LAN URLs
│   ├── backup.py                 # backup / verify / prune / restore utility
│   ├── backup-now.sh / backup-daily.sh / restore.sh
│   ├── install-backup-timer.sh   # host systemd user timer for the daily backup guard
│   └── ...
├── .github/workflows/ci.yml      # backend tests + frontend typecheck/build
├── .env.example
└── LICENSE (MIT)
```

### API overview

OpenAPI docs at `/api/docs`. Groups: `/api/auth/*` (incl. change-password), `/api/profile/*`, `/api/foods/*`, `/api/recipes/*`, `/api/nutrition/*`, `/api/workouts/*`, `/api/body/*`, `/api/cardio/*` (incl. speed_kmh), `/api/daily/*`, `/api/dashboard/today`, `/api/insights/*` (incl. `/weekly`), `/api/program`, `/api/ai/*`, `/api/push/*`, `/api/reminders/*`.

### Testing & verification

- **Backend:** 10 tests — Kalman TDEE recovery with noisy scales, sparse data, forecast bounds, Navy body fat, progression/hold/decrease/readiness/plateau, readiness/ACWR, VDOT/Riegel/ACSM calories, plus a full API flow (register → onboarding → foods → recipes → logs → daily/readiness → program/scorecard → session sets/finish → stats → cardio → insights → dashboard → export → auth → private uploads).
- **Frontend:** TypeScript strict check + production build in CI; Playwright mobile + desktop E2E covering login, food search, AI text parse/log, session logging/finish, measurements, photo upload, cardio, AI coach, target auto-fill, overflow checks (0 px) and console-error checks (0); screenshots regenerated in an isolated demo account (Alex Rao, fictional values).
- **Ops verified:** LAN port `8642` bound on `0.0.0.0` and reachable on the host LAN IP (HTTP 200), no bundled tunnel container, one-shot backup create/list/verify + retention prune, host timer install and skip-if-done guard, restore into volume, app crash recovery via watchdog (~16 s), gzip + immutable asset caching, two-container idle footprint (~55 MiB RAM).
- `/dev/primitives` showcases every UI primitive and state.

---

## Docs

- [`DESIGN.md`](DESIGN.md) — full Soma design system: Graphite + Ice Cyan + Warmth, Instrument Serif / Instrument Sans / Geist Mono, brand mark, research log, tokens, components, motion, accessibility.
- [`docs/MODELS.md`](docs/MODELS.md) — equations, calibration states, confidence rules and limits for every model.
- [`docs/RESEARCH.md`](docs/RESEARCH.md) — exercise science, nutrition, sleep, habit and local-AI research with sources.

## Tags

`soma` · `fitness` · `strength-training` · `nutrition-tracker` · `body-recomposition` · `machine-learning` · `local-first` · `pwa` · `fastapi` · `react` · `vite` · `typescript` · `tailwindcss` · `sqlite` · `docker` · `self-hosted` · `ollama` · `qwen` · `health-tech` · `open-source`

## License

[MIT](LICENSE) © 2026 Soma contributors. Use at your own risk; not medical advice. Consult a qualified professional for injuries or health conditions.
