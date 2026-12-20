# OSMIUM — Model Documentation

This file explains every model in `backend/app/ml/` and `backend/app/services/analytics.py`: inputs, equations, calibration state and known limits.

## 1. Adaptive TDEE & trend weight (`ml/tdee.py::kalman_energy_balance`)

**Problem:** Daily scale weight is dominated by water, glycogen, salt and gut contents. True maintenance calories are hidden.

**Model:** Two-state linear Kalman filter on a daily grid:

- State `x = [w, E]` where `w` = true body weight (kg), `E` = daily energy expenditure (kcal/day).
- Transition:
  - `w_t = w_{t-1} + (I_t − E_{t-1}) / 7700`
  - `E_t = E_{t-1} + η_E`
- `I_t` = logged intake for that day. If no food log (or <500 kcal) the day is imputed with the trailing 7-day known-intake mean and the expenditure process noise is inflated (45² vs 10²) so TDEE is not falsely updated from partial days.
- Observation: `y_t = w_t + ν` on days with a weigh-in; robust inflation of observation variance `R` from 0.30² kg to 1.25² kg when `|residual| > 0.85 kg` so a creatine/salt jump does not drag the trend or TDEE.
- Prior: `E_0` = Mifflin–St Jeor BMR × activity multiplier; prior SD 280 kcal; initial weight SD 1.2 kg.
- Trend weight = mean of the last 3 filtered states; rate = slope of the last up-to-14 filtered trend points (kg/week).
- 90% TDEE interval = `E ± 1.645·√P_EE`.
- **Confidence:** `calibrating` until 10 paired days; `building` from 10; `calibrated` at ≥21 paired days (weight reading + ≥3 of last 4 days with complete intake) and posterior SD ≤180 kcal.
- **Calorie recommendation:** `target = E_eff − goal_rate × 7700 / 7`, clamped to a 150–700 kcal deficit and ≥1450 kcal, rounded to 10. While `calibrating`, `E_eff = 0.6·E + 0.4·prior`.

**Why not just average intake and weight change?** A single 4-week window lags and reacts badly to a one-day salt spike. A state-space filter gives a running estimate with uncertainty, learns faster when data is clean and hedges when it isn't.

**Limits:** Requires logged intake to be reasonably complete for the pairing to be meaningful. A systematic under-reporting bias shifts estimated TDEE down proportionally, but because the recommended intake is also in logged units, the real-world deficit remains approximately right as long as logging style is consistent.

## 2. Trajectory forecast (`ml/tdee.py::forecast_weight`)

- 400 Monte-Carlo simulations over `weeks × 7` days.
- Initial TDEE drawn from `N(E, 0.55·SD_E)` clipped 1000–6000.
- Daily intake noise `N(0, 110 kcal)`.
- Adaptive thermogenesis: `E_t = E_0 − 18·(w_0 − w_t)` (loses ~18 kcal/day of expenditure per kg lost; gains add it back).
- Energy balance → weight change: `Δw = (intake + noise − E_t) / 7700`.
- Partition: `Δlean = f·Δw`, `Δfat = (1−f)·Δw`; `f = 0.20` when protein ≥1.6 g/kg and ≥3 training days (else 0.30) in a deficit; `f = 0.32` (protected) / 0.22 in a surplus.
- Output: weekly median, p10, p90, lean, fat, body-fat %; end values.
- **Limits:** Assumes constant intake and no metabolic-adaptation beyond linear thermogenesis; does not model metabolic adaptation from NEAT suppression; p10–p90 reflects random intake noise + prior TDEE uncertainty, not model misspecification.

## 3. Strength progression & next-session targets (`ml/strength.py`)

- **e1RM:** `e1RM = w · (1 + min(reps + RIR, 20) / 30)` — Epley with reps-in-reserve converted to reps-to-failure. Warm-up sets excluded.
- **Session summary:** best e1RM set per session, top weight/reps/RIR, working sets, session volume.
- **Trend slope:** linear regression on the last 10 session e1RMs with exponential weights (half-life 3 sessions) against date ordinals → kg/week.
- **Plateau flag:** ≥4 sessions, slope ≤0.05 kg/week, and ≥18 days since the last all-time e1RM improvement.
- **Next-session prescription (`recommend_next`):**
  - Uses the most recent session for the exercise (excluding the current active session to avoid feedback loops).
  - `increase`: every top-weight set hit `rep_max` at RIR ≥ target RIR → add one machine increment (`increment_kg`: 2.5 kg dumbbells/bars/cables, 5 kg most Life Fitness stacks and lower-body machines, 10 kg leg press/hack, 1.25 kg small isolation) and reset target reps to `rep_min`.
  - `decrease`: at least half the sets fell below `rep_min` → reduce ~5% rounded to increment.
  - `hold`: otherwise beat last session by one rep per set (capped at `rep_max`); if any set was at RIR ≤1, hold reps instead of pushing.
  - `calibrate`: no history → convert the onboarding baseline (weight × reps @ RIR) through e1RM to a `rep_min` working weight; if neither exists, no weight is suggested and the app asks for RIR 3 calibration.
  - **Readiness autoregulation:** if readiness <55, an `increase` is downgraded to `hold` and the note asks for 3 RIR.
  - **Confidence:** low <3 sessions, medium 3–5, high 6+.
