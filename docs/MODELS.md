# Models & Calibration

Soma uses small, transparent models that can be explained in one sentence and tested against synthetic ground truth. This document describes the current implementation; tests live in `backend/tests/`.

## 1. Energy balance and adaptive TDEE

**State:** `[true weight kg, expenditure kcal/day]`, with `weight_t = weight_{t-1} + (intake_t − expenditure_{t-1}) / 7700`.

- **Prior:** Mifflin–St Jeor BMR × activity multiplier (`sedentary 1.2`, `light 1.375`, `moderate 1.5`, `very 1.6`, `athlete 1.725`). The prior is blended in while confidence is `calibrating`.
- **Observation:** robust scale update with a wider variance for off-trend readings (water/salt/creatine).
- **Missing intake:** imputed from the rolling mean of recent complete days (or the prior). This preserves continuity but is the main source of logging bias: if unlogged days contain extra snacks, the filter reads expenditure low. The Weekly Body Lab Brief explicitly notes this limitation.
- **Robustness:** state clamped to physiological bounds; malformed/missing values ignored. No fabricated default weight: with no weight reading and no start weight, trend/TDEE/forecast/recommendation fields return `null`.
- **Outputs:** trend weight (mean of last 3 filtered states), rate (slope of last up to 14 trend points), 90% credible band (`±1.645 × sd`), paired-day count, confidence:
  - `calibrating`: < 10 paired days
  - `building`: 10–20 paired days or wide sd
  - `calibrated`: ≥ 21 paired days and sd ≤ 180 kcal
- **Date handling:** all "today"/window calculations use the configured timezone (`SOMA_TZ`), never the container UTC date.

### Calorie recommendation

`recommended_intake(tdee, goal_rate_kg_wk, prior_tdee, confidence)` uses the app's **positive = loss pace** contract (as labelled in Onboarding/Settings):

- `goal_rate > 0`: deficit = clip(rate × 7700 / 7, 150–700) kcal/day; calories floor at 1400 kcal with `floor_warning` when below 1500.
- `|goal_rate| < 0.05`: maintenance rounded to 10 kcal.
- `goal_rate < 0`: lean-gain surplus = clip(|rate| × 7700 / 7, 100–500) kcal/day.
- `deficit_kcal` and `expected_rate_kg_wk` are positive for loss; `None` TDEE returns `None` values rather than guesses.

## 2. Weight forecast

`forecast_weight` runs 400 Monte-Carlo futures (default `seed=7`, overridable for calibration):

- Energy imbalance converts to weight at 7700 kcal/kg with process noise proportional to uncertainty.
- Lean/fat partition: protein ≥ 1.6 g/kg and ≥ 3 training days protects lean mass (~80% of loss from fat in a deficit); otherwise a Forbes-style partition is used.
- Adaptive thermogenesis: −18 kcal/day per kg lost.
- Returns weekly points, end median and p10–p90 cone, body-fat estimate and assumptions.

The cone is intentionally wide. The calibration test checks that the deterministic energy-balance end weight lies inside the p10–p90 cone in ≥ 80% of seeded runs.

## 3. Strength progression

### Summaries and trend

- Loaded lifts (`machine`, `cable`, `barbell`, `dumbbell`): RIR-adjusted Epley e1RM: `weight × (1 + (reps + RIR)/30)`, effective reps capped at 20. Missing RIR defaults to **2** everywhere — never 0/failure.
- Assisted machines (`assisted`): weight is assistance; **lower assistance = harder**. Best set is most reps then lowest assist; no e1RM or PR is computed.
- Bodyweight (`bodyweight`): 0 kg is valid; progression is reps/variation, never an e1RM PR.
- Volume: dumbbells multiply by 2 (load is logged per hand); assisted/bodyweight add 0 external tonnage; other loaded lifts ×1.
- Trend: linear regression on the last 10 session e1RMs with exponential recency weights (half-life 3 sessions).

### Plateau detection

- ≥ 4 sessions.
- A new best must exceed the running best by `max(0.25 kg, 1%)` to reset the improvement clock (noise deadband; +0.01 kg does not reset).
- Plateau when trend slope ≤ 0.05 kg/week **and** ≥ **21 days** since the last real improvement.

### Next-session prescription

- **Increase only after all planned working sets** at the top of the rep range with target RIR on the top load. A single logged set never triggers an increase.
- **Decrease** when a majority of sets fall below `rep_min` and the top load is at least two increments above the station base.
- **Rounding:** half-up to the station's achievable increment from its base load (e.g. 5 kg steps → 17.5 becomes 20, 22.5 becomes 25, 50 stays 50). Station Cards can override `increment_kg` and `base_kg`.
- **DB increments:** increments apply per hand; tonnage doubles for volume.
- **Baseline calibration:** baseline ≥ rep_max bumps one increment (e.g. 20 × 12 on a 5 kg station → 25); mid-range at compatible RIR holds; otherwise estimates a starting load from e1RM.
- **Readiness autoregulation (session weekday only):** readiness is applied to the day being viewed, not every day in the plan and not past/future sessions.
  - score < 65: hold load, target RIR 3, one fewer set (never increase).
  - score < 50: hold load, target RIR 3, volume reduced ~30% (at least 1 set, never increase/decrease).
