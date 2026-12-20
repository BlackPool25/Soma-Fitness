<!-- OSMIUM — Training Lab -->
<p align="center">
  <img src="docs/screenshots/osmium-icon.png" width="88" alt="OSMIUM icon" />
</p>

<h1 align="center">OSMIUM <sub>· Training Lab</sub></h1>

<p align="center"><strong>Local-first AI fitness, nutrition &amp; strength analytics — a self-hosted PWA that turns daily logs into a calibrated growth engine.</strong></p>

<p align="center">
  <a href="https://github.com/BlackPool25/osmium-fitness/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/BlackPool25/osmium-fitness/ci.yml?branch=main&style=flat-square&label=CI&color=6FE3FF&labelColor=0A0B0C"></a>
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/license-MIT-6FE3FF?style=flat-square&labelColor=0A0B0C"></a>
  <img alt="Tests 10 passing" src="https://img.shields.io/badge/tests-10%20passing-6FE3FF?style=flat-square&labelColor=0A0B0C">
  <img alt="Docker" src="https://img.shields.io/badge/docker-compose%20ready-2496ED?style=flat-square&labelColor=0A0B0C&logo=docker&logoColor=white">
  <img alt="PWA" src="https://img.shields.io/badge/PWA-installable-6FE3FF?style=flat-square&labelColor=0A0B0C">
</p>
<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&labelColor=0A0B0C&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat-square&labelColor=0A0B0C&logo=fastapi&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&labelColor=0A0B0C&logo=react&logoColor=white">
  <img alt="Vite 8" src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&labelColor=0A0B0C&logo=vite&logoColor=white">
  <img alt="Tailwind CSS 4" src="https://img.shields.io/badge/Tailwind-4-38BDF8?style=flat-square&labelColor=0A0B0C&logo=tailwindcss&logoColor=white">
  <img alt="Local AI" src="https://img.shields.io/badge/AI-local%20Ollama-6FE3FF?style=flat-square&labelColor=0A0B0C">
</p>

<p align="center">
  <a href="#screenshots">Screenshots</a> ·
  <a href="#features">Features</a> ·
  <a href="#models--accuracy">Models</a> ·
  <a href="#design-system">Design</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#operations">Operations</a> ·
  <a href="#backups--restore">Backups</a> ·
  <a href="#docs">Docs</a>
</p>

> **Demo data notice:** every screenshot, test fixture and sample value in this repository uses a fictional demo account. No real health records, credentials, personal statistics or user data are stored in git. Runtime data lives in a Docker volume and `./backups` (both gitignored).

---

## Screenshots

<table>
<tr>
<td width="50%"><img src="docs/screenshots/today-desktop.webp" alt="Today dashboard — trend weight, forecast, calories, readiness, momentum, missions" /><br/><sub><b>Today</b> — trend weight, 12-week forecast, fuel ring, readiness, Momentum score, missions</sub></td>
<td width="50%"><img src="docs/screenshots/nutrition-desktop.webp" alt="Nutrition — calorie ring, macro bars, meal timeline, 7-day chart, water" /><br/><sub><b>Nutrition</b> — macro ring, meal timeline, water, 7-day intake chart</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/training-desktop.webp" alt="Training — 5-day plan, next-session targets with RIR autoregulation" /><br/><sub><b>Training</b> — 5-day split with next-session targets, rationale &amp; machine guides</sub></td>
<td><img src="docs/screenshots/body-desktop.webp" alt="Body — trajectory chart with forecast cone, composition, scenario planner, measurements" /><br/><sub><b>Body</b> — trajectory forecast cone, composition, scenario planner, tape measurements</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/insights-desktop.webp" alt="Insights — local LLM coach summary, signal feed, adaptive TDEE, readiness, model registry" /><br/><sub><b>Insights</b> — local LLM coach, signal feed, adaptive TDEE lab, model registry</sub></td>
<td><img src="docs/screenshots/session-desktop.webp" alt="Session logger — per-set targets, RIR selector, rest timer, finish flow" /><br/><sub><b>Session logger</b> — per-set targets, RIR selector, rest timer, finish &amp; PR detection</sub></td>
</tr>
</table>

<table>
<tr>
<td width="25%"><img src="docs/screenshots/today-mobile.webp" alt="Today on phone" /><br/><sub><b>Today</b></sub></td>
<td width="25%"><img src="docs/screenshots/nutrition-mobile.webp" alt="Nutrition on phone" /><br/><sub><b>Nutrition</b></sub></td>
<td width="25%"><img src="docs/screenshots/training-mobile.webp" alt="Training on phone" /><br/><sub><b>Training</b></sub></td>
<td width="25%"><img src="docs/screenshots/insights-mobile.webp" alt="Insights on phone" /><br/><sub><b>Insights</b></sub></td>
</tr>
</table>

