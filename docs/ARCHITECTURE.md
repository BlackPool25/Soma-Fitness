# Architecture

## Stack

- **Backend:** Python 3.12, FastAPI, SQLite (WAL), Pydantic v2, NumPy, PyWebPush, httpx.
- **Frontend:** React 19, Vite, TypeScript, React Router, Tailwind utility classes plus hand-written CSS design tokens, Phosphor icons, `@zxing/browser` for barcode scanning, custom service worker PWA.
- **AI (optional):** Ollama on the host with `qwen3.5:4b` (structured text/coach) and `qwen3-vl:8b-instruct` (meal photos).
- **Packaging:** multi-stage Dockerfile (Node build → slim Python runtime, non-root uid 1000), Compose with app, watchdog and a one-shot backup profile. Host networking exposes the app on `0.0.0.0:8642`.

## Repository layout

```text
backend/
  app/
    main.py            FastAPI app, SPA serving, security headers, lifespan
    config.py          env-driven paths/models/timezone
    db.py              SQLite connections + forward migrations
    schema.sql         all tables and indexes
    security.py        password hashing, sessions, cookie auth
    routers/           auth, profile, nutrition, workouts, body, cardio, daily,
                       dashboard, insights, program, labs, ai, push
    services/          analytics, seed, plan_seed, foods_seed, program,
                       push, life_mode, transfer
    ml/                tdee, bodycomp, strength, readiness, running, coach, llm
  tests/               API integration, ML units, fixes, calibration harness
frontend/
  src/
    pages/             Today, Nutrition, Training, Session, Body, Cardio,
                       Insights, Settings, Onboarding, Login, NotFound
    components/        ui, Shell, charts, AddFoodSheet, QuickAdd, DailyCheckin,
                       ExerciseDetail, StationCardSheet, PlanEditorSheet
    lib/               api (cache + outbox), types, format, useFetch
    state/             AppContext (auth cache, toasts, offline replay)
    styles.css         design tokens and all component/page styles
  public/              sw.js, manifest, PWA icons
docs/                  brand assets, screenshots and deep docs
scripts/               start, backup, restore, backup timer
```

## Request lifecycle

1. A request reaches FastAPI over `0.0.0.0:8642`.
2. `/api/*` routes run against a per-request SQLite connection.
3. Auth uses an HTTP-only `soma_session` cookie containing a random token; only its SHA-256 hash is stored in `sessions`.
4. Static assets are served from the built frontend; unknown non-API paths return `index.html` for client routing.
5. Security headers (`nosniff`, `DENY` framing, referrer policy, permissions policy) are applied; API responses are `no-store`.

## Data model

- **Account:** `users`, `sessions`, `profiles`, `programs`, `reminders`, `push_subscriptions`.
- **Nutrition:** `foods` (seed + custom + Open Food Facts cache), `food_favorites` (per user), `food_logs`, `recipes`.
- **Body/activity:** `body_logs` (one per date), `daily_logs`, `cardio_logs`, `photos`.
- **Training:** `exercises` (seed + custom), `plan_days`, `plan_exercises`, `lift_baselines`, `workout_sessions`, `workout_sets`, `station_cards`.
- **Reviews/life:** `weekly_reviews`, `life_modes`.
- **Infrastructure:** `ai_cache` (coach cache + reminder sent keys), `meta` (one-time migration markers).

Migrations are forward-only and idempotent in `db.py::_migrate`; new tables are created by `schema.sql` (`CREATE TABLE IF NOT EXISTS`). Seed exercises are upserted so corrected machine names/cues reach existing installs, and a one-time plan template refresh runs for older databases.

## Analytics and ML orchestration

`services/analytics.py` builds the daily series and calls pure functions in `app/ml/`:

