"""Running performance: Daniels VDOT, Riegel projections and treadmill energy."""
from __future__ import annotations

import math
from typing import Any


def _vdot_raw(distance_m: float, time_s: float) -> float | None:
    if distance_m <= 0 or time_s <= 0:
        return None
    t_min = time_s / 60.0
    v = distance_m / t_min  # metres per minute
    vo2 = -4.60 + 0.182258 * v + 0.000104 * v * v
    pct = 0.8 + 0.1894393 * math.exp(-0.012778 * t_min) + 0.2989558 * math.exp(-0.1932605 * t_min)
    if pct <= 0:
        return None
    return vo2 / pct


def vdot_from_race(distance_m: float, time_s: float) -> float | None:
    raw = _vdot_raw(distance_m, time_s)
    return round(raw, 1) if raw is not None else None


def _time_for_distance_at_vdot(distance_m: float, vdot: float) -> float | None:
    """Binary search time (seconds) whose Daniels %VO2max matches vdot."""
    lo, hi = 30.0, 300000.0
    for _ in range(70):
        mid = (lo + hi) / 2.0
        est = _vdot_raw(distance_m, mid)
        if est is None:
            return None
        if est > vdot:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def riegel(distance1_m: float, time1_s: float, distance2_m: float, exponent: float = 1.06) -> float | None:
    if distance1_m <= 0 or time1_s <= 0 or distance2_m <= 0:
        return None
    # Riegel's 1.06 exponent is only validated within roughly 0.5x–2x of the
    # reference distance; outside that, projections drift badly.
    ratio = distance2_m / distance1_m
    if ratio < 0.5 or ratio > 2.0:
        return None
    return time1_s * ratio ** exponent


def format_time(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    s = int(round(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}:{m:02d}:{sec:02d}"
    return f"{m}:{sec:02d}"


def running_predictions(distance_km: float, time_min: float) -> dict[str, Any]:
    """Predict equivalent race times from one effort."""
    if distance_km < 1.0:
        # Sub-1 km efforts are too noisy for a meaningful VDOT / race projection.
        return {"input": {"distance_km": distance_km, "time_min": round(time_min, 2)},
                "pace_per_km": None, "vdot": None, "predictions": {}, "riegel": {},
                "valid": False, "note": "Log a run of at least 1 km for VDOT projections."}
    dist_m = float(distance_km) * 1000.0
    time_s = float(time_min) * 60.0
    vdot_raw = _vdot_raw(dist_m, time_s)
    vdot = round(vdot_raw, 1) if vdot_raw is not None else None
    pace_s_km = time_s / float(distance_km) if distance_km else None
    preds: dict[str, Any] = {}
    distances = {"5k": 5000.0, "10k": 10000.0, "half": 21097.5, "marathon": 42195.0}
    riegel_preds: dict[str, str] = {}
    for key, dm in distances.items():
        t_vdot = _time_for_distance_at_vdot(dm, vdot_raw) if vdot_raw else None
        t_r = riegel(dist_m, time_s, dm)
        preds[key] = {
            "seconds": round(t_vdot, 1) if t_vdot else None,
            "display": format_time(t_vdot),
            "riegel_display": format_time(t_r) if t_r else None,
        }
        riegel_preds[key] = format_time(t_r) if t_r else None
    return {
        "input": {"distance_km": distance_km, "time_min": round(time_min, 2)},
        "pace_per_km": format_time(pace_s_km),
        "vdot": vdot,
        "predictions": preds,
        "riegel": riegel_preds,
        "valid": True,
        "note": "Riegel shown only within 0.5–2× the reference distance; VDOT is the primary projection.",
    }


def cardio_calories(
    kind: str,
    duration_min: float,
    weight_kg: float,
    speed_kmh: float | None = None,
    incline_pct: float | None = None,
) -> float:
    """ACSM metabolic equations for walking/running; MET table for the rest."""
    dur = max(0.0, float(duration_min or 0))
    w = max(30.0, float(weight_kg or 75.0))
    if kind in ("walk", "incline_walk") and speed_kmh and speed_kmh <= 25:
        grade = max(0.0, (incline_pct or 0.0)) / 100.0
        speed_m_min = speed_kmh * 1000.0 / 60.0  # ACSM equations use m/min
        vo2 = 3.5 + 0.1 * speed_m_min + 1.8 * speed_m_min * grade
    elif kind == "run" and speed_kmh and speed_kmh <= 25:
        grade = max(0.0, (incline_pct or 0.0)) / 100.0
        speed_m_min = speed_kmh * 1000.0 / 60.0
        vo2 = 3.5 + 0.2 * speed_m_min + 0.9 * speed_m_min * grade
    else:
        met = {
            "walk": 3.5,
            "incline_walk": 6.0,
            "run": 9.8,
            "cycle": 6.8,
            "elliptical": 5.0,
            "sports": 7.0,
            "stairs": 8.0,
            "other": 4.0,
        }.get(kind, 4.5)
        if speed_kmh and speed_kmh > 25:  # ACSM invalid at this speed: MET fallback
            met = 6.0 if kind in ("walk", "incline_walk") else 9.8 if kind == "run" else met
        vo2 = met * 3.5
    # kcal/min = VO2 (ml/kg/min) * weight (kg) / 1000 * 5 kcal/L
    kcal_min = vo2 * w / 1000.0 * 5.0
    return round(kcal_min * dur, 1)


def default_run_speed(distance_km: float | None, duration_min: float | None) -> float | None:
    if distance_km and duration_min and duration_min > 0:
        return distance_km / (duration_min / 60.0)
    return None