<details>
<summary><b>More screens</b> — session, body, cardio, settings, login, mobile extras</summary>
<br/>
<table>
<tr>
<td width="25%"><img src="docs/screenshots/session-mobile.webp" alt="Session on phone" /><br/><sub>Session (mobile)</sub></td>
<td width="25%"><img src="docs/screenshots/body-mobile.webp" alt="Body on phone" /><br/><sub>Body (mobile)</sub></td>
<td width="25%"><img src="docs/screenshots/cardio-mobile.webp" alt="Cardio on phone" /><br/><sub>Cardio (mobile)</sub></td>
<td width="25%"><img src="docs/screenshots/settings-mobile.webp" alt="Settings on phone" /><br/><sub>Settings (mobile)</sub></td>
</tr>
</table>
<table>
<tr>
<td width="50%"><img src="docs/screenshots/cardio-desktop.webp" alt="Cardio — incline walks, steps, run projection" /><br/><sub>Cardio — steps, activity log, Daniels VDOT run projections</sub></td>
<td width="50%"><img src="docs/screenshots/settings-desktop.webp" alt="Settings — profile, targets, reminders, local AI, export" /><br/><sub>Settings — profile, targets, reminders, local AI status, baselines, export</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/login-desktop.webp" alt="OSMIUM login" /><br/><sub>Login — Graphite + Ice Cyan launch screen</sub></td>
<td><img src="docs/screenshots/login-mobile.webp" alt="OSMIUM login mobile" /><br/><sub>Login (mobile)</sub></td>
</tr>
</table>
</details>

Screenshots use **Alex Rao**, a fictional demo account (`demo@osmium.local`) with synthetic sample data, captured from the production build at 1440×1000 (desktop) and 390×844 @2x (mobile).

---

## Why OSMIUM

Most fitness apps show you a scale weight and a calorie number. OSMIUM is built around one question: **is what I'm doing actually working, and what should I change next?**

- **Adaptive, not static** — your maintenance calories are learned from your logged intake vs. smoothed scale weight rather than a fixed formula.
- **Prescriptive** — every exercise gets a concrete weight × reps × RIR target for the next session, updated from your last performance and today's readiness.
- **Honest about uncertainty** — forecast cones, TDEE confidence intervals, AI estimates clearly labelled and always editable.
- **Score-driven** — Momentum (0–100), a weekly **scorecard out of 30**, seven progress metrics, daily missions with XP, readiness, streaks, e1RM trends and plateau alerts give you things to chase that aren't just the scale.
- **Periodised** — 12-week block map with planned deloads (weeks 5 & 10), week-7 diet break, finish phase, and grow phases (weeks 13–28) with a built-in playbook for plateaus, exam weeks and travel.
- **Local-first & private** — single-user, self-hosted, local LLM on your own GPU, SQLite in a Docker volume, zero paid APIs, zero telemetry.
- **Actually pleasant to use** — phone-first PWA that also feels like a proper desktop analytics lab; installable with Web Push reminders.

---

## Features

### Today
- Trend weight with 12-week forecast range and goal progress.
- Fuel ring: calories remaining/over, protein/carbs/fat/fibre bars.
- Readiness score (0–100) + ACWR zone, steps, water, sleep tiles.
- Today's workout card (rest-day handling, next session preview, in-progress resume, done state).
- **Momentum score (0–100)** with 6 visible components, **daily missions / 100 XP**, and a weekly **scorecard out of 30** badge.
- Top coach signals, weekly summary, quick log actions, logging streak.

### Nutrition & AI food logging
- **123 curated foods** with per-100 g kcal, protein, carbs, fat, fibre, sugar, sodium — built around Indian staples (roti, dal, soya chunks, paneer, tofu, curd, milk, cooked dishes, snacks, fruit, seeds, whey) plus common packaged items.
- **Search + portion picker** (servings or grams, live macro preview), favourites.
- **AI text meal entry** — type or dictate *"2 roti, 100g paneer, 1 katori dal, 1 scoop whey with 250ml milk"* → local model splits items, converts portions to grams, matches against the food database, shows an editable confirmation, then logs.
- **AI photo meal entry** — snap a plate → client compresses to ≤1024 px JPEG → local **Qwen3-VL 8B** estimates items & grams → same editable confirmation.
- **Barcode scan** — camera scanner (`@zxing/browser`) + Open Food Facts lookup, cached locally after first scan.
- **Custom foods** (per-serving label → stored per-100 g) and **recipe builder** (ingredients × grams → per-serving macros, one-tap log).
- **Water tracker** (+250 / +500 / +1 L quick adds), **7-day kcal/protein chart**, protein hit days, daily target tracking.
- Full food log editing & deletion with snapshotted macros.

