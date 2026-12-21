# Changelog

## v1.2.14 — 2026-12-21

### Added

- Catalog expanded from 132 to ~1,730 seed foods:
  - CC0 Indian nutrition dataset (IFCT 2017-derived, 620 foods; deduped against the curated seed, conflicts >25% reviewed — curated values kept).
  - 987 cooked Indian recipes computed per-100g from ICMR-NIN IFCT + UK CoFID + USDA FDC tables following the INDB recipe structure (≥70% ingredient coverage required). Recipe values use a raw-ingredient-weight basis without retention adjustment, so rice-heavy dishes can read high.
- Embedding matcher prefers your own/seed entries over near-duplicate OFF-cached variants within a tie cluster (highest cosine within the preferred tier).

## v1.2.13 — 2026-12-21

### Fixed

- OFF search fallback now relevance-guards its result (embedding cosine ≥0.55, or a shared token when embeddings are unavailable) so an unrelated first hit (e.g. chutney → white cheese) is rejected in favor of the AI estimate instead of silently logging the wrong food.

## v1.2.12 — 2026-12-21

### Added

- AI resolution falls back to a live Open Food Facts name search for foods missing from the catalog: real per-100g data is fetched, cached into `foods` (source `off`), and used instead of an LLM guess. LLM estimates remain only when OFF has no usable product either.

## v1.2.11 — 2026-12-21

### Changed

- AI parsing: mixed bowls/cups split into component foods (named dishes/drinks stay single items). Embedding matcher prefers your own/seed catalog entries over near-duplicate OFF-cached variants.

## v1.2.10 — 2026-12-21

### Changed

- Food matching is now semantic: catalog resolution uses local embeddings (bge-m3 via Ollama, cached per process) with a clear-winner margin rule, falling back to the token matcher when embeddings are unavailable. The regex token-canonicalization dict is removed — plurals, synonyms, and spelling variants are handled by meaning, not rules. `OLLAMA_EMBED_MODEL` env overrides the embedding model.

## v1.2.9 — 2026-12-21

### Changed

- AI meal parsing robustness for arbitrary foods: expanded portion dictionary (idli/vada/dosa/paratha/puri/egg/bread-slice/samosa/momos/handful), brand names preserved, repeated portions aggregated, vague portions get lower confidence instead of being dropped.
- Matcher now handles plurals, concatenated spellings (bisibelebath), and scores parenthetical catalog qualifiers (sugar-free cracker); duplicate resolved items merge. Catalog gains idli, plain/masala dosa, poha, upma, boiled egg, white bread, oats.
- AI review card shows per-item confidence.

## v1.2.8 — 2026-12-21

### Fixed

- AI meal parsing accuracy: prompt now defines 1 full plate = 250 g (bisibele bath/pulao/biryani), 1 cup milk coffee/tea = 150 g, 1 biscuit/cracker = 12 g, and cooked bisibele bath ≈130 kcal/100g.
- Catalog gains verified entries for bisibele bath, Hide & Seek creme biscuit, sugar-free cracker, and sugarless milk coffee (upserted into existing installs on boot).
- Food matcher no longer hijacks half-overlap matches (e.g. "milk coffee" → soya milk): containment bonus for subset token sets, strict >0.5 threshold. AI quantities capped at 2,000 g and per-100g nutrients sanity-capped.

## v1.2.7 — 2026-12-21

### Fixed

- CI date-bomb in the API integration test: food/body/cardio logs defaulted to the real today while assertions queried hard-coded 2026-12-20, so the suite only passed on that exact day. Test now anchors all dates explicitly.

## v1.2.6 — 2026-12-21

### Fixed

- Cardio page crash on load: the stats `suggestion` field is an object (`{text, target_min_week, …}`) but the frontend rendered it as a string, throwing React's "Objects are not valid as a child" and blanking the page. Frontend now reads `suggestion.text` (and accepts the legacy string shape).

## v1.2.5 — 2026-12-20