- **TDEE/forecast:** `tdee.py` (Kalman filter, energy-balance forecast, signed-pace recommendation).
- **Strength:** `strength.py` (RIR-adjusted e1RM, per-session summaries, recency-weighted trend, plateau, next-session prescription).
- **Readiness:** `readiness.py` (composite score + ACWR).
- **Body composition:** `bodycomp.py` (US Navy tape, Deurenberg fallback, uncertainty range).
- **Running:** `running.py` (Daniels VDOT + bounded Riegel).
- **Coach/rules:** `coach.py` deterministic insights; `llm.py` Ollama client with JSON-schema prompts and rules fallback.

`services/plan_seed.py` holds the exercise library and the five-day training template. `services/program.py` derives phases, deload weeks and the week-7 diet break from the programme start date; the training engine consumes `is_deload` when prescribing sets.

## Offline architecture

Two layers work together:

1. **Service worker (`public/sw.js`)**
   - Caches the app shell and hashed assets.
   - Network-first caches GET `/api/*` responses in a runtime cache for offline fallback (auth endpoints excluded).
   - Serves the cached shell for navigation requests when offline.
2. **Client (`lib/api.ts` + AppContext)**
   - Mirrors GET `/api/*` JSON responses in `localStorage` (`soma-cache-v1:*`).
   - Falls back to the cache on network failure and signals the Shell to show the offline bar.
   - Caches the last authenticated status/profile (`soma-auth-v1`) so offline launch opens the cached session instead of bouncing to login.
   - Queues safe JSON mutations (`POST`/`PUT`/`DELETE`) in `soma-outbox-v1` and replays them in order on `online`/startup. Login/auth, AI generation, import/export and finishing a session are never queued.
   - Visible status bar reflects offline state, queued count and sync result.

## Transfer and backups

- `services/transfer.py` exports every user-owned table to JSON (plus `uploads/` photo files inside the ZIP) and imports with foreign-key remapping (seed foods/exercises by name, custom foods inserted, plan days/sessions/sets remapped). Import runs in one transaction and does not change the account email/password.
- `scripts/backup.py` snapshots SQLite with the online backup API, verifies `PRAGMA integrity_check`, bundles uploads + VAPID keys + manifest, rotates archives (7 daily / 4 weekly / 2 monthly), and supports `--verify` / `--restore`.
- The app mounts `./backups:/backups:ro` to expose backup health (`GET /api/backups/status`) without write access.

## Security model

- First-run registration creates the single account; later registration returns 403 (guarded by a process lock to close the race).
- Session expiry is parsed strictly; malformed or expired sessions are deleted and return 401. Changing the password revokes all other sessions.
- Login rate limiting keys on the actual client address; forwarding headers are ignored unless `SOMA_TRUST_PROXY=1` is set behind a trusted proxy.
- Input validation bounds numeric fields, rejects non-finite floats, caps photo upload size (read limit 8 MB + 1), caps AI photo payloads, validates recipe ingredient ownership and food ownership, and keeps favourite state per user.
- Progress photos are served only when a `photos` row owned by the signed-in user matches the filename; paths are resolved under the uploads directory.
- Public API docs are available at `/api/docs`; the app makes no outbound calls except Ollama (if enabled) and Open Food Facts on explicit barcode lookup.

## API groups

| Prefix | Purpose |
|---|---|
| `/api/auth` | status, register, login, logout, change password, me |
| `/api/profile` | profile, onboarding, export (JSON/ZIP), import |
| `/api/foods`, `/api/nutrition` | search, favourites, barcode, custom foods, recipes, logging, day/summary, recents, copy |
| `/api/workouts` | plan, exercises, plan editing, sessions, sets, finish, history, stats, baselines, stations |
| `/api/body` | logs, analysis, forecast, photos |
| `/api/cardio` | logs, stats, running predictions |
| `/api/daily`, `/api/readiness` | check-ins, water, readiness |
| `/api/dashboard`, `/api/insights`, `/api/program`, `/api/weekly-brief` | derived views, model lab, programme, weekly brief/review |
| `/api/life-modes`, `/api/backups/status` | grace modes, backup health |
| `/api/ai`, `/api/push`, `/api/reminders` | local model status/parse/coach, push subscriptions, reminders |
| `/api/health` | service health + version |