### Training
- Preloaded **5-day muscle-first recomp split** — Mon Upper A · Tue Lower A · Wed Rest · Thu Push · Fri Pull + Arms · Sat Lower B + Core/Neck · Sun Rest (~60–75 min/session, 5:00 pm slot). Every muscle 2×/week, arms 2–3×/week, machine-first legs (no squat rack or deadlift required), RIR 2–3 compounds and RIR 1 last isolation set.
- **57-exercise library** with search & muscle filters — dumbbells, barbell, cables, bodyweight, and **Life Fitness machines** (including Hip Adduction, Single-Leg Press and machine alternatives) with machine-specific setup guidance (seat height, pad alignment, pivot points, plate/stack load conventions).
- **Program block dashboard**: week counter from your program start date, current phase, planned deload and diet-break flags, guidance for training/food/checkpoint, expandable **weeks 1–28 block map** and the full **playbook** (3-week plateau rule, fix order, exam/fest minimum sessions A/B, travel day, 10-minute rule, sleep-outranks-5am-walks, 80/20 & diet breaks, recovery flags, glow-up checklist, vegetarian watch-list).
- **Next-session targets** per exercise: suggested load × per-set reps × target RIR, action badge (`Increase` / `Hold` / `Reduce` / `Calibrate`), confidence, and plain-English rationale.
- **Live session logger**: timer, rest countdown, per-set weight/reps/RIR entry, delete/edit sets, exercise setup & cues, finish sheet with session RPE + notes, automatic **PR detection**.
- **Analytics**: e1RM trends, slope (kg/week), weekly volume, muscle-group set balance, recent sessions, plateau watch (with actionable advice), week streak, 90-day tonnage.
- Edit the plan (sets/reps/RIR/notes/exercise swaps, add/remove exercises) through the plan API; edit strength baselines in Settings.

### Body
- **Trajectory chart** — raw weigh-in dots, Kalman trend line, dashed 12-week forecast cone (p10–p90), goal line, hover/tap tooltips.
- **Body composition** — US Navy tape estimate (waist + neck [+ hip]) with Deurenberg BMI fallback, lean/fat mass, BMI, FFMI.
- **Scenario planner** — calorie & weeks sliders re-run 400 Monte-Carlo futures live.
- **9 tape measurements** (weight, waist, neck, hip, chest, arm, forearm, thigh, calf) with first-vs-latest deltas.
- **Progress photos** (front/side/back, dated, delete, local uploads).
- Adaptive TDEE card with confidence state and 90% CI.

### Cardio
- Log incline walks / walks / runs / cycling / elliptical / stairs / sports / other — duration, distance, incline, **speed**, average HR, notes; **ACSM equation calorie estimation** when calories are left blank; one-tap **9/6 incline walk** preset (9% incline, 6 km/h, 25 min — Life Fitness treadmill).
- Steps logging and 14-day steps chart, weekly duration chart, activity log.
- **Run projection** — Daniels VDOT from your best logged run → equivalent 5K / 10K / half / marathon times, Riegel secondary, pace/km.

### Insights
- **Local LLM coach summary** (`qwen3.5:4b`) — headline, 2–3 sentence readout grounded in real numbers, 3 actions; content-addressed cache invalidates automatically when your logged data changes.
- **Weekly scorecard out of 30** — training sessions (5) · protein days (6) · sleep 7h+ nights (5) · 8k+ step days (6) · food-log days (4) · at least one rep/weight PR (4); zones 24–30 green / 18–23 amber / <18 simplify / no-data state on fresh installs.
- **Seven progress metrics** — strength log (+PR), 7-day weight average, waist at navel, progress photos, flexed arm tape, gym feel (energy), weekly habit score. Flat scale + smaller waist + stronger lifts = recomposition working, don't cut calories.
- **Anti-plateau protocol** — 3-week rule, one-change-at-a-time fix order (sleep → log accuracy → steps → trim 100–150 kcal → training variation/deload), recovery flags.
- **Signal feed** — deterministic rule insights (trend pace, protein, calorie budget, training consistency, sleep, steps, plateaus, body-fat reality check).
- **Adaptive TDEE lab** — learned maintenance, formula prior, 90% CI, confidence, paired/weight/intake days, expenditure sparkline, trend rate.
- **Calorie recommendation** — solved from energy balance for your goal rate, with range.
- **Trajectory forecast** — 12-week end weight, p10–p90, BF%, lean mass.
- **Readiness breakdown** — every component bar + ACWR explanation.
- **Model registry** — documents each model, its method, status, inputs.

### Body, habit & daily tracking
- Daily check-in: sleep hours & quality, soreness, energy, mood (1–5), steps, creatine.
- Water quick-adds, body weight quick-add, logging streak, 7-day averages.
- **Momentum score** + **daily missions**: workout/rest-day steps, protein, calories, water, steps, sleep, weigh-in, creatine, check-in.