### Changed

- Simpler home screen: removed the Momentum/XP/missions gamification card and streak badge from Today. Today now shows only training, fuel, weight, readiness/steps/water/sleep tiles, one coach signal, week numbers, and quick log.
- Insights simplified to coach summary, weekly brief, and signal feed. Removed the weekly scorecard card, TDEE model lab (Kalman/forecast/readiness breakdown now live on Body/Today), model registry, and trajectory panels — along with two full-model recompute fetches per visit.
- Duplicate Forecast button removed from the Today weight card (forecast remains on Body).

## v1.2.4 — 2026-12-20

### Changed

- Daily check-in is now honest and sectioned by time: **Last night** (sleep hours/quality), **Right now** (soreness/energy/mood), **Today so far** (steps, creatine). No fabricated defaults — blanks stay blank and only entered values are saved; tap a scale again to clear it. The sheet shows which date it saves to.
- Today tiles clarify state: readiness shows “partial check-in” / “log last night’s sleep + how you feel now”; steps read “% of target · so far today”.
- Workout finish sheet gains an editable duration (blank = auto from start time), and the rest timer now vibrates/beeps when rest ends.

## v1.2.3 — 2026-12-20

### Fixed

- Plateau detection no longer crashes (IndexError) for exercises with >10 sessions; assisted/bodyweight lifts no longer report spurious plateaus.
- Station-card pain flag now actually holds load and forces RIR ≥3 (no increases) in next-session prescriptions, matching the UI promise.
- Recipe-entry editing no longer corrupts quantities (servings vs grams); food-log updates re-derive macros from the catalog when supplied and are quantity-capped.
- Finished workout sessions' sets can no longer be edited/deleted via API; empty sessions cannot be finished; forgotten sessions' duration is capped at 600 min; warmup set numbering fixed.
- Rule coach: weight-gain branch is no longer unreachable, slow-loss zone handled, and rules are goal-aware (gain vs cut). Life-mode "Normal" no longer triggers grace. 7-day nutrition averages divide by logged days.
- Exercise detail now uses the plan prescription, the exercise's real load type, and station cards.

### Changed

- Stored calorie/macro targets now auto-apply the adaptive-TDEE recommendation once the Kalman model reaches *calibrated* confidence.
- Diet-break and grow-phase calories now adjust the displayed recommendation (maintenance / +150–250 kcal); grow-decide week is a deload.
- In-session exercise swaps/adds are session-only (plan unchanged; a confirm-guarded "swap in plan" action remains). Plan add/swap rejects duplicates; custom exercises can be created in-app.
- Offline outbox queues DELETEs and session finish, adds set-creation idempotency (`client_id`), stops (not drops) flush on 401, and queued sets render optimistically. Set editing is available in the session logger.
- Cardio stats now include a data-driven suggestion and VDOT trend; baselines can be added/deleted in Settings; onboarding preview matches backend deficit/surplus clipping and offers athlete/maintain/gain paces.
- Batch food logging (`POST /nutrition/log-batch`) makes multi-item AI/usuals logging atomic. Frontend unit tests added (vitest) and wired into CI.

## v1.2.2 — 2026-12-20

### Changed

- Split account setup from baseline/profile setup. `./scripts/soma-setup.sh` (and `python -m app.manage account`) prompts only for login email and password; it never reads existing profile values as defaults or changes profile/body-log rows. Fresh accounts are created with baseline unset so the in-app onboarding wizard runs after sign-in.
- `show` prints only login email and baseline status.
- Added separate optional `./scripts/soma-baseline.sh` (`python -m app.manage baseline`) for explicit CLI profile/targets setup; only this command uses current DB values as defaults.
- Login help/docs updated; version bumped to 1.2.2.

## v1.2.1 — 2026-12-20

### Added

