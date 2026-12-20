"""Readiness score, training-load monitoring (ACWR) and session load maths."""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any, Sequence


def _clip(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def session_load(duration_min: float, rpe: float) -> float:
    """Foster session-RPE load (AU)."""
    return max(0.0, float(duration_min or 0)) * max(0.0, float(rpe or 0))


def acwr(loads_by_day: Sequence[tuple[str, float]], as_of: date) -> dict[str, Any]:
    """Acute:chronic workload ratio (7-day sum / mean 7-day load over 28 days)."""
    by_day: dict[str, float] = {}
    for d, load in loads_by_day:
        by_day[d] = by_day.get(d, 0.0) + float(load or 0.0)
    acute = 0.0
    chronic_total = 0.0
    for i in range(28):
        day = (as_of - timedelta(days=i)).isoformat()
        v = by_day.get(day, 0.0)
        if i < 7:
            acute += v
        chronic_total += v
    chronic_weekly = chronic_total * 7.0 / 28.0
    ratio = acute / chronic_weekly if chronic_weekly > 0 else (1.0 if acute == 0 else 1.6)
    if acute == 0 and chronic_total == 0:
        zone = "none"
    elif ratio < 0.8:
        zone = "underloaded"
    elif ratio <= 1.3:
        zone = "optimal"
    elif ratio <= 1.5:
        zone = "caution"
    else:
        zone = "high"
    return {
        "acute_load_7d": round(acute, 0),
        "chronic_weekly_load": round(chronic_weekly, 0),
        "ratio": round(ratio, 2),
        "zone": zone,
    }


def readiness_score(
    sleep_hours: float | None,
    sleep_quality: int | None,
    soreness: int | None,
    energy: int | None,
    mood: int | None,
    acwr_ratio: float | None,
    has_checkin: bool,
    complete: bool = True,
    stress: float | None = None,
    sleep_target_h: float = 7.5,
) -> dict[str, Any]:
    """Composite 0-100 readiness with transparent components.

    Sub-scores (higher = better): sleep duration vs 7.5h target, sleep quality,
    inverse soreness, energy, mood, ACWR closeness to 1.0. If no check-in exists,
    returns a neutral-low default flagged `estimated`.
    """
    if not has_checkin:
        return {
            "score": None,
            "label": "No check-in",
            "estimated": True,
            "components": {},
            "advice": "Log sleep, soreness and energy to calibrate readiness.",
        }
    comps: dict[str, float] = {}
    sh = float(sleep_hours) if sleep_hours is not None else 7.0
    try:
        _target = float(sleep_target_h or 7.5)
    except (TypeError, ValueError):
        _target = 7.5
    if _target <= 0:
        _target = 7.5
    comps["sleep_duration"] = _clip(sh / _target * 100.0)
    comps["sleep_quality"] = _clip(((sleep_quality if sleep_quality is not None else 3) - 1) / 4.0 * 100.0)
    comps["soreness_inv"] = _clip((5 - (soreness if soreness is not None else 2)) / 4.0 * 100.0)
    comps["energy"] = _clip(((energy if energy is not None else 3) - 1) / 4.0 * 100.0)
    comps["mood"] = _clip(((mood if mood is not None else 3) - 1) / 4.0 * 100.0)
    weights = {
        "sleep_duration": 0.22,
        "sleep_quality": 0.14,
        "soreness_inv": 0.20,
        "energy": 0.18,
        "mood": 0.10,
        "load": 0.16,
    }
    if stress is not None:
        try:
            comps["stress_inv"] = _clip((6.0 - float(stress)) / 4.0 * 100.0)
            weights["stress_inv"] = 0.08
        except (TypeError, ValueError):
            pass
    if acwr_ratio is None:
        # No training load logged yet: don't fabricate a 95/100 "load" component.
        weights.pop("load")
    else:
        dist = abs(float(acwr_ratio) - 1.05)
        comps["load"] = _clip(100.0 - dist * 90.0)
    score = round(sum(comps[k] * w for k, w in weights.items()) / sum(weights.values()))
    if score >= 80:
        label = "Primed"
        advice = "Green light — push working sets close to target RIR."
    elif score >= 65:
        label = "Ready"
        advice = "Normal session. Follow the targets."
    elif score >= 50:
        label = "Moderate"
        advice = "Hold loads, keep 1 extra rep in reserve."
    else:
        label = "Recover"
        advice = "Low readiness — reduce volume 30-40% or take a walk + mobility day."
    estimated = not complete
    if estimated:
        advice = "Partial check-in — log sleep, soreness and energy for a full readiness score. " + advice
    return {
        "score": score,
        "label": label,
        "estimated": estimated,
        "components": {k: round(v, 0) for k, v in comps.items()},
        "advice": advice,
    }