### Settings & platform
- Profile, goal weight, rate, activity, bedtime/wake, daily targets with **Auto-fill from model**.
- Strength baselines editor (calibration priors).
- **Web Push reminders** — VAPID keys auto-generated, subscription management, test push, editable times/enable toggles for weigh-in, breakfast, gym, dinner, wind-down, weekly review.
- Local AI status (Ollama online, text/vision models ready).
- **Change password** (requires current password), JSON export of everything, logout. Progress photos are served only to the signed-in owner via an authenticated `/uploads/{filename}` route.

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
| **Program block week & phase** | Training | Foundation → Deload week 5 → Build (diet break week 7) → Deload week 10 → Finish → Grow phases weeks 13–28 |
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
| **Trajectory forecast** | 400 Monte-Carlo futures; intake noise N(0,110 kcal); adaptive thermogenesis −18 kcal per kg lost; Forbes-style lean/fat partition (20% lean fraction protected vs 30% unprotected in deficit) | Weekly median + p10–p90, end weight/BF/lean |
| **Calorie recommendation** | Energy balance solved for goal rate, clamped to 150–700 kcal deficit, ≥1450 kcal, rounded to 10 | Shows range + expected kg/wk |
| **Next-session targets** | RIR-adjusted e1RM (Epley + RIR), recency-weighted slope (half-life 3 sessions), double progression with per-station increments, readiness autoregulation (`<55` downgrades increases to hold + 3 RIR), baseline calibration | Confidence low/medium/high by history count; every action has a one-sentence reason |
| **Plateau detector** | ≥4 sessions, slope ≤ 0.05 kg/wk, ≥18 days since last all-time e1RM improvement | Surfaces in Training + Insights with fix options |
| **Readiness & ACWR** | Foster session-RPE load; 7-day ÷ mean 28-day weekly load; weighted composite of sleep duration/quality, inverse soreness, energy, mood, load balance | No check-in → readiness `null`, not fabricated |
| **Momentum** | Weighted 7-day adherence score + daily XP missions | Every component score is visible |
| **Weekly scorecard & seven metrics** | Sessions (5) + protein days (6) + sleep 7h+ nights (5) + 8k step days (6) + food-log days (4) + rep/weight PR (4) = 30; PRs detected by e1RM vs prior finished sessions | No-data state until the first week is logged; flat-scale coach signal checks waist + strength before warning |
| **Program block** | Date-derived phases over a configurable start date: 12-week block map + grow weeks 13–28, deload/diet-break detection, protocols | `GET/PUT /api/program` |
| **Body composition** | US Navy circumference formula; Deurenberg BMI fallback | ±3–4% vs DEXA; use waist trend + photos |
| **Running** | Daniels–Gilbert VDOT with binary-searched equivalent times; Riegel `T2 = T1(D2/D1)^1.06` | Uses best logged run |
| **Coach** | Deterministic rule engine always on; local LLM (`qwen3.5:4b`, JSON mode, no chain-of-thought) writes summary/actions from a numeric digest; content-addressed cache | Falls back to `rules` if Ollama is offline; scale-flat signal checks waist/strength so recomposition isn't misread as a plateau |
| **AI meal parsing** | Local LLM extracts items with per-100 g macros; deterministic fuzzy matcher prefers cooked dishes for cooked-intent words and exact/substring matches; user confirms/edits before logging | Unmatched items marked `AI estimate — not in database` |

**Honest accuracy notes**

- **Adaptive TDEE** takes ~10 paired days to become informative and is labelled calibrated at 21+; expect ±150–300 kcal. Consistent logging bias cancels out because targets are expressed in logged units.
- **Calories**: home-cooked oil, ghee, paneer and soya portions dominate error — weigh them for 2–4 weeks. The app logs every food with per-100 g values and snapshots macros per entry.
- **AI parsing** is a first-pass estimate, never silently logged. Text parsing matches known foods against the database; photo portions are estimated by vision and should be confirmed.
- **Body fat** and **forecast** numbers are statistical estimates, not medical measurements.
- Nothing in OSMIUM is medical advice.

Full equations and limitations: [`docs/MODELS.md`](docs/MODELS.md). Evidence & sources: [`docs/RESEARCH.md`](docs/RESEARCH.md).

---

## Design system — **Graphite + Ice Cyan / Cold-Engineered Instrument** (v5)

**Not a SaaS dashboard with neon badges.** OSMIUM is styled like a cold-engineered sports-science instrument: neutral charcoal/graphite surfaces with hairline seams, bone-white headlines, calm sentence-case Instrument Sans, condensed Archivo display/gauge figures, Geist Mono telemetry labels, and one Ice Cyan signal. Signature moments: the login statement **“Your body is a system. Read it.”** with an octagon/trajectory figure, the **Trajectory** chart (weigh-in dots + Kalman trend + forecast cone), the joined **metric rail**, and the **daily brief** with an explicit empty-state prompt instead of dead space. v5 adds the Graphite + Ice Cyan palette and an Archivo/Instrument Sans/Geist Mono hierarchy, removes the content-covering mobile FAB in favour of a compact top-bar **+ Add** action, adds purposeful motion (chart draw-in, staggered login reveal, nav rail transitions) and replaces the built-in tunnel with a plain LAN port (`8642`) for your own Cloudflare Zero Trust tunnel. Full contract in [`DESIGN.md`](DESIGN.md).

### Color palette

| Role | Token | Hex |
|---|---|---|
| Page ink | `--bg` | `#0A0B0C` |
| Surface | `--surface` | `#111315` |
| Surface raised | `--surface-raised` | `#171A1D` |
| Surface hover | `--surface-hover` | `#1F2327` |
| Field | `--field` | `#0C0E10` |
| Hairline | `--line` | `#262B30` |
| Hairline strong | `--line-strong` | `#3A4149` |
| Text primary (bone) | `--text` | `#F3F5F6` |
| Text secondary (steel) | `--text-2` | `#A9B2BB` |
| Text muted | `--text-3` | `#7E8892` |
| **Ice Cyan (single accent)** | `--ice` | `#6FE3FF` |
| Ice hover | `--ice-hover` | `#96EDFF` |
| Ice ink | `--ice-ink` | `#04161C` |
| Success | `--ok` | `#5BE3A4` |
| Warning / carbs | `--warn` | `#F5C451` |
| Danger / fat | `--bad` | `#FF607A` |
| Info / water | `--info` | `#7C9BFF` |
| Sleep / violet | `--violet` | `#B59EFF` |