- Guided `./scripts/soma-setup.sh` (backed by `python -m app.manage setup|show`) to create the account or update login email, password, profile and calculated targets without signing in. Passwords are prompted hidden; changing the password revokes existing sessions.
- In-app **Change sign-in email** in Settings → Account & data (current password required), plus a login-screen hint pointing to the setup command.
- `POST /api/auth/change-email`.

### Fixed

- Progress photos are resized/re-encoded to JPEG client-side before upload (large Android camera files stay under 8 MB; EXIF stripped; HEIC/invalid types fail clearly). Backend accepts only JPEG/PNG/WebP.
- Manifest/theme colors updated to the v7 warm graphite background.
- Removed the stale OSMIUM wordmark from onboarding.
- Added API tests for photo validation and email change.

## v1.2.0 — 2026-12-20

### Added

- **Offline outbox + read cache**
  - Service worker network-first API read cache and app-shell fallback.
  - LocalStorage read cache with cached session/profile so offline launches open the app.
  - Queued mutation outbox replayed in order on reconnect, with visible offline/sync status bar.
- **Weekly Body Lab Brief**
  - Seven-day letter with wins, watch items, weight/waist trend, protein, sessions, adaptive TDEE confidence and one priority change.
  - Guided review sheet, saved weekly review (`weekly_reviews`) and copyable recap.
- **Station Cards, pain flags & upgrades**
  - Per-machine gym, series, base load, increment, seat/pad settings, notes, pain flag, pain note and optional swap.
  - Station Card sheet from Training and Session; recommendations include swap target name and pain flag.
- **Life modes**
  - Exam, fest, travel, sick and normal modes with date ranges and notes.
  - Momentum labels and weekly scorecard advice switch to grace guidance during active modes; Today shows a banner.
- **Plan control UI**
  - Edit sets, reps, RIR, rest, notes, swap or remove plan exercises, add from library.
  - Programme block settings (start date, block length); deload weeks automatically apply to session prescriptions.
- **Nutrition shortcuts**
  - Quick macros tab (direct day log without saving a food).
  - Recent foods, usual meal combinations and copy-yesterday (`GET /api/nutrition/recents`, `POST /api/nutrition/copy`).
- **Full export/import + backup health**
  - ZIP export with all user tables + progress photos, JSON export, transactional ZIP/JSON import with foreign-key remapping.
  - Read-only `./backups` mount and in-app backup status card with age/staleness.
- **ML calibration harness**
  - Rolling-origin synthetic backtests for TDEE accuracy and CI coverage, sparse-logging bias documentation, forecast cone coverage and no-weight handling.
- **New tests** for fixes and feature flows.

### Fixed — engine & safety

- "Today" and report windows now use configured timezone (was container UTC date).
- Removed fabricated 80 kg default weight; missing weight yields null trend/TDEE/forecast/recommendation.
- Recommended calories use positive loss pace correctly (deficit) with negative pace for gain, a 150–700 kcal clip, 1400 kcal floor and explicit floor warning.
- Under-eating no longer counts as a successful calorie mission (80–105% of target required).
- Protein-hit threshold aligned to ~100% across missions, scorecard, summary and coach.
- Nutrition averages divide by the full window, not only logged days.
- Readiness omits the load component when there is no training history; partial check-ins are marked estimated.
- Plateau detection now requires 21 days, a noise deadband (`max(0.25 kg, 1%)`) and full RIR handling; missing RIR defaults to 2, never 0.
- Strength model handles loaded, assisted (lower assistance = harder) and bodyweight (0 kg) work separately.
- Increases require all planned sets at top reps/RIR; decreases require a majority below range; half-up station rounding from base load; DB volume doubles; assisted/bodyweight excluded from tonnage and e1RM PRs.
- Readiness autoregulation applies only on the session weekday; low readiness holds load, sets RIR 3, reduces one set; <50 readiness reduces volume ~30% and never decreases load.
- Deload weeks automatically prescribe 2 sets, RIR 3, ~20% lighter.
- Plan template volume rebalanced to direct-set targets; Life Fitness machine names/cues corrected (leg press knee angle, hip thrust machine, rear-delt reverse pec deck, back extension bodyweight, assisted dip/pull-up, cable increments); added Hip Abduction Machine; exercise seed metadata updates existing databases.
- Riegel projections limited to 0.5×–2× distance; runs under 1 km rejected for VDOT.
- Body-fat estimates include uncertainty ranges and explicit method label; measurement sheet no longer pre-fills weight (no phantom weigh-in).
- Corrected weekly body-analysis waist series mapping.

