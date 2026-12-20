"""Single aggregated payload for the Today dashboard (mobile-friendly, one round-trip)."""
from __future__ import annotations

from datetime import date as Date, timedelta

from fastapi import APIRouter, Depends

from ..db import get_db
from ..ml.bodycomp import body_composition
from ..ml.tdee import forecast_weight
from ..security import current_user
from ..services import analytics
from ..services.program import program_status
from .helpers import get_profile, parse_date, today_iso
from .insights import coach_material
from .workouts import _enriched_plan

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


def _logging_streak(conn, uid: int, day: str) -> int:
    rows = conn.execute(
        """SELECT date FROM food_logs WHERE user_id = ? AND date <= ?
           UNION SELECT date FROM workout_sessions WHERE user_id = ? AND status = 'done' AND date <= ?
           UNION SELECT date FROM body_logs WHERE user_id = ? AND date <= ?
           UNION SELECT date FROM daily_logs WHERE user_id = ? AND date <= ?
               AND (steps IS NOT NULL OR water_ml IS NOT NULL OR sleep_hours IS NOT NULL OR creatine = 1)""",
        (uid, day, uid, day, uid, day, uid, day),
    ).fetchall()
    dates = {r["date"] for r in rows}
    d = Date.fromisoformat(day)
    if d.isoformat() not in dates:
        d -= timedelta(days=1)  # allow today to still be in progress
    streak = 0
    while d.isoformat() in dates:
        streak += 1
        d -= timedelta(days=1)
    return streak