### Typography & materials

- **Archivo** (variable 100–900 weight, 62–125% width; display uses 80–86% width) — display statements, page/sheet titles, metric numerals (tabular), wordmark, day tabs and exercise targets. **Instrument Sans** (variable 400–700) — body, sentence-case card titles, forms, buttons. **Geist Mono** (variable 100–900; used 500–600) — overlines, field labels, badges, chart axes, nav indices, status strips, login metadata. All self-hosted via Fontsource variable packages; no external font requests.
- Login: 2-column editorial composition — huge condensed statement, concentric octagon/trajectory SVG, three numbered capability notes, hardware status line; quiet access column with 52 px fields and full-width Ice Cyan submit. Mobile gets a compact hero above the form; staged entrance reveal (headline → lede → capability notes → form) with reduced-motion fallback.
- Shell: fixed **232 px** numbered sidebar (`01–07`), active rail + soft gradient; mobile slim top bar with a compact **+ Add** action (no floating action button covering content), bottom tab bar with Ice Cyan top indicator. Skip-to-content link for keyboard users.
- Metric rail: four top daily metrics share one surface with hairline dividers (2×2 on mobile) instead of four floating cards.
- Radius scale: cards 12 px · controls/inputs/buttons 9 px · chips/rows 6–8 px · pills 999 px.
- Depth: tonal-shift surfaces + 1 px hairline + faint top sheen + inset 1 px highlight; shadows only on overlays. No glassmorphism except sheet backdrop; consistent top light source.
- Motion: 120–150 ms micro, 220 ms standard, 240 ms nav-rail scale-in, 340 ms page enter, 420–900 ms emphasis; the trajectory line draws once, sparkline/area fade in, login blocks stagger, buttons/chips lift/press; GPU-composited `transform`/`opacity`; `prefers-reduced-motion` disables all of it; no decorative loops.
- Accessibility: WCAG 2.2 AA contrast (`--text` ≈ 17.0:1 on surface, `--text-2` ≈ 8.7:1, `--text-3` ≈ 5.2:1, Ice Cyan on ink ≈ 13.2:1, Ice ink on Ice ≈ 12.4:1), 44 px touch targets, keyboard focus ring, dialog semantics + Escape, semantic `<main>`/`nav`/`header`, reduced-motion/reduced-transparency support.
- Layout: document-scroll main, single scroll owner, max ~1440 px; two-column cards stack below 1200 px; single-column reflow at 360 px with zero horizontal overflow; the mobile hero drops its old fixed min-height.
- iPhone/Android: PWA manifest, standalone display, maskable icon, safe-area padding, service worker app shell. Installed PWA and Web Push require HTTPS (serve through your own Zero Trust hostname or localhost).

---

## Architecture

```mermaid
flowchart LR
    Phone["Phone / browser<br/>(HTTPS via your Zero Trust hostname)"] -->|HTTPS| CF["Your Cloudflare Zero Trust tunnel<br/>(managed by you, outside compose)"]
    Desktop["Desktop / LAN browser<br/>http://<host-LAN-IP>:8642"] --> App
    CF -->|HTTP to host port 8642| App["OSMIUM app container<br/>FastAPI + React dist<br/>host network 0.0.0.0:8642"]
    App --> DB[("osmium_data volume<br/>SQLite WAL")]
    App --> OLLAMA["Host Ollama :11434<br/>qwen3.5:4b · qwen3-vl:8b"]
    Timer["host systemd user timer<br/>hourly guard · max 1 archive/day<br/>Persistent=true"] -->|backup-daily.sh| Backup["short-lived backup container<br/>one-shot · online .backup · gzip · verify"]
    Backup -->|reads live DB| DB
    Backup -->|tar.gz · 0600| Backups["./backups<br/>7 daily · 4 weekly · 2 monthly"]
    Watchdog["osmium-watchdog<br/>20s health/state loop"] -.->|restart if stopped/unhealthy| App
```

| Container | Image | Role | Resources (measured idle) |
|---|---|---|---|
| `osmium` | `osmium-fitness:latest` (342 MB multi-stage build) | FastAPI API + static PWA, bound on **`0.0.0.0:8642`** for LAN + your tunnel, host networking for local Ollama | ~54 MiB / 1 GiB limit |
| `osmium-watchdog` | `docker:27-cli` | Restarts `osmium` if exited or unhealthy | <1 MiB / 64 MiB limit |

