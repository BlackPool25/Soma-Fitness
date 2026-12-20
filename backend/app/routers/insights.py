"""Coach insights, model diagnostics and weekly digest context."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends

from ..db import get_db
from ..ml.bodycomp import body_composition
from ..ml.coach import build_insights
from ..ml.strength import is_loaded, safe_rir, strength_trend, summarize_history
from ..ml.tdee import forecast_weight, formula_tdee, recommended_intake
from ..security import current_user
from ..services import analytics
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api/insights", tags=["insights"])


def _plateau_exercises(conn, uid: int, as_of: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT ws.session_id, ws.exercise_id, ws.set_number, ws.weight_kg, ws.reps, ws.rir, ws.is_warmup,
                  s.date, e.name, e.load_type
           FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
           JOIN exercises e ON e.id = ws.exercise_id
           WHERE s.user_id = ? AND s.status = 'done' AND s.date <= ?
           ORDER BY s.date ASC, s.id ASC, ws.set_number ASC""",
        (uid, as_of),
    ).fetchall()
    by_ex: dict[int, list[dict]] = defaultdict(list)
    names: dict[int, str] = {}
    for r in rows:
        by_ex[int(r["exercise_id"])].append(dict(r))
        names[int(r["exercise_id"])] = r["name"]
    out = []
    for ex_id, sets in by_ex.items():
        if sets and not is_loaded(sets[0].get("load_type")):
            continue
        sessions = summarize_history(sets, load_type=sets[0].get("load_type") if sets else "loaded")
        if len(sessions) < 4:
            continue
        tr = strength_trend(sessions)
        if tr.get("plateau"):
            out.append({"exercise_id": ex_id, "name": names[ex_id], **tr})
    out.sort(key=lambda x: x["slope_kg_wk"])
    return out


