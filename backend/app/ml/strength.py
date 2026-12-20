"""Strength progression models.

- RIR-adjusted e1RM per session (Epley with reps-in-reserve) for loaded lifts only.
- Separate handling for loaded / assisted / bodyweight / timed exercises.
- Recency-weighted trend slope per exercise and plateau detection (21-day rule).
- Next-session prescription: double progression, all-planned-sets requirement,
  station-card increments/base resistance, readiness autoregulation and deloads.
- Deloads: 2 sets, ~20% lighter, RIR 3.
"""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any, Sequence

import numpy as np

DEFAULT_INCREMENTS = {
    "machine": 5.0,
    "cable": 2.5,
    "barbell": 2.5,
    "dumbbell": 2.5,
    "assisted": 5.0,
    "bodyweight": 0.0,
}


def e1rm(weight_kg: float, reps: float, rir: float = 0.0) -> float:
    """Estimated 1RM from a submaximal loaded set. RIR is converted to reps-to-failure."""
    try:
        if not weight_kg or weight_kg <= 0 or not reps or reps <= 0:
            return 0.0
        effective_reps = min(float(reps) + max(0.0, float(rir or 0.0)), 20.0)
        return float(weight_kg) * (1.0 + effective_reps / 30.0)
    except (TypeError, ValueError):
        return 0.0


def _round_to_increment(weight: float, inc: float, base: float = 0.0) -> float:
    """Round to an achievable station load using half-up rounding (no banker's rounding)."""
    if not inc or inc <= 0:
        return round(max(0.0, float(weight)), 2)
    base = max(0.0, float(base or 0.0))
    steps = math.floor(max(0.0, float(weight) - base) / inc + 0.5)
    return round(base + steps * inc, 2)


def _round_up_increment(weight: float, inc: float, base: float = 0.0) -> float:
    if not inc or inc <= 0:
        return round(max(0.0, float(weight)), 2)
    base = max(0.0, float(base or 0.0))
    steps = math.ceil(max(0.0, float(weight) - base) / inc - 1e-9)
    return round(base + steps * inc, 2)


def safe_rir(v: Any) -> float:
    """Default to RIR 2 when missing; missing RIR is never treated as failure (0)."""
    try:
        if v is None:
            return 2.0
        x = float(v)
        return x if math.isfinite(x) else 2.0
    except (TypeError, ValueError):
        return 2.0


_safe_rir = safe_rir  # backwards-compatible alias


def _parse_date(s: str) -> datetime:
    try:
        return datetime.fromisoformat(str(s)[:10])
    except ValueError:
        return datetime(1970, 1, 1)


def is_loaded(load_type: str | None) -> bool:
    return (load_type or "machine") not in ("assisted", "bodyweight")


def volume_multiplier(load_type: str | None) -> float:
    """Dumbbell loads are logged per hand -> double tonnage. Assisted/bodyweight do not add external tonnage."""
    lt = load_type or "machine"
    if lt == "dumbbell":
        return 2.0
    if lt in ("assisted", "bodyweight"):
        return 0.0
    return 1.0


def set_volume(weight_kg: float | None, reps: int | None, load_type: str | None = None) -> float:
    mult = volume_multiplier(load_type)
    if mult == 0:
        return 0.0
    return float(weight_kg or 0.0) * int(reps or 0) * mult