### Fixed — backend robustness

- Registration race closed with a process lock; malformed session expiry no longer creates eternal sessions; password change revokes other sessions.
- Login rate limit ignores spoofable forwarding headers unless `SOMA_TRUST_PROXY=1`; failure map bounded/pruned.
- Reminder scheduler uses a 120-minute catch-up window and per-day dedupe key; reminder update endpoint supports all fields.
- Food favourites stored per user (`food_favorites`) instead of mutating global seed rows; recipe ingredient ownership checked; stale serving label fixed on log update; custom food/barcode/food matching validation tightened.
- Numeric payloads reject non-finite values; photo upload reads capped at 8 MB + 1; AI photo base64 capped; water deltas bounded.
- Food matcher preloads foods once per parse; deleted dead `hasattr` hack.
- Programs update validates start date and block length.

### Fixed — design, accessibility & UX

- **Palette v7 (Direction A):** warm graphite ramp, bone text, apricot primary actions, ice reserved for data/selection/focus, retired violet/info aliases.
- **Typography:** restored three-voice hierarchy; `.font-cond` resolves to Instrument Serif 400 sentence case; removed synthetic bold on serif selectors; mono labels floored at ~11 px; chart text 18 px in mobile viewBox; form labels return to sans; inputs 16 px on mobile; tabular lining numerals.
- **Layout:** focal data plates + borderless ruled ledgers + warm letter blocks; compressed mobile headers; mobile session target/e-card layout fixed; Settings reminder time fields no longer clip; day tabs snap; mobile metrics trimmed.
- **Today:** removed duplicate scorecard/momentum badge pile-up; meal defaults adapt to time of day; life mode banner.
- **Accessibility:** Sheet is a labelled dialog with focus trap, inert background, Escape/backdrop close, scroll containment and focus restore; nested link/button controls removed; route titles + focus management; hover transforms pointer-gated.
- **Session:** warm-up sets, rest timer persists across refresh, two-step discard, add exercise sheet, Station Card and swap/pain controls.
- **Copy truthfulness:** push test reports acceptance not guaranteed delivery; steps/TDEE/readiness copy corrected; README rewritten to match actual capabilities.

### Infrastructure

- Version bumped to `1.2.0` across backend health/docs, frontend package, login footer, backup tool and Docker labels.
- Split published-image Compose (`docker-compose.yml`) from source-build overlay (`docker-compose.build.yml`).
- Compose defaults to `blackpool25/soma:latest` (configurable via `SOMA_IMAGE`) with pull policy `missing`; `./backups` mounted read-only in app.
- Added multi-architecture release workflow for Docker Hub + GHCR and GitHub Releases on `v*` tags.
- README restructured into a consumer landing page; deep docs moved to `docs/ARCHITECTURE.md`, `docs/OPERATIONS.md`, `docs/MODELS.md`, `docs/EVIDENCE.md`; DESIGN.md rewritten.

## v1.1.0

- Soma rename and migration from older data volume; new sculpted mark and PWA icons.
- Palette v6 warm graphite + ice + sun; Instrument Serif / Instrument Sans / Geist Mono typography.
- LAN binding on port 8642; daily compressed backup timer and verified restore flow.
- Six-model Insights lab, Life Fitness-centric plan and coach.

## v1.0.0

- Initial local-first nutrition, training, body, cardio, insights and settings PWA.
- Docker packaging, wildcard TLS-free LAN access, optional Ollama food parsing and coach.