def build_context(conn, uid: int, day: str) -> dict[str, Any]:
    profile = get_profile(conn, uid)
    est = analytics.estimator(conn, uid, end=day)
    estimate = est["estimate"]
    nut = analytics.nutrition_averages(conn, uid, days=7, end=day)
    day_d = date.fromisoformat(day)
    start7 = (day_d - timedelta(days=6)).isoformat()
    sessions_7 = conn.execute(
        "SELECT COUNT(*) AS c FROM workout_sessions WHERE user_id = ? AND status = 'done' AND date BETWEEN ? AND ?",
        (uid, start7, day),
    ).fetchone()["c"]
    rd = analytics.readiness_for(conn, uid, day)
    sleep_avg = analytics.daily_metric_avg(conn, uid, "sleep_hours", 7, day)
    steps_avg = analytics.daily_metric_avg(conn, uid, "steps", 7, day)
    latest_w = analytics.latest_weight(conn, uid, day)
    waist = conn.execute(
        "SELECT waist_cm FROM body_logs WHERE user_id = ? AND waist_cm IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
        (uid, day),
    ).fetchone()
    neck = conn.execute(
        "SELECT neck_cm FROM body_logs WHERE user_id = ? AND neck_cm IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
        (uid, day),
    ).fetchone()
    hip = conn.execute(
        "SELECT hip_cm FROM body_logs WHERE user_id = ? AND hip_cm IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
        (uid, day),
    ).fetchone()
    comp_weight = latest_w or estimate["trend_weight_kg"]
    comp = body_composition(
        comp_weight, profile["height_cm"],
        waist["waist_cm"] if waist else None, neck["neck_cm"] if neck else None,
        hip["hip_cm"] if hip else None, profile["sex"], profile["age"],
    )
    from ..ml.strength import e1rm as _e1rm
    waist_now_row = conn.execute(
        "SELECT waist_cm, date FROM body_logs WHERE user_id = ? AND waist_cm IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
        (uid, day),
    ).fetchone()
    waist_old_row = conn.execute(
        "SELECT waist_cm, date FROM body_logs WHERE user_id = ? AND waist_cm IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
        (uid, (date.fromisoformat(day) - timedelta(days=14)).isoformat()),
    ).fetchone()
    waist_change_cm = (
        round(float(waist_now_row["waist_cm"]) - float(waist_old_row["waist_cm"]), 1)
        if waist_now_row and waist_old_row else None
    )
    strength_improving = False
    recent_rows = conn.execute(
        """SELECT ws.exercise_id, ws.weight_kg, ws.reps, ws.rir, ws.is_warmup, s.date
           FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
           WHERE s.user_id = ? AND s.status = 'done' AND s.date BETWEEN ? AND ?""",
        (uid, (date.fromisoformat(day) - timedelta(days=27)).isoformat(), day),
    ).fetchall()
    split_day = (date.fromisoformat(day) - timedelta(days=13)).isoformat()
    best_recent: dict[int, float] = {}
    best_early: dict[int, float] = {}
    for r in recent_rows:
        if r["is_warmup"]:
            continue
        val = _e1rm(r["weight_kg"], r["reps"], safe_rir(r["rir"]))
        ex = int(r["exercise_id"])
        target_map = best_recent if r["date"] >= split_day else best_early
        if val > target_map.get(ex, 0.0):
            target_map[ex] = val
    if any(ex in best_early and val > best_early[ex] + 0.01 for ex, val in best_recent.items()):
        strength_improving = True
    plateaus = _plateau_exercises(conn, uid, day)
    rec = recommended_intake(estimate["adaptive_tdee"], profile["goal_rate_kg_wk"], estimate["prior_tdee"], estimate["confidence"])
    # Program phase overrides the goal-rate recommendation (diet break / grow phases), computed inline.
    prog = None
    phase_key = None
    is_diet_break = False
    try:
        from ..services.program import program_status as _program_status
        prog = _program_status(conn, uid, day)
    except Exception:
        prog = None
    if prog:
        phase_key = (prog.get("phase") or {}).get("key")
        is_diet_break = bool(prog.get("is_diet_break_week")) or phase_key == "diet_break"
    adaptive = estimate.get("adaptive_tdee")
    if adaptive is not None:
        delta = None
        if prog:
            if is_diet_break or phase_key == "grow_decide":
                delta = 0
            elif phase_key == "grow_reverse":
                delta = 125
            elif phase_key in ("grow_accumulate", "grow_intensify", "grow_volume"):
                delta = 250
        if delta is not None:
            new_cal = round(float(adaptive) + float(delta))
            rec = {**rec, "calories": new_cal, "phase_key": phase_key, "phase_adjustment": float(delta),
                   "deficit_kcal": round(float(adaptive) - new_cal, 1)}
    fw = latest_w or estimate["trend_weight_kg"]
    return {
        "date": day,
        "profile": profile,
        "estimate": estimate,
        "formula_tdee": round(formula_tdee(fw, profile["height_cm"], profile["age"], profile["sex"], profile["activity_level"])) if fw else None,
        "nutrition": nut,
        "sessions_last_7d": sessions_7,
        "target_sessions": len(profile.get("training_days") or []),
        "plateau_exercises": plateaus,
        "readiness": rd,
        "sleep_avg": sleep_avg,
        "steps_avg": steps_avg,
        "body": {
            "weight_kg": fw,
            "trend_weight_kg": estimate["trend_weight_kg"],
            "bodyfat_pct": comp.get("bodyfat_pct"),
            "bodyfat_range": comp.get("bodyfat_range"),
            "method": comp.get("method"),
            "method_label": comp.get("method_label"),
            "lean_mass_kg": comp.get("lean_mass_kg"),
            "fat_mass_kg": comp.get("fat_mass_kg"),
        },
        "goal_weight_kg": profile.get("goal_weight_kg"),
        "program_phase": phase_key,
        "is_diet_break_week": is_diet_break,
        "recommendation": rec,
        "plateaus": plateaus,
        "waist_change_cm": waist_change_cm,
        "strength_improving": strength_improving,
    }


def coach_material(conn, uid: int, day: str) -> dict[str, Any]:
    ctx = build_context(conn, uid, day)
    est = ctx["estimate"]
    nut = ctx["nutrition"]
    profile = ctx["profile"]
    insight_ctx = {
        "trend": est,
        "protein_avg": nut["averages"]["protein"] if nut["days_logged"] else None,
        "protein_target": profile["protein_target_g"],
        "calories_avg": nut["averages"]["kcal"] if nut["days_logged"] else None,
        "calorie_target": profile["target_calories"],
        "sessions_last_7d": ctx["sessions_last_7d"],
        "target_sessions": ctx["target_sessions"],
        "plateau_exercises": ctx["plateau_exercises"],
        "sleep_avg": ctx["sleep_avg"],
        "steps_avg": ctx["steps_avg"],
        "readiness": ctx["readiness"]["readiness"],
        "body": ctx["body"],
        "goal_weight_kg": ctx["goal_weight_kg"],
        "waist_change_cm": ctx.get("waist_change_cm"),
        "strength_improving": ctx.get("strength_improving"),
    }
    insights = build_insights(insight_ctx)
    return {"ctx": ctx, "insights": insights, "insight_ctx": insight_ctx}