@router.get("/today")
def today(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    day_d = Date.fromisoformat(day)
    uid = user["id"]
    with get_db() as conn:
        profile = get_profile(conn, uid)
        data = coach_material(conn, uid, day)
        ctx = data["ctx"]
        est = ctx["estimate"]
        readiness = ctx["readiness"]
        # Today's nutrition totals
        rows = conn.execute(
            "SELECT meal, COUNT(*) AS items, SUM(kcal) AS kcal, SUM(protein) AS protein, SUM(carbs) AS carbs, SUM(fat) AS fat, SUM(fiber) AS fiber FROM food_logs WHERE user_id = ? AND date = ? GROUP BY meal",
            (uid, day),
        ).fetchall()
        totals = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}
        meals_logged = []
        for r in rows:
            meals_logged.append(r["meal"])
            for k in totals:
                totals[k] += float(r[k] or 0)
        totals = {k: round(v, 1) for k, v in totals.items()}
        daily = conn.execute("SELECT * FROM daily_logs WHERE user_id = ? AND date = ?", (uid, day)).fetchone()
        daily = dict(daily) if daily else {}
        # Training
        days = _enriched_plan(conn, uid, readiness["readiness"], day=day)
        weekday = day_d.weekday()
        today_plan = next((d for d in days if d["weekday"] == weekday), None)
        active = conn.execute(
            "SELECT id, name, plan_day_id, started_at FROM workout_sessions WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
            (uid,),
        ).fetchone()
        done_today = conn.execute(
            "SELECT COUNT(*) AS c, COALESCE(SUM(duration_min),0) AS m FROM workout_sessions WHERE user_id = ? AND status='done' AND date = ?",
            (uid, day),
        ).fetchone()
        # next training day if today is rest
        next_day = None
        if today_plan and today_plan.get("rest"):
            for offset in range(1, 8):
                wd = (weekday + offset) % 7
                nd = next((d for d in days if d["weekday"] == wd and not d.get("rest")), None)
                if nd:
                    next_day = {
                        "weekday": nd["weekday"],
                        "name": nd["name"],
                        "focus": nd["focus"],
                        "days_away": offset,
                        "exercise_count": len(nd["exercises"]),
                    }
                    break
        # Body
        latest_w = analytics.latest_weight(conn, uid, day)
        trend_w = est["trend_weight_kg"]
        tdee = est.get("adaptive_tdee")
        fc = None
        if trend_w is not None and tdee is not None:
            intake = profile["target_calories"] or (ctx["recommendation"] or {}).get("calories") or max(1200.0, tdee - 400)
            fc = forecast_weight(
                trend_w, ctx["body"].get("bodyfat_pct"), tdee, est["tdee_sd"] or 250,
                intake, profile["protein_target_g"] or 160,
                weeks=12, training_days=ctx["target_sessions"],
            )
        start_w = profile.get("start_weight_kg") or latest_w or trend_w
        goal_w = profile.get("goal_weight_kg") or trend_w
        progress_pct = None
        if start_w is not None and goal_w is not None and trend_w is not None and abs(start_w - goal_w) > 0.1:
            progress_pct = round(max(0.0, min(1.25, (start_w - trend_w) / (start_w - goal_w))) * 100, 1)
        # week metrics
        week_start = (day_d - timedelta(days=6)).isoformat()
        water_avg = analytics.daily_metric_avg(conn, uid, "water_ml", 7, day)
        nut = ctx["nutrition"]
        return {
            "date": day,
            "weekday": weekday,
            "profile": {
                "name": profile["name"], "email": user["email"], "goal_weight_kg": goal_w,
                "start_weight_kg": start_w, "onboarding_done": bool(profile["onboarding_done"]),
                "height_cm": profile["height_cm"], "training_days": profile["training_days"],
            },
            "targets": {
                "calories": profile["target_calories"], "protein": profile["protein_target_g"],
                "carbs": profile["carb_target_g"], "fat": profile["fat_target_g"],
                "fiber": profile["fiber_target_g"], "water_ml": profile["water_target_ml"],
                "steps": profile["steps_target"], "sleep_h": profile["sleep_target_h"],
            },
            "nutrition": {
                "totals": totals, "meals_logged": meals_logged,
                "protein_avg_7d": nut["averages"]["protein"] if nut["days_logged"] else None,
                "calories_avg_7d": nut["averages"]["kcal"] if nut["days_logged"] else None,
                "days_logged_7d": nut["days_logged"],
            },
            "daily": {
                "water_ml": float(daily.get("water_ml") or 0),
                "steps": daily.get("steps"),
                "sleep_hours": daily.get("sleep_hours"),
                "creatine": int(daily.get("creatine") or 0),
                "soreness": daily.get("soreness"),
                "energy": daily.get("energy"),
            },
            "readiness": readiness,
            "training": {
                "today": today_plan,
                "active_session": dict(active) if active else None,
                "done_today": int(done_today["c"] or 0),
                "duration_today": float(done_today["m"] or 0),
                "next_day": next_day,
                "sessions_7d": ctx["sessions_last_7d"],
                "target_sessions": ctx["target_sessions"],
            },
            "body": {
                "latest_weight_kg": latest_w,
                "trend_weight_kg": trend_w,
                "latest_date": next((s["date"] for s in reversed(est["series"]) if s["weight"] is not None), None),
                "bodyfat_pct": ctx["body"]["bodyfat_pct"],
                "lean_mass_kg": ctx["body"]["lean_mass_kg"],
                "goal_progress_pct": progress_pct,
                "rate_kg_wk": est["rate_kg_wk"],
                "forecast_end_kg": fc["end"]["weight"] if fc else None,
                "forecast_end_low": fc["end"]["low"] if fc else None,
                "forecast_end_high": fc["end"]["high"] if fc else None,
                "forecast_end_bf": fc["end"]["bf_pct"] if fc else None,
                "bodyfat_range": ctx["body"].get("bodyfat_range"),
                "bodyfat_method_label": ctx["body"].get("method_label"),
                "adaptive_tdee": est["adaptive_tdee"],
                "tdee_ci": est["tdee_ci"],
                "confidence": est["confidence"],
                "recommendation": ctx["recommendation"],
                "series": [
                    {"date": s["date"], "weight": s["weight"], "trend": s["trend_weight"]}
                    for s in est["series"][-30:]
                ],
            },
            "habits": {
                "streak_days": _logging_streak(conn, uid, day),
                "sleep_avg_7d": ctx["sleep_avg"],
                "steps_avg_7d": ctx["steps_avg"],
                "water_avg_7d": water_avg,
            },
            "insights": data["insights"][:3],
            "momentum": analytics.momentum(conn, uid, day),
            "program": (lambda p: {"name": p["name"], "week": p["week"], "phase": p["phase"]["label"], "is_deload": p["is_deload"]} if p else None)(program_status(conn, uid, day)),
            "scorecard": {
                k: v for k, v in analytics.weekly_scorecard(conn, uid, day).items()
                if k in ("score", "max", "zone", "zone_label", "advice", "grace", "life_mode")
            },
        }
