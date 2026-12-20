"""Energy-balance models: trend weight, adaptive TDEE, body-weight forecasting.

State-space model (MacroFactor-style):
    state = [true_weight_kg, expenditure_kcal_per_day]
    w_t = w_{t-1} + (intake_t - E_{t-1}) / 7700
    E_t = E_{t-1} + process_noise
A robust Kalman filter smooths noisy scale readings and learns expenditure from
the intake-vs-weight-balance relationship. Forecasts use a Monte-Carlo energy
partition model with adaptive thermogenesis and Forbes-style lean/fat partition.
"""
from __future__ import annotations

import copy
import math
from datetime import date, timedelta
from functools import lru_cache
from typing import Any, Sequence

import numpy as np

KCAL_PER_KG = 7700.0


def mifflin_st_jeor(weight_kg: float, height_cm: float, age: int, sex: str = "male") -> float:
    s = 5 if sex == "male" else -161
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + s


def activity_multiplier(level: str) -> float:
    return {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.5,
        "very": 1.6,
        "athlete": 1.725,
    }.get(level, 1.5)


def formula_tdee(
    weight_kg: float,
    height_cm: float,
    age: int,
    sex: str,
    activity: str,
) -> float:
    return mifflin_st_jeor(weight_kg, height_cm, age, sex) * activity_multiplier(activity)


def _safe_float(x: Any) -> float | None:
    try:
        if x is None:
            return None
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def kalman_energy_balance(
    dates: Sequence[str],
    weights: Sequence[float | None],
    intakes: Sequence[float | None],
    prior_tdee: float,
    fallback_weight: float | None,
    rho: float = KCAL_PER_KG,
) -> dict[str, Any]:
    """Run the two-state Kalman filter over a contiguous daily series.

    `dates` ISO YYYY-MM-DD, length n; `weights[i]` and `intakes[i]` are that day's
    values or None. Returns trend series, current trend weight, adaptive TDEE with
    credible interval, rate of change and a calibration confidence label.
    """
    n = len(dates)
    w_obs = [_safe_float(v) for v in weights]
    k_obs = [_safe_float(v) for v in intakes]
    known = [v is not None and v >= 500 for v in k_obs]

    valid_weights = [(i, v) for i, v in enumerate(w_obs) if v is not None and 30 < v < 350]
    if not valid_weights:
        return _empty_estimate(dates, fallback_weight, prior_tdee if fallback_weight is not None else None)

    first_idx = min(i for i, _ in valid_weights)
    # Initial state from the first reading (back-cast earlier days as flat trend)
    w0 = valid_weights[0][1]
    x = np.array([w0, float(np.clip(prior_tdee, 900, 6000))], dtype=float)
    P = np.array([[1.2**2, 0.0], [0.0, 280.0**2]], dtype=float)
    F_base = np.array([[1.0, -1.0 / rho], [0.0, 1.0]], dtype=float)

    series: list[dict[str, Any]] = []
    trend_hist: list[float] = []
    paired_days = 0
    recent_known: list[bool] = []
    rolling_intake: list[float] = []
    last_known_intake = float(prior_tdee)
    tdee_log: list[float] = []

    for i in range(n):
        known_i = known[i]
        intake_val = k_obs[i] if known_i else None
        recent_known.append(known_i)
        if len(recent_known) > 4:
            recent_known.pop(0)
        if known_i and intake_val is not None:
            rolling_intake.append(intake_val)
            if len(rolling_intake) > 7:
                rolling_intake.pop(0)
            last_known_intake = intake_val
        # Imputation for days without a complete food log
        if intake_val is not None:
            use_intake = intake_val
        elif rolling_intake:
            use_intake = float(np.mean(rolling_intake))
        else:
            use_intake = float(prior_tdee)

        # Predict
        F = F_base.copy()
        x = F @ x + np.array([use_intake / rho, 0.0])
        q_w = 0.06**2
        q_e = (10.0 if known_i else 45.0) ** 2
        Q = np.diag([q_w, q_e])
        P = F @ P @ F.T + Q

        # Update on scale reading
        y = w_obs[i]
        updated = False
        if y is not None and 30 < y < 350:
            resid = y - x[0]
            # Robust observation variance for off-trend scale readings (water, salt, creatine)
            R = (0.30**2) if abs(resid) <= 0.85 else (1.25**2)
            S = P[0, 0] + R
            K = P[:, 0] / S
            x = x + K * resid
            P = (np.eye(2) - np.outer(K, np.array([1.0, 0.0]))) @ P
            updated = True
            # Identifiability: weight reading + mostly complete recent intake
            if sum(recent_known) >= 3:
                paired_days += 1

        x[1] = float(np.clip(x[1], 900, 6000))
        x[0] = float(np.clip(x[0], 30, 350))
        trend_hist.append(float(x[0]))
        tdee_log.append(float(x[1]))
        series.append(
            {
                "date": dates[i],
                "trend_weight": round(float(x[0]), 2),
                "weight": _safe_float(w_obs[i]),
                "intake": intake_val,
                "tdee": round(float(x[1]), 0),
                "updated": updated,
            }
        )

    # Back-fill trend for days before first weight using first trend value
    for i in range(0, first_idx):
        series[i]["trend_weight"] = round(float(trend_hist[0]) if trend_hist else w0, 2)

    trend_now = float(np.mean(trend_hist[-3:])) if len(trend_hist) >= 3 else float(trend_hist[-1])
    tdee = float(x[1])
    tdee_sd = float(math.sqrt(max(P[1, 1], 0.0)))

    # Rate of change from last up to 14 trend points
    recent = np.array(trend_hist[-14:], dtype=float)
    if len(recent) >= 4:
        t = np.arange(len(recent), dtype=float)
        slope_per_day = float(np.polyfit(t, recent, 1)[0])
        rate_kg_wk = slope_per_day * 7.0
    else:
        rate_kg_wk = (float(np.mean(rolling_intake)) - tdee) / rho * 7.0 if rolling_intake else 0.0

    cal_weeks = max(1, paired_days)
    confidence = "calibrating"
    if paired_days >= 21 and tdee_sd <= 180:
        confidence = "calibrated"
    elif paired_days >= 10:
        confidence = "building"

    known_intakes = [v for v in k_obs if v is not None and v >= 500]
    avg7 = float(np.mean(known_intakes[-7:])) if known_intakes else None
    avg14 = float(np.mean(known_intakes[-14:])) if known_intakes else None

    return {
        "n_days": n,
        "weight_days": len(valid_weights),
        "intake_days": len(known_intakes),
        "paired_days": paired_days,
        "trend_weight_kg": round(trend_now, 2),
        "latest_weight_kg": round(valid_weights[-1][1], 2),
        "adaptive_tdee": round(tdee, 0),
        "tdee_sd": round(tdee_sd, 0),
        "tdee_ci": [round(tdee - 1.645 * tdee_sd, 0), round(tdee + 1.645 * tdee_sd, 0)],
        "rate_kg_wk": round(rate_kg_wk, 2),
        "confidence": confidence,
        "avg_intake_7d": round(avg7, 0) if avg7 is not None else None,
        "avg_intake_14d": round(avg14, 0) if avg14 is not None else None,
        "series": series,
    }