- **Deload weeks:** programme deload weeks (5 and 10, from the programme start date) override to 2 sets, RIR 3, ~20% lighter (assisted: more assistance; bodyweight: reps at 0 kg).
- **Plateau advice:** after 3+ flat weeks, check sleep/calories first, then change stimulus or deload.

## 4. Readiness and ACWR

- Composite of sleep duration (22%), sleep quality (14%), freshness/soreness (20%), energy (18%), mood (10%), training-load balance (16%).
- When ACWR has no training history (`zone = none`), the load component and its weight are **removed** rather than fabricating ~95/100.
- A partial check-in still scores using neutral defaults for missing fields, is flagged `estimated`, and advice tells the user to complete the check-in.
- No check-in → score `null` with `estimated: true`.
- ACWR = 7-day session-RPE load ÷ average weekly load over 28 days; 0.8–1.3 optimal, >1.5 spike.

## 5. Body composition

- **US Navy circumference** when waist + neck (and hip for female) are present. Typical error ±3–4% body fat; Soma shows a ±3.5% range.
- **Deurenberg BMI fallback** when tape is missing, labelled *BMI estimate (Deurenberg)* with a ±5.5% range; never silently presented as a tape measurement.
- Lean/fat mass use current weight; BMI/FFMI are derived. Estimates are self-tracking guides, not diagnoses.
- Measurement sheets start blank and send only entered fields, so logging waist never creates a phantom weigh-in.

## 6. Cardio and running

- **ACSM** equations estimate incline-walk/run energy expenditure when weight/speed/incline are available; fallback MET estimates otherwise.
- **VDOT** from Daniels–Gilbert oxygen-cost equations; race equivalents at 5K/10K/half/marathon.
- **Riegel** `T2 = T1 × (D2/D1)^1.06` is only shown for distance ratios 0.5×–2×; outside that it returns `null`.
- Runs under **1 km** are rejected for VDOT/race projections (`valid: false`) because of pacing noise.

## 7. Scoring and copy consistency

- **Protein hit** requires ≥ 99.5% of target (~100%, allowing rounding) everywhere: momentum, scorecard, nutrition summary, missions, coach. No 95% loophole.
- **Calorie budget mission** requires intake between 80% and 105% of target — severely under-eating no longer counts as success.
- **Nutrition averages** divide by the full 7-day window, not only logged days; logged-day count is shown separately.
- **Life modes** (`exam`, `fest`, `travel`, `sick`, `normal`) suppress "Drifting"/"Reset week" momentum labels and switch scorecard advice to informational grace guidance.
- **PRs** require a loaded exercise and exceed the prior best by at least `max(0.25 kg, 1%)`; assisted/bodyweight sets are excluded.
- **Reminders** use a 120-minute catch-up window and a per-day dedupe key instead of exact-minute polling.

## 8. Calibration harness

Run:

```bash
cd backend && pytest tests/test_calibration.py tests/test_fixes.py -q
```

`tests/test_calibration.py` is deterministic:

1. **Clean rolling-origin TDEE:** 140 days synthetic, true TDEE 2700 kcal, weekly origins from day 60. Asserts MAE < 150 kcal and 90% CI coverage ≥ 80%. Current run: MAE ≈ 17 kcal, coverage 100%.
2. **Sparse logging bias:** 50% of days unlogged with +250 kcal unlogged snacks. Asserts the filter is biased low (conservative), |bias| < 350 kcal, and CI coverage ≥ 70%. Current run: bias ≈ −149 kcal, coverage 100%. This is the documented logging-bias limitation, surfaced in the weekly brief.
3. **Forecast coverage:** 25 seeds, 12-week deterministic end weight; asserts p10–p90 coverage ≥ 80% and median bias < 1.5 kg.
4. **No-weight handling:** all-null weights with no fallback weight produce null trend/TDEE/CI.

`tests/test_fixes.py` covers recommendation clipping/floor/gain, Riegel bounds, sub-1 km runs, readiness without ACWR, protein threshold, station rounding, DB/assisted/bodyweight volume, full-set increase rule, readiness and deload prescription, baseline bump, and plateau deadband/21-day rule.

## 9. Known limitations

- TDEE cannot distinguish unlogged intake from lower expenditure; log most days for best accuracy.
- Body-fat circumference formulas are population regressions; individual error can exceed the stated range.
- Strength e1RM from RIR assumes users rate reps-in-reserve consistently; trend noise is higher when RIR is missing.
- Readiness and Momentum weights are pragmatic, not clinically validated.
- Race projections assume similar training and conditions.
- Nothing in Soma is medical advice.