**Backups are not a running service.** The host `osmium-backup.timer` triggers `scripts/backup-daily.sh` hourly; it does nothing if today's archive already exists or the app is not running, otherwise it starts a short-lived `backup` container (`--profile backup`) that exits in about a second. There is only one always-on OSMIUM app process (`osmium`).

**There is no built-in tunnel container.** The Cloudflare Quick Tunnel sidecar was removed; the web UI simply listens on LAN port `8642` for your own Cloudflare Zero Trust tunnel (point its service at `http://127.0.0.1:8642` or `http://<host-LAN-IP>:8642`).

- **Persistent volume:** Docker named volume `osmium_data` → `/app/data` (SQLite DB + WAL, progress photo uploads, VAPID keys). Survives container recreation and upgrades.
- **Backups directory:** `./backups` on the host (bind-mounted only into the short-lived backup container), owned by uid 1000, archives mode `0600`.
- **Auto-start:** `restart: unless-stopped` on `osmium` and `osmium-watchdog`; Docker is enabled at boot; the watchdog recovers a crashed/stopped app (verified: killed app restored to healthy in ~16 s). The backup timer is `Persistent=true` under the systemd user manager (host has lingering enabled), so missed daily runs catch up after boot/login. Run `./scripts/start.sh` after a fresh clone or to rebuild.
- **Port:** host port **`8642`** (`OSMIUM_PORT` in `.env` if you change it) — app binds `0.0.0.0` so it is reachable at `http://localhost:8642` and `http://<LAN-IP>:8642`. Chosen away from common dev defaults (3000, 5173, 8000, 8080, 8787 Wrangler) and from occupied local ports (`8788` etc.); this host's firewalld already allows `8097–65535/tcp`.
- **Health:** HTTP healthcheck on `/api/health` every 30 s (15 s start period, 3 retries).
- **Logging:** json-file driver capped at 10 MB × 3 files per container.

### Backend

- **FastAPI** app in `backend/app` — routers for auth, profile, nutrition, workouts, body, cardio, daily, dashboard, insights, AI and push.
- **SQLite** (WAL) with schema in `backend/app/schema.sql`: 19 tables covering users/sessions, profile, foods/food_logs/recipes, body_logs/daily_logs/cardio_logs/photos, exercises/plan/sessions/sets/baselines, reminders/push subscriptions, AI cache.
- **ML modules** (`backend/app/ml`): `tdee.py` (Kalman, forecast, recommendation), `strength.py` (e1RM, progression, plateau), `readiness.py`, `bodycomp.py`, `running.py`, `coach.py`.
- **Services:** `analytics.py` (daily series, TDEE orchestrator, readiness, momentum), `llm.py` (Ollama client, model resolver, prompts), `push.py` (VAPID, Web Push, scheduler loop), seed catalogs (`foods_seed.py` 123 foods, `plan_seed.py` 57 exercises + 5-day plan).
- **Auth:** single-user first registration (blocked afterwards), bcrypt (cost 12), opaque 256-bit session tokens stored hashed, httpOnly SameSite=Lax cookie, 180-day expiry, login rate limit, security headers, CORS restricted to localhost dev/prod origins.
- **Performance pragmas:** WAL, `synchronous=NORMAL`, 20 MB page cache, `temp_store=MEMORY`, `busy_timeout=5000`, 128 MB mmap; gzip middleware for responses ≥800 B; immutable cache headers on hashed assets, no-cache on `index.html` and `sw.js`.
- **Frontend:** React 19 + Vite 8 + TypeScript + Tailwind v4, Phosphor icons, `@zxing/browser` (lazy-loaded only when barcode tab opens), Fontsource fonts, hand-built SVG charts (no chart library). **Route-level code splitting** — main bundle 408 KB (123 KB gzip) + per-page chunks 6–24 KB; barcode chunk lazy.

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
git clone https://github.com/BlackPool25/osmium-fitness.git
cd osmium-fitness
cp .env.example .env   # optional: change OSMIUM_PORT, timezone, backup retention
./scripts/start.sh
```

`start.sh` builds the image, starts app + watchdog, installs/refreshes the host backup timer, waits for health, and prints the local + LAN URLs.

- **Local/LAN:** `http://localhost:8642` or `http://<host-LAN-IP>:8642` (the UI binds `0.0.0.0:8642`; no built-in tunnel container)
- **Your Cloudflare Zero Trust tunnel:** create the public hostname in Cloudflare and point the service at `http://127.0.0.1:8642` (cloudflared on this host) or `http://<host-LAN-IP>:8642` (connector elsewhere on the LAN). Port `8642` is left open for it.
- **Firewall:** on this Fedora host firewalld already allows `8097–65535/tcp`, so `8642` is reachable on the LAN. On another host: `sudo firewall-cmd --add-port=8642/tcp --permanent && sudo firewall-cmd --reload`.
- **Phone / PWA / Notifications:** service workers, install and Web Push need HTTPS (or localhost) — open your Zero Trust HTTPS hostname in Android Chrome → **Install app / Add to Home screen**, then Settings → **Enable notifications on this device** → **Send test**.
- **First visit:** **Claim your instance** (email + password) → complete the 5-step baseline wizard → log a weigh-in + check-in
- **Cookies:** keep `OSMIUM_COOKIE_SECURE=0` while you use both LAN HTTP and HTTPS; set it to `1` only if every browser reaches OSMIUM through HTTPS.