def _empty_estimate(dates: Sequence[str], fallback_weight: float | None, prior_tdee: float | None) -> dict[str, Any]:
    tw = round(fallback_weight, 2) if fallback_weight is not None else None
    tdee = round(prior_tdee, 0) if prior_tdee else None
    series = [
        {
            "date": d,
            "trend_weight": tw,
            "weight": None,
            "intake": None,
            "tdee": tdee,
            "updated": False,
        }
        for d in dates
    ]
    return {
        "n_days": len(dates),
        "weight_days": 0,
        "intake_days": 0,
        "paired_days": 0,
        "trend_weight_kg": tw,
        "latest_weight_kg": None,
        "adaptive_tdee": tdee,
        "tdee_sd": 280.0 if tdee is not None else None,
        "tdee_ci": [round(tdee - 460, 0), round(tdee + 460, 0)] if tdee is not None else None,
        "rate_kg_wk": 0.0 if tw is not None else None,
        "confidence": "calibrating",
        "avg_intake_7d": None,
        "avg_intake_14d": None,
        "series": series,
    }


def recommended_intake(
    tdee: float | None,
    goal_rate_kg_wk: float | None,
    prior_tdee: float | None = None,
    confidence: str = "building",
) -> dict[str, Any]:
    """Recommend daily calories for a goal pace (kg/week).

    Positive goal_rate = loss pace (the app's "loss pace" contract), 0 = maintenance,
    negative = lean gain. Deficit is clipped to a safe 150–700 kcal/day band and
    calories never fall below a 1400 kcal floor.
    """
    if tdee is None:
        return {"calories": None, "low": None, "high": None, "deficit_kcal": None,
                "expected_rate_kg_wk": None, "tdee_used": None, "floor_warning": False}
    tdee_eff = float(tdee)
    if confidence == "calibrating" and prior_tdee:
        tdee_eff = 0.6 * tdee + 0.4 * float(prior_tdee)
    goal_rate = float(goal_rate_kg_wk or 0.0)
    if abs(goal_rate) < 0.05:
        calories = round(tdee_eff / 10.0) * 10
    elif goal_rate > 0:
        deficit = float(np.clip(goal_rate * KCAL_PER_KG / 7.0, 150, 700))
        calories = max(1400.0, tdee_eff - deficit)
        calories = round(calories / 10.0) * 10
    else:
        surplus = float(np.clip(abs(goal_rate) * KCAL_PER_KG / 7.0, 100, 500))
        calories = round((tdee_eff + surplus) / 10.0) * 10
    actual_deficit = tdee_eff - calories
    return {
        "calories": int(calories),
        "low": int(round((calories - 120) / 10) * 10),
        "high": int(round((calories + 120) / 10) * 10),
        "deficit_kcal": int(round(actual_deficit)),
        "expected_rate_kg_wk": round(actual_deficit * 7.0 / KCAL_PER_KG, 2),
        "tdee_used": int(round(tdee_eff)),
        "floor_warning": bool(calories < 1500 and goal_rate > 0),
    }