- **Why a transparent rule + regression model instead of a black-box neural net?** With a single athlete, per-exercise data is 1–10 sessions; a flexible network would memorise noise. RIR-adjusted e1RM + recency-weighted slope + double progression is the evidence-aligned inductive bias and every decision is explainable in one sentence.

## 4. Readiness & ACWR (`ml/readiness.py`)

- Session load (AU) = `duration_min × session RPE` (Foster). Cardio load = `duration_min × 6`.
- **ACWR** = 7-day load sum ÷ (mean weekly load over 28 days). Zones: <0.8 underloaded, 0.8–1.3 optimal, 1.3–1.5 caution, >1.5 high.
- **Readiness (0–100):** weighted blend of sleep duration vs 7.5 h (22%), sleep quality (14%), inverse soreness (20%), energy (18%), mood (10%), load balance closeness to 1.05 (16%). If no check-in exists, readiness is `null` ("No check-in") rather than a fabricated number.
- Labels: ≥80 Primed, ≥65 Ready, ≥50 Moderate, <50 Recover (reduces training volume advice).

## 5. Body composition (`ml/bodycomp.py`)

- **US Navy male:** `495 / (1.0324 − 0.19077·log10(waist − neck) + 0.15456·log10(height)) − 450`.
- **US Navy female:** `495 / (1.29579 − 0.35004·log10(waist + hip − neck) + 0.22100·log10(height)) − 450`.
- **Fallback (no waist/neck):** Deurenberg `1.20·BMI + 0.23·age − 10.8·sex − 5.4` (sex=1 male, 0 female). Marked `deurenberg_fallback`.
- Lean mass = weight × (1 − BF/100); FFMI = lean / height_m².

## 6. Running (`ml/running.py`)

- **VDOT:** Daniels–Gilbert: oxygen cost `VO2 = −4.60 + 0.182258·v + 0.000104·v²` with `v` in m/min; `%VO2max = 0.8 + 0.1894393·e^(−0.012778·t) + 0.2989558·e^(−0.1932605·t)`; `VDOT = VO2 / %VO2max`. Equivalent race times solved by 70-step binary search.
- **Riegel:** `T2 = T1 · (D2/D1)^1.06` shown as secondary.
- **Cardio calories:** ACSM walking `VO2 = 3.5 + 0.1·v + 1.8·v·grade` and running `3.5 + 0.2·v + 0.9·v·grade` with `v` in m/min, `kcal = VO2·kg/1000·5·minutes`; MET table for cycling/elliptical/stairs/sports.
- Predictions use the highest-VDOT logged run.

## 7. Momentum & daily missions (`services/analytics.py::momentum`)

Weighted 7-day adherence score (0–100):

| Component | Weight | Definition |
|---|---|---|
| Training | 25% | min(1, completed sessions in last 7 days / training days in plan) |
| Protein | 25% | days at ≥95% protein target / 7 |
| Calorie budget | 15% | days within ±10% of calorie target / 7 |
| Sleep | 15% | 7-day average sleep / sleep target (7.5 h) |
| Steps | 10% | 7-day average steps / step target (default 9,000) |
| Weigh-ins | 10% | min(1, weight logs in last 7 days / 5) |

Labels: ≥80 Locked in, ≥60 Building, ≥40 Drifting, else Reset week.

**Daily missions (100 XP):** workout (or rest-day 8k steps) 10, protein 20, calorie budget 15, water 10, steps 10, sleep 7h+ 10, weigh-in 10, creatine 10, check-in 5.

## 8. Coach (`ml/coach.py` + `services/llm.py`)

- Deterministic rule engine generates 0–8 signals from trend rate, protein/calorie averages, session count, plateaus, sleep, steps, readiness, body-fat reality check.
- Optional LLM (`qwen3.5:4b` via Ollama, `think: false`, JSON mode) receives a compact numeric digest and returns `{headline, summary, actions[3]}`. The cache key includes a SHA-1 fingerprint of the digest, so new food/workout logs invalidate stale summaries automatically.
- If Ollama is offline or returns malformed JSON, the endpoint falls back to the top rule insights with `source: "rules"`.

## 9. AI meal parsing

- **Text:** `qwen3.5:4b` with a strict JSON schema prompt (items with name, grams, per-100g kcal/P/C/F, confidence). Native portion conventions are given to the model (roti 40 g, katori 150 g, scoop whey 30 g, milk 250 g, etc.).
- **Photo:** client compresses to ≤1024 px JPEG (quality 0.82); `qwen3-vl:8b-instruct` estimates visible items and portion weights.
- **Database matcher (`routers/ai.py::_match_food`):** token-overlap similarity with bonuses for exact/substring match and `dishes` category, cooked-intent boost for generic words (dal, rice, roti, sabzi, curry…), penalties for dry/raw foods without explicit dry intent. Matched items use the database's per-100g macros × grams; unmatched items are labelled "AI estimate — not in database" and keep model macros.
- **Every parsed item is shown pre-log with editable grams and include checkbox; nothing is silently committed.** The user confirms.

## 10. Training data bookkeeping

- `kcal` and macros are snapshotted onto `food_logs` at log time so later food catalogue edits do not rewrite history.
- Sessions exclude the current session's own sets from its targets; finishing a session triggers PR detection against earlier finished sessions.
- Weekly volume = Σ(weight × reps) over working sets; e1RM trend uses only sets with weight > 0 and reps > 0.