### 3. First-week checklist

1. Weigh in each morning after the toilet, before food (the trend model loves data).
2. Use **AI text** or **search** for meals; confirm/adjust grams before logging.
3. Start the day's session from **Training**; log RIR on every set.
4. Do the **check-in** (sleep, soreness, energy, mood) so Readiness and next-session targets adapt.
5. Check **Momentum** and daily missions — the goal is 80+ by hitting behaviours, not starving.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `OSMIUM_PORT` | `8642` | LAN port for the app (`0.0.0.0`, host networking) |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Host Ollama endpoint |
| `OLLAMA_TEXT_MODEL` | `qwen3.5:4b` | Text model for meal parsing + coach |
| `OLLAMA_VISION_MODEL` | `qwen3-vl:8b-instruct` | Vision model for photo meals |
| `OSMIUM_TZ` | `Asia/Kolkata` | Reminder + backup timezone |
| `OSMIUM_COOKIE_SECURE` | `0` | Set `1` only when every browser uses HTTPS (breaks direct LAN HTTP login) |
| `OSMIUM_VAPID_SUB` | `mailto:osmium@localhost` | Web Push VAPID subject |
| `BACKUP_KEEP_DAILY/WEEKLY/MONTHLY` | `7` / `4` / `2` | Retention buckets |

Backup timing is managed by the host systemd user timer installed by `scripts/install-backup-timer.sh`: it checks hourly (`Persistent=true`) and creates at most one archive per day while the app is running.

Runtime DB/secrets (`osmium_data`), backups (`backups/`), `.env` and generated keys are excluded from git.

---

## Operations

All commands run from the repo root. Docker Compose is required.

```bash
# Start/rebuild everything, wait for health, print local + LAN URLs
./scripts/start.sh

# Status / logs / health
docker compose ps
docker compose logs -f app
journalctl --user -u osmium-backup.service -n 30 --no-pager
curl -s http://localhost:8642/api/health

# Backup timer + manual backup now
systemctl --user list-timers osmium-backup.timer
./scripts/backup-now.sh manual

# Verify + restore latest (or a named archive)
./scripts/restore.sh latest
./scripts/restore.sh osmium-backup-2026-12-20_183746.tar.gz
```

| Topic | Detail |
|---|---|
| **Auto-start** | `restart: unless-stopped` on `osmium` and `osmium-watchdog`; `docker` service enabled at boot; watchdog loop restarts an exited/unhealthy app every 20 s; `osmium-backup.timer` is `Persistent=true` (hourly catch-up guard, max one archive/day) |
| **Port** | Host **`8642`** on `0.0.0.0`, host networking; change with `OSMIUM_PORT` in `.env` then `docker compose up -d`. Tunnel/HTTPS handled by your own Cloudflare Zero Trust setup |
| **Volumes** | `osmium_data` (DB, uploads, VAPID keys); `./backups` host directory mounted only into the short-lived backup container |
| **Upgrades** | `git pull && docker compose up -d --build --remove-orphans` — the named volume and backups persist |
| **Health** | App `/api/health` every 30 s; compose waits for healthy before starting watchdog |
| **Resources** | idle ≈ 55 MB RAM across the two running containers, <0.1% CPU (idle), 342 MB image; limits 1 GiB / 64 MiB (short-lived backup job 256 MiB) |
| **Logs** | json-file capped 10 MB × 3 files per container |
| **Dev mode** | `cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --port 8642` + `cd frontend && pnpm install && pnpm dev` (Vite on 5173 proxies `/api` & `/uploads` to 8642) |
| **Tests** | `cd backend && pytest tests -q` · `cd frontend && pnpm typecheck && pnpm build` |

---

## Backups & restore

**Design:** small, regular, compressed, verified, boring to operate.

- **What:** consistent SQLite snapshot via SQLite's online backup API (safe while the app is running / WAL mode), all of `uploads/`, VAPID keys, and a `manifest.json` (schema counts, DB SHA-256, integrity result, app version, label, created_at).
- **Format:** `backups/osmium-backup-YYYY-MM-DD_HHMMSS.tar.gz` — gzip level 6, mode `0600`. Empty install compresses to ~17 KB; a year of logs is still a few MB.
- **When:** host systemd user timer `osmium-backup.timer` checks hourly (`OnCalendar=hourly`, `Persistent=true`); `scripts/backup-daily.sh` runs at most **one backup per calendar day** (`OSMIUM_TZ`) and only while `osmium` is running. If the PC was off/sleeping, the missed run catches up on next boot/login. No always-on backup container.
- **Retention:** newest always kept + up to **7 daily** + **4 weekly** + **2 monthly** buckets (deduplicated, max ~13 archives, usually 7–11). Old archives are rotated out automatically.
- **Verification:** `--verify` checks the manifest, DB SHA-256 and `PRAGMA integrity_check` without touching the live data.
- **Restore:** `./scripts/restore.sh latest` verifies the archive first, stops app + watchdog to freeze writes, restores DB + uploads + VAPID keys atomically into `osmium_data`, then restarts the stack and waits for `/api/health`.
- **Offsite copy (optional):** `./backups` is a normal host directory — sync it to encrypted cloud storage or a second disk for 3-2-1 safety.
- **Privacy:** backups contain your personal health data and API-generated VAPID private key. Never commit `backups/`, `data/` or `.env` (already gitignored).