@router.get("/weekly")
def weekly_scorecard(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        return analytics.weekly_scorecard(conn, user["id"], day)


@router.get("/coach")
def coach(days: int = 14, date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        data = coach_material(conn, user["id"], day)
    ctx = data["ctx"]
    est = ctx["estimate"]
    return {
        "date": day,
        "insights": data["insights"],
        "metrics": {
            "trend_weight_kg": est["trend_weight_kg"],
            "adaptive_tdee": est["adaptive_tdee"],
            "tdee_ci": est["tdee_ci"],
            "rate_kg_wk": est["rate_kg_wk"],
            "confidence": est["confidence"],
            "formula_tdee": ctx["formula_tdee"],
            "recommendation": ctx["recommendation"],
            "goal_weight_kg": ctx["goal_weight_kg"],
            "bodyfat_pct": ctx["body"]["bodyfat_pct"],
            "protein_avg": ctx["nutrition"]["averages"]["protein"] if ctx["nutrition"]["days_logged"] else None,
            "protein_target": ctx["profile"]["protein_target_g"],
            "calories_avg": ctx["nutrition"]["averages"]["kcal"] if ctx["nutrition"]["days_logged"] else None,
            "calorie_target": ctx["profile"]["target_calories"],
            "sessions_last_7d": ctx["sessions_last_7d"],
            "sleep_avg": ctx["sleep_avg"],
            "steps_avg": ctx["steps_avg"],
            "readiness": ctx["readiness"]["readiness"],
        },
    }


@router.get("/model")
def model_lab(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        data = coach_material(conn, user["id"], day)
    ctx = data["ctx"]
    est = ctx["estimate"]
    profile = ctx["profile"]
    rec = ctx["recommendation"]
    trend_w = est["trend_weight_kg"]
    fc = None
    if trend_w is not None and est.get("adaptive_tdee") is not None:
        fc = forecast_weight(
            trend_w, ctx["body"].get("bodyfat_pct"), est["adaptive_tdee"], est["tdee_sd"] or 250,
            profile["target_calories"] or rec["calories"] or 2000, profile["protein_target_g"] or 160,
            weeks=12, training_days=ctx["target_sessions"],
        )
    # compact TDEE series
    tdee_series = [{"date": s["date"], "trend_weight": s["trend_weight"], "tdee": s["tdee"]} for s in est["series"][-90:]]
    models = [
        {
            "key": "tdee", "name": "Adaptive TDEE", "method": "Two-state Kalman filter (weight + expenditure)",
            "status": est["confidence"],
            "detail": "Learns your real maintenance from logged intake vs smoothed weight. CI narrows with paired days.",
            "inputs": ["daily weight", "daily calories"],
        },
        {
            "key": "forecast", "name": "Trajectory Forecast", "method": "Monte-Carlo energy balance + Forbes partition",
            "status": "active",
            "detail": "400 simulated futures from your TDEE, intake, protein and training; adaptive thermogenesis -18 kcal per kg lost.",
            "inputs": ["trend weight", "body fat %", "TDEE", "intake", "protein"],
        },
        {
            "key": "strength", "name": "Next-Session Targets", "method": "RIR-adjusted e1RM + recency-weighted trend + double progression",
            "status": "active",
            "detail": "Prescribes weight and reps per set, auto-regulates for readiness and flags 3-week plateaus.",
            "inputs": ["logged sets", "RIR", "readiness", "baselines"],
        },
        {
            "key": "readiness", "name": "Readiness & ACWR", "method": "Composite score + acute:chronic workload ratio",
            "status": "active",
            "detail": "Combines sleep, soreness, energy, mood and 7d/28d training load to scale the session.",
            "inputs": ["daily check-in", "session RPE"],
        },
        {
            "key": "bodycomp", "name": "Body Composition", "method": "US Navy circumference + Deurenberg fallback",
            "status": "active",
            "detail": "Estimates body fat, lean mass and FFMI from weight, height, waist, neck (and hip).",
            "inputs": ["weight", "height", "waist", "neck"],
        },
        {
            "key": "running", "name": "Run Projection", "method": "Daniels VDOT + Riegel",
            "status": "active",
            "detail": "Predicts equivalent 5K/10K/half/marathon times from your best logged run.",
            "inputs": ["run distance", "time"],
        },
    ]
    return {
        "date": day,
        "estimate": est,
        "formula_tdee": ctx["formula_tdee"],
        "recommendation": rec,
        "forecast": fc,
        "tdee_series": tdee_series,
        "models": models,
        "readiness": ctx["readiness"],
    }