def _forecast_weight_impl(
    start_weight_kg: float,
    bodyfat_pct: float | None,
    tdee: float,
    tdee_sd: float,
    intake_kcal: float,
    protein_g: float,
    weeks: int = 12,
    training_days: int = 4,
    seed: int = 7,
    n_sims: int = 400,
) -> dict[str, Any]:
    """Monte-Carlo forecast of weight (and lean/fat mass) over N weeks.

    Weight change per day = energy_imbalance / 7700. Partition: adequate protein and
    resistance training keep roughly 80% of weight change as fat (deficit), otherwise
    70%. TDEE adapts down ~18 kcal per kg lost (adaptive thermogenesis).
    """
    weeks = int(np.clip(weeks, 1, 52))
    rng = np.random.default_rng(seed)
    bf0 = float(np.clip(bodyfat_pct if bodyfat_pct else 22.0, 4.0, 60.0))
    lean0 = start_weight_kg * (1 - bf0 / 100.0)
    fat0 = start_weight_kg * (bf0 / 100.0)

    base_tdee = rng.normal(tdee, max(40.0, tdee_sd * 0.55), n_sims)
    base_tdee = np.clip(base_tdee, 1000, 6000)
    daily_noise = rng.normal(0.0, 110.0, (n_sims, weeks * 7))
    w = np.full(n_sims, start_weight_kg, dtype=float)
    lean = np.full(n_sims, lean0, dtype=float)
    fat = np.full(n_sims, fat0, dtype=float)

    protected = protein_g >= 1.6 * lean0 and training_days >= 3
    lean_frac_deficit = 0.20 if protected else 0.30
    lean_frac_surplus = 0.32 if protected else 0.22

    weekly = [
        {
            "week": 0,
            "weight": round(float(start_weight_kg), 2),
            "low": round(float(start_weight_kg), 2),
            "high": round(float(start_weight_kg), 2),
            "lean": round(float(lean0), 2),
            "fat": round(float(fat0), 2),
            "bf_pct": round(float(bf0), 1),
        }
    ]
    days = weeks * 7
    for d in range(days):
        tdee_t = base_tdee - 18.0 * (start_weight_kg - w)
        energy = (intake_kcal + daily_noise[:, d]) - tdee_t
        delta_w = energy / KCAL_PER_KG
        lf = np.where(energy < 0, lean_frac_deficit, lean_frac_surplus)
        delta_lean = lf * delta_w
        delta_fat = (1 - lf) * delta_w
        lean = np.maximum(lean + delta_lean, 25.0)
        fat = np.maximum(fat + delta_fat, 2.0)
        w = lean + fat
        if (d + 1) % 7 == 0:
            wk = (d + 1) // 7
            weekly.append(
                {
                    "week": wk,
                    "weight": round(float(np.median(w)), 2),
                    "low": round(float(np.percentile(w, 10)), 2),
                    "high": round(float(np.percentile(w, 90)), 2),
                    "lean": round(float(np.median(lean)), 2),
                    "fat": round(float(np.median(fat)), 2),
                    "bf_pct": round(float(np.median(100 * fat / np.maximum(w, 1))), 1),
                }
            )

    end = weekly[-1]
    return {
        "start_weight_kg": round(start_weight_kg, 2),
        "intake_kcal": int(round(intake_kcal)),
        "tdee": int(round(tdee)),
        "weekly": weekly,
        "end": end,
        "weeks": weeks,
        "assumptions": {
            "protein_protected": protected,
            "adaptive_thermogenesis_kcal_per_kg": 18,
            "lean_fraction_deficit": lean_frac_deficit,
        },
    }


@lru_cache(maxsize=128)
def _forecast_cached(
    start_w: float, bf: float, tdee_r: float, sd_r: float, intake_r: float,
    protein_r: float, weeks: int, training_days: int, seed: int, n_sims: int,
) -> dict[str, Any]:
    return _forecast_weight_impl(start_w, bf, tdee_r, sd_r, intake_r, protein_r, weeks, training_days, seed, n_sims)


def forecast_weight(
    start_weight_kg: float,
    bodyfat_pct: float | None,
    tdee: float,
    tdee_sd: float,
    intake_kcal: float,
    protein_g: float,
    weeks: int = 12,
    training_days: int = 4,
    seed: int = 7,
    n_sims: int = 400,
) -> dict[str, Any]:
    """Monte-Carlo forecast (cached on rounded inputs; deterministic given seed)."""
    bf = float(bodyfat_pct) if bodyfat_pct else 22.0
    cached = _forecast_cached(
        round(float(start_weight_kg), 2), round(bf, 1), round(float(tdee), 0),
        round(float(tdee_sd or 0), 0), round(float(intake_kcal), 0),
        round(float(protein_g), 1), int(weeks), int(training_days), int(seed), int(n_sims),
    )
    return copy.deepcopy(cached)


def date_grid(start: date, end: date) -> list[str]:
    days = (end - start).days
    return [(start + timedelta(days=i)).isoformat() for i in range(days + 1)]