def summarize_history(sets: Sequence[dict[str, Any]], load_type: str | None = "loaded") -> list[dict[str, Any]]:
    """Collapse raw sets into per-session summaries for one exercise.

    Loaded: best set by RIR-adjusted e1RM. Assisted/bodyweight: best set by reps
    (assist load is inverted difficulty and never counts as a PR/e1RM).
    """
    kind = load_type or "machine"
    loaded = is_loaded(kind)
    grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for s in sets:
        if s.get("is_warmup"):
            continue
        reps = s.get("reps")
        if not reps or int(reps) <= 0:
            continue
        w = s.get("weight_kg")
        try:
            wf = float(w) if w is not None else 0.0
        except (TypeError, ValueError):
            wf = 0.0
        if loaded and wf <= 0:
            continue
        if not loaded and wf < 0:
            continue
        grouped[int(s["session_id"])].append({**s, "weight_kg": wf})
    sessions: list[dict[str, Any]] = []
    for sid, rows in grouped.items():
        rows_sorted = sorted(rows, key=lambda r: (r.get("set_number") or r.get("id") or 0))
        if loaded:
            best = max(rows_sorted, key=lambda r: e1rm(r["weight_kg"], r["reps"], safe_rir(r.get("rir"))))
            best_e1rm = e1rm(best["weight_kg"], best["reps"], safe_rir(best.get("rir")))
        else:
            # assisted: prefer most reps at the lowest assistance; bodyweight: most reps
            if kind == "assisted":
                best = max(rows_sorted, key=lambda r: (int(r["reps"]), -r["weight_kg"]))
            else:
                best = max(rows_sorted, key=lambda r: int(r["reps"]))
            best_e1rm = 0.0
        sessions.append(
            {
                "session_id": sid,
                "date": str(rows_sorted[0].get("date") or ""),
                "e1rm": round(best_e1rm, 2),
                "top_weight": float(best["weight_kg"]),
                "top_reps": int(best["reps"]),
                "top_rir": safe_rir(best.get("rir")),
                "rir_complete": all(r.get("rir") is not None for r in rows_sorted),
                "sets": [
                    {
                        "set_number": int(r.get("set_number", i + 1)),
                        "weight_kg": float(r["weight_kg"]),
                        "reps": int(r["reps"]),
                        "rir": safe_rir(r.get("rir")),
                        "rir_missing": r.get("rir") is None,
                    }
                    for i, r in enumerate(rows_sorted)
                ],
                "volume": round(sum(set_volume(r["weight_kg"], r["reps"], kind) for r in rows_sorted), 1),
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
        x = days - float(np.average(days, weights=w))
        y_mean = float(np.average(e1, weights=w))
        denom = float(np.sum(w * x * x))
        if denom > 0:
            slope_kg_per_day = float(np.sum(w * x * (e1 - y_mean)) / denom)
    # Noise deadband: only a >0.25 kg (or >1%) real improvement resets the plateau clock.
    best_so_far = max(p["e1rm"] for p in sessions)
    latest = sessions[-1]["e1rm"]
    plateau = False
    if len(sessions) >= 4 and latest > 0:
        running_best = -1.0
        best_improve_ordinal = _parse_date(sessions[0]["date"]).toordinal()
        for p in sessions:
            threshold = max(0.25, running_best * 0.01) if running_best > 0 else 0.0
            if p["e1rm"] > running_best + threshold:
                running_best = p["e1rm"]
                best_improve_ordinal = _parse_date(p["date"]).toordinal()
        days_since_improvement = int(_parse_date(sessions[-1]["date"]).toordinal() - best_improve_ordinal)
        if slope_kg_per_day * 7 <= 0.05 and days_since_improvement >= 21:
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


def _trend_confidence(sessions: Sequence[dict[str, Any]]) -> str:
    if len(sessions) < 3:
        return "low"
    span_days = int((_parse_date(sessions[-1]["date"]) - _parse_date(sessions[0]["date"])).days)
    rir_ok = sum(1 for s in sessions[-6:] if s.get("rir_complete")) >= max(1, min(6, len(sessions)) - 1)
    if len(sessions) >= 6 and span_days >= 21 and rir_ok:
        return "high"
    if len(sessions) >= 3 and span_days >= 7:
        return "medium"
    return "low"


def _build_targets(weight: float | None, sets: int, reps: list[int], rir: float) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i in range(sets):
        rep = reps[min(i, len(reps) - 1)] if reps else 8
        out.append({"set": i + 1, "weight_kg": round(float(weight), 2) if weight is not None else None, "reps": int(rep), "rir": float(rir)})
    return out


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
    deload: bool = False,
    station: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Prescribe the next session's weight/reps for one exercise.

    `load_type`: machine/cable/barbell/dumbbell (loaded), assisted (weight = assistance
    kg, lower is harder), bodyweight (0 kg, progress reps/seconds).
    `station` may override increment_kg/base_kg from a per-machine Station Card.
    """
    kind = exercise.get("load_type") or "machine"
    loaded = is_loaded(kind)
    station = station or {}
    default_inc = DEFAULT_INCREMENTS.get(kind, 2.5)
    inc = float(station.get("increment_kg") or exercise.get("increment_kg") or default_inc)
    if kind == "bodyweight":
        inc = 0.0
    base = float(station.get("base_kg") or 0.0) if loaded else 0.0

    orig_sets = max(1, int(sets))
    planned_sets = orig_sets
    rep_min, rep_max = int(rep_min), int(rep_max)
    sessions = summarize_history(history_sets, load_type=kind)
    trend = strength_trend(sessions)
    confidence = _trend_confidence(sessions)
    last_sets: list[dict[str, Any]] = sessions[-1]["sets"] if sessions else []
    last_summary = sessions[-1] if sessions else None

    action = "calibrate"
    reason = ""
    weight: float | None = None
    target_reps: list[int] = []
    final_rir = float(target_rir)

    if kind == "bodyweight":
        weight = 0.0
        if last_sets:
            all_planned = len(last_sets) >= orig_sets
            all_top = all_planned and all(s["reps"] >= rep_max and s["rir"] >= target_rir for s in last_sets)
            if all_top:
                action = "increase"
                target_reps = [min(rep_max + 5, max(s["reps"] for s in last_sets) + 1)] * orig_sets
                reason = f"All sets hit {rep_max}+ reps at RIR {target_rir:g}+ — add reps, a pause, or a harder variation."
            else:
                action = "hold"
                target_reps = []
                for i in range(orig_sets):
                    src = last_sets[min(i, len(last_sets) - 1)]
                    target_reps.append(min(rep_max, int(src["reps"]) + 1) if int(src["reps"]) < rep_max else rep_max)
                reason = "Bodyweight/0 kg — match last session and add a rep per set, then progress variation."
        else:
            weight = 0.0
            target_reps = [rep_min] * orig_sets
            reason = "Bodyweight exercise — log reps at 0 kg to calibrate; progress reps or variation."
    elif kind == "assisted":
        if last_sets:
            all_planned = len(last_sets) >= orig_sets
            all_top = all_planned and all(s["reps"] >= rep_max and s["rir"] >= target_rir for s in last_sets)
            last_assist = max(s["weight_kg"] for s in last_sets)
            below = [s for s in last_sets if s["reps"] < rep_min]
            if all_top:
                weight = max(0.0, _round_to_increment(last_assist - inc, inc))
                action = "increase"
                target_reps = [rep_min] * orig_sets
                reason = f"Top reps hit — reduce assistance by {inc:g} kg ({last_assist:g} → {weight:g} kg) to make it harder."
            elif len(below) >= max(1, math.ceil(len(last_sets) / 2)):
                weight = _round_to_increment(last_assist + inc, inc)
                action = "hold"
                target_reps = [rep_min] * orig_sets
                reason = f"Most sets below {rep_min} reps — add assistance (easier) to {weight:g} kg and rebuild reps."
            else:
                weight = _round_to_increment(last_assist, inc)
                action = "hold"
                target_reps = []
                for i in range(orig_sets):
                    src = last_sets[min(i, len(last_sets) - 1)]
                    target_reps.append(min(rep_max, int(src["reps"]) + 1) if int(src["reps"]) < rep_max else rep_max)
                reason = "Hold assistance — beat last session by one rep per set, then reduce assistance."
        elif baseline and baseline.get("weight_kg") is not None:
            weight = max(0.0, _round_to_increment(float(baseline["weight_kg"]), inc))
            target_reps = [rep_min] * orig_sets
            reason = "Starts from your baseline assist estimate — log the first session to calibrate."
        else:
            weight = None
            target_reps = [rep_min] * orig_sets
            reason = "Pick an assist load that lets you hit the rep target with ~3 RIR; log it to calibrate."
    else:
        # Loaded exercise
        if last_sets:
            top_weight = max(s["weight_kg"] for s in last_sets)
            top_sets = [s for s in last_sets if abs(s["weight_kg"] - top_weight) < 1e-6]
            all_top = (
                len(last_sets) >= orig_sets
                and len(top_sets) >= orig_sets
                and all(s["reps"] >= rep_max and s["rir"] >= target_rir for s in top_sets)
            )
            below = [s for s in last_sets if s["reps"] < rep_min]
            any_grind = any(s["rir"] <= 1.0 for s in last_sets)
            if all_top:
                weight = _round_to_increment(top_weight + inc, inc, base)
                action = "increase"
                target_reps = [rep_min] * orig_sets
                reason = f"All {orig_sets} planned sets hit {rep_max}+ reps at RIR {target_rir:g}+. Add {inc:g} kg and rebuild reps."
            elif len(below) >= max(1, math.ceil(len(last_sets) / 2)) and top_weight >= base + inc * 2:
                weight = max(base, _round_to_increment(top_weight - inc, inc, base))
                action = "decrease"
                target_reps = [rep_min] * orig_sets
                reason = f"Most sets fell below {rep_min} reps. Drop one increment to {weight:g} kg and rebuild quality reps."
            else:
                weight = _round_to_increment(top_weight, inc, base)
                action = "hold"
                target_reps = []
                for i in range(orig_sets):
                    src = last_sets[min(i, len(last_sets) - 1)]
                    if src["reps"] < rep_min:
                        target_reps.append(rep_min)
                    elif any_grind:
                        target_reps.append(min(src["reps"], rep_max))
                    else:
                        target_reps.append(min(int(src["reps"]) + 1, rep_max))
                if len(last_sets) < orig_sets:
                    reason = f"Only {len(last_sets)}/{orig_sets} sets logged — hold load and complete all planned sets before increasing."
                elif any_grind:
                    reason = "Hold load — match last session with one extra rep in reserve."
                else:
                    reason = "Hold load — beat last session by one rep per set, then add weight."
        elif baseline and baseline.get("weight_kg"):
            base_w = float(baseline["weight_kg"])
            base_r = float(baseline.get("reps") or rep_min)
            base_rir = safe_rir(baseline.get("rir"))
            est_1rm = e1rm(base_w, base_r, base_rir)
            if base_r >= rep_max:
                weight = _round_to_increment(base_w + inc, inc, base)
            elif base_r >= rep_min and abs(base_rir - target_rir) <= 1:
                weight = _round_to_increment(base_w, inc, base)
            else:
                target_load = est_1rm / (1.0 + (rep_min + target_rir) / 30.0)
                weight = _round_up_increment(target_load, inc, base)
            action = "calibrate"
            reason = "Starts from your baseline estimate — log the first session to calibrate."
            target_reps = [rep_min] * orig_sets
        else:
            weight = None
            action = "calibrate"
            reason = "No history yet — pick a load that leaves 3 reps in reserve; targets calibrate after one session."
            target_reps = [rep_min] * orig_sets

    def _held_reps() -> list[int]:
        if not last_sets:
            return [rep_min] * orig_sets
        if kind == "bodyweight":
            return [
                min(rep_max, int(last_sets[min(i, len(last_sets) - 1)]["reps"]) + 1)
                if int(last_sets[min(i, len(last_sets) - 1)]["reps"]) < rep_max
                else rep_max
                for i in range(orig_sets)
            ]
        grind = kind not in ("assisted", "bodyweight") and any(s["rir"] <= 1.0 for s in last_sets)
        out: list[int] = []
        for i in range(orig_sets):
            src = last_sets[min(i, len(last_sets) - 1)]
            if kind == "assisted":
                out.append(min(int(src["reps"]) + 1, rep_max) if int(src["reps"]) < rep_max else rep_max)
            elif src["reps"] < rep_min:
                out.append(rep_min)
            elif grind:
                out.append(min(src["reps"], rep_max))
            else:
                out.append(min(int(src["reps"]) + 1, rep_max))
        return out

    # Pain flag takes precedence over progression/readiness increases (deload below still applies).
    pain_flag = bool(station.get("pain_flag"))
    if pain_flag:
        final_rir = max(final_rir, 3.0)
        if last_sets:
            top_prev_pain = max(s["weight_kg"] for s in last_sets)
            if kind == "assisted":
                weight = _round_to_increment(top_prev_pain, inc)
            elif kind == "bodyweight":
                weight = 0.0
            else:
                weight = _round_to_increment(top_prev_pain, inc, base)
            action = "hold"
        elif weight is not None:
            action = "hold"
        action = "hold" if (last_sets or weight is not None) else action
        target_reps = _held_reps()
        wtxt = f"{weight:g} kg" if weight is not None else "the last load"
        reason = f"Pain flagged on this station — hold at {wtxt}, no increase or decrease. Swap variation or ease off if pain persists."

    # Readiness autoregulation — only applied on the day it belongs to (caller passes readiness only for session day).
    rscore = None
    if readiness and readiness.get("score") is not None:
        try:
            rscore = float(readiness["score"])
        except (TypeError, ValueError):
            rscore = None
    if rscore is not None and rscore < 65:
        final_rir = 3.0
        top_prev = max((s["weight_kg"] for s in last_sets), default=None) if last_sets else None
        converted = False
        if action == "increase" and not pain_flag:
            if kind == "bodyweight":
                weight = 0.0
            elif kind == "assisted":
                weight = _round_to_increment(top_prev if top_prev is not None else (weight or 0.0), inc)
            else:
                weight = _round_to_increment(top_prev, inc, base) if top_prev is not None else weight
            action = "hold"
            converted = True
            wtxt = f"{weight:g} kg" if weight is not None else "the last load"
            reason = f"Hold load at {wtxt} — readiness is low, so no increase today."
        elif action == "decrease" and last_sets and not pain_flag:
            weight = _round_to_increment(max(s["weight_kg"] for s in last_sets), inc, base)
            action = "hold"
            converted = True
            reason = f"Hold load at {weight:g} kg — readiness is low, so no drop or increase today; rebuild reps at this weight."
        if rscore < 50:
            planned_sets = max(1, round(orig_sets * 0.7))
            reason += " Recover: reduce volume ~30%, no increases, keep 3 RIR."
        else:
            planned_sets = max(1, orig_sets - 1)
            reason += " Moderate readiness: one fewer set, hold load, keep 3 RIR."
        if converted:
            target_reps = _held_reps()
        if not target_reps:
            target_reps = [min(rep_max, rep_min + 1)] * planned_sets
        target_reps = [min(r, rep_max) for r in target_reps][:planned_sets]

    if deload:
        planned_sets = min(2, planned_sets)
        final_rir = 3.0
        if weight is not None:
            if kind == "assisted":
                weight = _round_to_increment(weight + max(inc, weight * 0.2), inc)
            elif kind == "bodyweight":
                weight = 0.0
            else:
                weight = _round_to_increment(max(base, weight * 0.8), inc, base)
        target_reps = [rep_min] * planned_sets
        action = "deload"
        reason = "Deload week — 2 sets, ~20% lighter, RIR 3. Recover, don't chase PRs."
        if pain_flag:
            reason += " Pain flagged on this station — no increase or decrease beyond the deload load."

    if weight is not None:
        weight = round(max(0.0, float(weight)), 2)
    if not target_reps:
        target_reps = [rep_min] * planned_sets
    targets = _build_targets(weight, planned_sets, target_reps, final_rir)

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
        "load_type": kind,
        "load_kind": kind,
        "increment_kg": inc,
        "base_kg": base,
        "action": action,
        "confidence": confidence,
        "sets_planned": planned_sets,
        "suggested_weight_kg": weight,
        "rep_min": rep_min,
        "rep_max": rep_max,
        "target_rir": final_rir,
        "rest_sec": rest_sec,
        "targets": targets,
        "reason": reason.strip(),
        "plateau": trend.get("plateau", False),
        "plateau_advice": plateau_advice,
        "trend": trend,
        "deload": deload,
        "station_applied": bool(station),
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
