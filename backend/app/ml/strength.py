"""Strength progression models.

- RIR-adjusted e1RM per session (Epley with reps-in-reserve).
- Recency-weighted trend slope per exercise and plateau detection.
- Next-session prescription: double progression + readiness autoregulation +
  baseline calibration when no history exists.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime
from typing import Any, Sequence

import numpy as np


def e1rm(weight_kg: float, reps: float, rir: float = 0.0) -> float:
    """Estimated 1RM from a submaximal set. RIR is converted to reps-to-failure."""
    if not weight_kg or weight_kg <= 0 or not reps or reps <= 0:
        return 0.0
    effective_reps = min(float(reps) + max(0.0, float(rir or 0.0)), 20.0)
    return float(weight_kg) * (1.0 + effective_reps / 30.0)


def _round_to_increment(weight: float, inc: float) -> float:
    inc = inc if inc and inc > 0 else 2.5
    return round(max(inc, round(weight / inc) * inc), 2)


def _safe_rir(v: Any) -> float:
    try:
        if v is None:
            return 2.0
        return float(v)
    except (TypeError, ValueError):
        return 2.0


def _parse_date(s: str) -> datetime:
    try:
        return datetime.fromisoformat(str(s)[:10])
    except ValueError:
        return datetime(1970, 1, 1)


def summarize_history(sets: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse raw sets into per-session summaries for one exercise."""
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for s in sets:
        if s.get("is_warmup"):
            continue
        if not s.get("weight_kg") or s["weight_kg"] <= 0 or not s.get("reps"):
            continue
        grouped[int(s["session_id"])].append(s)
    sessions: list[dict[str, Any]] = []
    for sid, rows in grouped.items():
        rows_sorted = sorted(rows, key=lambda r: r.get("set_number", 0))
        best = max(rows_sorted, key=lambda r: e1rm(r["weight_kg"], r["reps"], _safe_rir(r.get("rir"))))
        sessions.append(
            {
                "session_id": sid,
                "date": str(rows_sorted[0].get("date") or ""),
                "e1rm": round(e1rm(best["weight_kg"], best["reps"], _safe_rir(best.get("rir"))), 2),
                "top_weight": float(best["weight_kg"]),
                "top_reps": int(best["reps"]),
                "top_rir": _safe_rir(best.get("rir")),
                "sets": [
                    {
                        "set_number": int(r.get("set_number", i + 1)),
                        "weight_kg": float(r["weight_kg"]),
                        "reps": int(r["reps"]),
                        "rir": _safe_rir(r.get("rir")),
                    }
                    for i, r in enumerate(rows_sorted)
                ],
                "volume": round(sum(float(r["weight_kg"]) * int(r["reps"]) for r in rows_sorted), 1),
            }
        )
    sessions.sort(key=lambda x: (_parse_date(x["date"]), x["session_id"]))
    return sessions