```bash
./scripts/backup-now.sh pre-upgrade                            # one compressed backup + prune
./scripts/install-backup-timer.sh                              # install/refresh hourly catch-up timer
systemctl --user list-timers osmium-backup.timer               # inspect schedule
docker compose --profile backup run --rm --no-deps backup --list
docker compose --profile backup run --rm --no-deps backup --verify latest
docker compose --profile backup run --rm --no-deps backup --prune
./scripts/restore.sh latest                                    # verify -> stop -> restore -> start -> health check
```

---

## Security & privacy

- **Local by default:** DB, uploads, VAPID keys, logs and backups stay on your machine; no analytics, telemetry or third-party calls except an optional Open Food Facts lookup when you scan a barcode and local Ollama requests to `127.0.0.1`.
- **Account:** single user; registration closes after the first account; bcrypt hashes (cost 12); hashed opaque session tokens; httpOnly SameSite=Lax cookie; login rate-limiting (8 failures / 5 min per IP); change-password endpoint verified against the current password; security headers (`nosniff`, `DENY` frame, referrer policy, camera constrained to self). **Progress photos are private:** `/uploads/{filename}` checks the session and photo ownership before serving.
- **Network:** the app binds `0.0.0.0:8642` for LAN access and your own Cloudflare Zero Trust tunnel; use a strong password before exposing it beyond the LAN. Set `OSMIUM_COOKIE_SECURE=1` only when every browser reaches OSMIUM over HTTPS (otherwise direct LAN HTTP login fails). TLS terminates at your Zero Trust tunnel. Everything is single-user — never leave registration open on an untrusted network.
- **Repo hygiene:** `.gitignore` and `.dockerignore` exclude `data/`, `backups/`, `.env`, keys, logs; demo screenshots/tests use fictional data.
- **Model safety:** LLM prompts constrain output to JSON schemas; parsed meals always require confirmation; no patient/medical advice claims.

---

## Project layout

```
osmium-fitness/
├── DESIGN.md                     # Graphite + Ice Cyan design system (tokens, type, motion, a11y)
├── Dockerfile                    # multi-stage Node 24 build → Python 3.12 slim, non-root uid 1000
├── docker-compose.yml            # app (0.0.0.0:8642) · watchdog · one-shot backup profile · osmium_data volume
├── docs/
│   ├── MODELS.md                 # equations, calibration, limitations
│   ├── RESEARCH.md               # evidence + sources behind programming, nutrition & ML choices
│   └── screenshots/              # sanitised demo screenshots (webp) + icon
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, gzip, cache headers, SPA serving, lifespan
│   │   ├── schema.sql            # SQLite schema (WAL)
│   │   ├── db.py / security.py / config.py
│   │   ├── ml/                   # tdee · strength · readiness · bodycomp · running · coach
│   │   ├── services/             # analytics · program · llm · push · seed catalogs (123 foods, 57 exercises, plan template)
│   │   └── routers/              # auth · profile · nutrition · workouts · body · cardio · daily · dashboard · insights · program · ai · push
│   ├── tests/                    # 9 ML unit tests + full API integration test
│   ├── requirements.txt          # runtime (lean: no scipy/sklearn)
│   └── requirements-dev.txt      # + pytest
├── frontend/
│   ├── public/                   # manifest.webmanifest, sw.js, icons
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
- **Ops verified:** LAN port `8642` bound on `0.0.0.0` and reachable on the host LAN IP (HTTP 200), built-in cloudflared container removed, one-shot backup create/list/verify + retention prune, host timer install and skip-if-done guard, restore into volume, app crash recovery via watchdog (~16 s), gzip + immutable asset caching, two-container idle footprint (~55 MiB RAM).
- `/dev/primitives` showcases every UI primitive and state.

---

## Docs

- [`DESIGN.md`](DESIGN.md) — full Graphite + Ice Cyan design system, research log, tokens, type hierarchy, component states, motion, accessibility.
- [`docs/MODELS.md`](docs/MODELS.md) — equations, calibration states, confidence rules and limits for every model.
- [`docs/RESEARCH.md`](docs/RESEARCH.md) — exercise science, nutrition, sleep, habit and local-AI research with sources.

## Tags

`fitness` · `strength-training` · `nutrition-tracker` · `body-recomposition` · `machine-learning` · `local-first` · `pwa` · `fastapi` · `react` · `vite` · `tailwindcss` · `sqlite` · `docker` · `self-hosted` · `ollama` · `qwen` · `health-tech` · `open-source`

## License

[MIT](LICENSE) © OSMIUM contributors. Use at your own risk; not medical advice. Consult a qualified professional for injuries or health conditions.