def strength_trend(sessions: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Recency-weighted linear slope of e1RM (kg/week) + plateau detection."""
    if not sessions:
        return {"sessions": 0, "slope_kg_wk": 0.0, "e1rm_now": 0.0, "change_pct": 0.0, "plateau": False}
    pts = sessions[-10:]
    e1 = np.array([p["e1rm"] for p in pts], dtype=float)
    days = np.array([_parse_date(p["date"]).toordinal() for p in pts], dtype=float)
    # Exponential weights favour recent sessions (half-life 3 sessions)
    w = np.power(0.5, (len(pts) - 1 - np.arange(len(pts))) / 3.0)
    slope_kg_per_day = 0.0
    if len(pts) >= 2 and np.ptp(days) > 0:
        x = days - days.mean()
        denom = float(np.sum(w * x * x))
        if denom > 0:
            slope_kg_per_day = float(np.sum(w * x * (e1 - np.average(e1, weights=w))) / denom)
    best_so_far = max(p["e1rm"] for p in sessions)
    latest = sessions[-1]["e1rm"]
    plateau = False
    if len(sessions) >= 4:
        # Day of the most recent all-time-best improvement (first session where best was set counts)
        running_best = -1.0
        best_improve_idx = 0
        for i, p in enumerate(sessions):
            if p["e1rm"] > running_best + 0.01:
                running_best = p["e1rm"]
                best_improve_idx = i
        days_since_improvement = int(days[-1] - days[best_improve_idx])
        if slope_kg_per_day * 7 <= 0.05 and days_since_improvement >= 18:
            plateau = True
    first = sessions[0]["e1rm"]
    change_pct = ((latest - first) / first * 100.0) if first else 0.0
    return {
        "sessions": len(sessions),
        "slope_kg_wk": round(slope_kg_per_day * 7.0, 2),
        "e1rm_now": round(latest, 1),
        "e1rm_best": round(best_so_far, 1),
        "change_pct": round(change_pct, 1),
        "plateau": plateau,
    }


def recommend_next(
    exercise: dict[str, Any],
    history_sets: Sequence[dict[str, Any]],
    baseline: dict[str, Any] | None,
    sets: int,
    rep_min: int,
    rep_max: int,
    target_rir: float,
    rest_sec: int,
    readiness: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Prescribe the next session's weight/reps for one exercise."""
    inc = float(exercise.get("increment_kg") or 2.5)
    sets = max(1, int(sets))
    rep_min, rep_max = int(rep_min), int(rep_max)
    sessions = summarize_history(history_sets)
    trend = strength_trend(sessions)
    confidence = "low" if len(sessions) < 3 else ("medium" if len(sessions) < 6 else "high")
    last_sets: list[dict[str, Any]] = sessions[-1]["sets"] if sessions else []
    last_summary = sessions[-1] if sessions else None

    action = "calibrate"
    reason = ""
    targets: list[dict[str, Any]] = []
    weight: float | None = None

    if last_sets:
        top_weight = max(s["weight_kg"] for s in last_sets)
        top_sets = [s for s in last_sets if abs(s["weight_kg"] - top_weight) < 1e-6]
        all_top = len(top_sets) >= min(len(last_sets), max(1, sets - 1)) and all(
            s["reps"] >= rep_max and s["rir"] >= target_rir for s in top_sets
        )
        below = [s for s in last_sets if s["reps"] < rep_min]
        any_grind = any(s["rir"] <= 1.0 for s in last_sets)
        if all_top:
            weight = _round_to_increment(top_weight + inc, inc)
            action = "increase"
            reason = f"All top sets hit {rep_max}+ reps at RIR {target_rir:g}+. Add {inc:g} kg and rebuild reps."
            target_reps = [rep_min] * sets
        elif len(below) >= max(1, math.ceil(len(last_sets) / 2)) and top_weight >= inc * 2:
            weight = _round_to_increment(top_weight * 0.95, inc)
            action = "decrease"
            reason = "Most sets fell below the rep range. Drop ~5% and rebuild quality reps."
            target_reps = [rep_min] * sets
        else:
            weight = top_weight
            action = "hold"
            target_reps = []
            for i in range(sets):
                src = last_sets[min(i, len(last_sets) - 1)]
                if src["reps"] < rep_min:
                    target_reps.append(rep_min)
                elif any_grind:
                    target_reps.append(min(src["reps"], rep_max))
                else:
                    target_reps.append(min(src["reps"] + 1, rep_max))
            reason = (
                "Hold load — match last session with one extra rep in reserve."
                if any_grind
                else "Hold load — beat last session by one rep per set, then add weight."
            )
    elif baseline and baseline.get("weight_kg"):
        base_w = float(baseline["weight_kg"])
        base_r = float(baseline.get("reps") or rep_min)
        base_rir = _safe_rir(baseline.get("rir"))
        est_1rm = e1rm(base_w, base_r, base_rir)
        if base_r >= rep_min and base_r <= rep_max - 1 and abs(base_rir - target_rir) <= 1:
            weight = _round_to_increment(base_w, inc)
        else:
            weight = _round_to_increment(est_1rm / (1.0 + (rep_min + target_rir) / 30.0), inc)
        action = "calibrate"
        reason = "Starts from your baseline estimate — log the first session to calibrate."
        target_reps = [rep_min] * sets
    else:
        weight = None
        action = "calibrate"
        reason = "No history yet — pick a load that leaves 3 reps in reserve; targets calibrate after one session."
        target_reps = [rep_min] * sets

    # Readiness autoregulation
    low_readiness = bool(readiness and readiness.get("score") is not None and readiness["score"] < 55)
    if low_readiness:
        if action == "increase" and last_sets:
            weight = max(s["weight_kg"] for s in last_sets)
            target_reps = [rep_min] * sets
        action = "hold" if action == "increase" else action
        reason += " Low readiness today: hold the load and keep 3 reps in reserve."
        if target_reps:
            target_reps = [min(r, rep_max) for r in target_reps]

    if weight is not None:
        targets = [
            {"set": i + 1, "weight_kg": round(float(weight), 2), "reps": int(rep), "rir": target_rir}
            for i, rep in enumerate(target_reps)
        ]
    else:
        targets = [
            {"set": i + 1, "weight_kg": None, "reps": int(rep), "rir": 3}
            for i, rep in enumerate(target_reps)
        ]

    plateau_advice = None
    if trend.get("plateau"):
        plateau_advice = (
            "e1RM has been flat for 3+ weeks. Check sleep and calories first; then change stimulus "
            "(switch rep range or variation for 4 weeks) or take a deload week."
        )

    return {
        "exercise_id": exercise.get("id"),
        "name": exercise.get("name"),
        "muscle_group": exercise.get("muscle_group"),
        "load_type": exercise.get("load_type"),
        "increment_kg": inc,
        "action": action,
        "confidence": confidence,
        "sets_planned": sets,
        "suggested_weight_kg": round(float(weight), 2) if weight is not None else None,
        "rep_min": rep_min,
        "rep_max": rep_max,
        "target_rir": target_rir,
        "rest_sec": rest_sec,
        "targets": targets,
        "reason": reason,
        "plateau": trend.get("plateau", False),
        "plateau_advice": plateau_advice,
        "trend": trend,
        "last_session": {
            "date": last_summary["date"],
            "sets": last_sets,
            "e1rm": last_summary["e1rm"],
        }
        if last_summary
        else None,
    }


def confidence_weighted_1rm(history_sessions: Sequence[dict[str, Any]], latest_weight: float | None) -> float | None:
    """Latest bodyweight-adjusted strength index if bodyweight provided (for coach)."""
    if not history_sessions or not latest_weight:
        return None
    return round(history_sessions[-1]["e1rm"] / latest_weight, 2)
