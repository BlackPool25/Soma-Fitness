"""Cross-domain analytics helpers shared by dashboard, insights, body and AI routers."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..ml.readiness import acwr, readiness_score
from ..ml.tdee import date_grid, formula_tdee, kalman_energy_balance
from ..routers import helpers as h
from ..routers.helpers import parse_date


def _d(s: str | None) -> date:
    return date.fromisoformat(s) if s else date.today()


def build_daily_series(conn: Any, uid: int, end: str | None = None, lookback_days: int = 120) -> list[dict[str, Any]]:
    end_d = _d(end)
    start_limit = end_d - timedelta(days=lookback_days - 1)
    first_food = conn.execute(
        "SELECT MIN(date) AS d FROM food_logs WHERE user_id = ? AND date <= ?", (uid, end_d.isoformat())
    ).fetchone()["d"]
    first_weight = conn.execute(
        "SELECT MIN(date) AS d FROM body_logs WHERE user_id = ? AND date <= ? AND weight_kg IS NOT NULL",
        (uid, end_d.isoformat()),
    ).fetchone()["d"]
    candidates = [date.fromisoformat(x) for x in (first_food, first_weight) if x]
    start_d = max(min(candidates), start_limit) if candidates else (end_d - timedelta(days=29))
    if start_d > end_d:
        start_d = end_d - timedelta(days=29)
    dates = date_grid(start_d, end_d)

    food_rows = conn.execute(
        """SELECT date, SUM(kcal) AS kcal, SUM(protein) AS protein, SUM(carbs) AS carbs,
                  SUM(fat) AS fat, SUM(fiber) AS fiber
           FROM food_logs WHERE user_id = ? AND date BETWEEN ? AND ? GROUP BY date""",
        (uid, dates[0], dates[-1]),
    ).fetchall()
    food = {r["date"]: dict(r) for r in food_rows}
    weight_rows = conn.execute(
        """SELECT date, weight_kg, waist_cm, neck_cm, hip_cm FROM body_logs
           WHERE user_id = ? AND date BETWEEN ? AND ?""",
        (uid, dates[0], dates[-1]),
    ).fetchall()
    body = {r["date"]: dict(r) for r in weight_rows}
    daily_rows = conn.execute(
        """SELECT date, steps, water_ml, sleep_hours, sleep_quality, soreness, energy, mood, stress, creatine
           FROM daily_logs WHERE user_id = ? AND date BETWEEN ? AND ?""",
        (uid, dates[0], dates[-1]),
    ).fetchall()
    daily = {r["date"]: dict(r) for r in daily_rows}

    out: list[dict[str, Any]] = []
    for ds in dates:
        f = food.get(ds, {})
        b = body.get(ds, {})
        dl = daily.get(ds, {})
        out.append(
            {
                "date": ds,
                "intake": round(f["kcal"], 1) if f.get("kcal") else None,
                "protein": round(f["protein"], 1) if f.get("protein") else None,
                "carbs": round(f["carbs"], 1) if f.get("carbs") else None,
                "fat": round(f["fat"], 1) if f.get("fat") else None,
                "fiber": round(f["fiber"], 1) if f.get("fiber") else None,
                "weight": b.get("weight_kg"),
                "waist": b.get("waist_cm"),
                "neck": b.get("neck_cm"),
                "hip": b.get("hip_cm"),
                "steps": dl.get("steps"),
                "water_ml": dl.get("water_ml"),
                "sleep_hours": dl.get("sleep_hours"),
                "sleep_quality": dl.get("sleep_quality"),
                "soreness": dl.get("soreness"),
                "energy": dl.get("energy"),
                "mood": dl.get("mood"),
                "stress": dl.get("stress"),
                "creatine": dl.get("creatine"),
            }
        )
    return out


def latest_weight(conn: Any, uid: int) -> float | None:
    row = conn.execute(
        "SELECT weight_kg FROM body_logs WHERE user_id = ? AND weight_kg IS NOT NULL ORDER BY date DESC LIMIT 1",
        (uid,),
    ).fetchone()
    return float(row["weight_kg"]) if row else None


def estimator(conn: Any, uid: int, end: str | None = None, lookback_days: int = 120) -> dict[str, Any]:
    profile = h.get_profile(conn, uid)
    series = build_daily_series(conn, uid, end=end, lookback_days=lookback_days)
    w = latest_weight(conn, uid) or profile.get("start_weight_kg") or 80.0
    prior = formula_tdee(w, profile["height_cm"], profile["age"], profile["sex"], profile["activity_level"])
    est = kalman_energy_balance(
        [s["date"] for s in series],
        [s["weight"] for s in series],
        [s["intake"] for s in series],
        prior_tdee=prior,
        fallback_weight=w,
    )
    est["prior_tdee"] = round(prior, 0)
    return {"estimate": est, "profile": profile, "series": series, "weight_used": w}


def nutrition_averages(conn: Any, uid: int, days: int = 7, end: str | None = None) -> dict[str, Any]:
    end_d = _d(end)
    start = (end_d - timedelta(days=days - 1)).isoformat()
    rows = conn.execute(
        """SELECT date, COUNT(*) AS entries, SUM(kcal) AS kcal, SUM(protein) AS protein,
                  SUM(carbs) AS carbs, SUM(fat) AS fat, SUM(fiber) AS fiber
           FROM food_logs WHERE user_id = ? AND date BETWEEN ? AND ? GROUP BY date""",
        (uid, start, end_d.isoformat()),
    ).fetchall()
    days_logged = len(rows)
    sums = {"kcal": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}
    for r in rows:
        for k in sums:
            sums[k] += float(r[k] or 0.0)
    avgs = {k: (round(v / days_logged, 1) if days_logged else 0.0) for k, v in sums.items()}
    water_rows = conn.execute(
        "SELECT AVG(water_ml) AS w FROM daily_logs WHERE user_id = ? AND date BETWEEN ? AND ? AND water_ml IS NOT NULL",
        (uid, start, end_d.isoformat()),
    ).fetchone()
    return {
        "days": days,
        "days_logged": days_logged,
        "averages": avgs,
        "water_avg_ml": round(water_rows["w"], 0) if water_rows and water_rows["w"] else 0,
        "sessions_logged": {r["date"]: r["entries"] for r in rows},
    }


def daily_metric_avg(conn: Any, uid: int, column: str, days: int = 7, end: str | None = None) -> float | None:
    if column not in {"steps", "sleep_hours", "water_ml", "sleep_quality", "soreness", "energy", "mood", "stress"}:
        raise ValueError(column)
    end_d = _d(end)
    start = (end_d - timedelta(days=days - 1)).isoformat()
    row = conn.execute(
        f"SELECT AVG({column}) AS a, COUNT({column}) AS c FROM daily_logs WHERE user_id = ? AND date BETWEEN ? AND ?",
        (uid, start, end_d.isoformat()),
    ).fetchone()
    return round(float(row["a"]), 2) if row and row["a"] is not None else None


def training_loads(conn: Any, uid: int, as_of: date) -> list[tuple[str, float]]:
    loads: list[tuple[str, float]] = []
    start = (as_of - timedelta(days=28)).isoformat()
    sessions = conn.execute(
        """SELECT date, duration_min, session_rpe FROM workout_sessions
           WHERE user_id = ? AND status = 'done' AND date BETWEEN ? AND ?""",
        (uid, start, as_of.isoformat()),
    ).fetchall()
    for s in sessions:
        loads.append((s["date"], float(s["duration_min"] or 60) * float(s["session_rpe"] or 7)))
    cardio = conn.execute(
        "SELECT date, duration_min, avg_hr FROM cardio_logs WHERE user_id = ? AND date BETWEEN ? AND ?",
        (uid, start, as_of.isoformat()),
    ).fetchall()
    for c in cardio:
        loads.append((c["date"], float(c["duration_min"] or 20) * 6.0))
    return loads


def momentum(conn: Any, uid: int, day: str) -> dict[str, Any]:
    """Adherence/consistency score (0-100) + daily missions with XP.

    This is the score to chase: it rewards the behaviours that drive recomposition
    (training, protein, calorie budget, sleep, steps, weigh-ins), not scale luck.
    """
    profile = h.get_profile(conn, uid)
    d = date.fromisoformat(day)
    start7 = (d - timedelta(days=6)).isoformat()
    end = day
    target_sessions = max(1, len(profile.get("training_days") or []))
    sessions = conn.execute(
        "SELECT COUNT(*) AS c FROM workout_sessions WHERE user_id=? AND status='done' AND date BETWEEN ? AND ?",
        (uid, start7, end),
    ).fetchone()["c"]
    food_rows = conn.execute(
        """SELECT date, SUM(kcal) AS kcal, SUM(protein) AS protein FROM food_logs
           WHERE user_id=? AND date BETWEEN ? AND ? GROUP BY date""",
        (uid, start7, end),
    ).fetchall()
    protein_hit_days = sum(1 for r in food_rows if (profile["protein_target_g"] or 0) and float(r["protein"] or 0) >= 0.95 * float(profile["protein_target_g"]))
    cal_target = float(profile["target_calories"] or 0)
    cal_hit_days = sum(1 for r in food_rows if cal_target and abs(float(r["kcal"] or 0) - cal_target) <= 0.10 * cal_target)
    logged_days = len(food_rows)
    weight_days = conn.execute(
        "SELECT COUNT(*) AS c FROM body_logs WHERE user_id=? AND weight_kg IS NOT NULL AND date BETWEEN ? AND ?",
        (uid, start7, end),
    ).fetchone()["c"]
    sleep_avg = daily_metric_avg(conn, uid, "sleep_hours", 7, end)
    steps_avg = daily_metric_avg(conn, uid, "steps", 7, end)
    sleep_target = float(profile["sleep_target_h"] or 7.5)
    steps_target = float(profile["steps_target"] or 9000)

    def pct(v: float | None) -> float:
        return round(max(0.0, min(100.0, v))) if v is not None else 0.0

    comps = [
        {"key": "training", "label": "Training", "weight": 25, "score": pct(min(1.0, sessions / target_sessions) * 100),
         "detail": f"{sessions}/{target_sessions} sessions in 7 days"},
        {"key": "protein", "label": "Protein", "weight": 25, "score": pct(protein_hit_days / 7.0 * 100),
         "detail": f"{protein_hit_days}/7 days at ≥95% protein ({logged_days} logged)"},
        {"key": "calories", "label": "Calorie budget", "weight": 15, "score": pct(cal_hit_days / 7.0 * 100),
         "detail": f"{cal_hit_days}/7 days within ±10% of {round(cal_target)} kcal"},
        {"key": "sleep", "label": "Sleep", "weight": 15, "score": pct((sleep_avg / sleep_target * 100) if sleep_avg is not None else 0),
         "detail": f"{round(sleep_avg, 1) if sleep_avg is not None else '—'} h avg vs {sleep_target} h target"},
        {"key": "steps", "label": "Steps", "weight": 10, "score": pct((steps_avg / steps_target * 100) if steps_avg is not None else 0),
         "detail": f"{round(steps_avg) if steps_avg is not None else '—'} avg vs {round(steps_target)} target"},
        {"key": "weigh_ins", "label": "Weigh-ins", "weight": 10, "score": pct(min(1.0, weight_days / 5.0) * 100),
         "detail": f"{weight_days}/7 mornings logged"},
    ]
    score = round(sum(c["weight"] * c["score"] for c in comps) / sum(c["weight"] for c in comps))
    label = "Locked in" if score >= 80 else "Building" if score >= 60 else "Drifting" if score >= 40 else "Reset week"

    # --- today's missions ---
    today_food = conn.execute(
        "SELECT COALESCE(SUM(kcal),0) AS kcal, COALESCE(SUM(protein),0) AS protein FROM food_logs WHERE user_id=? AND date=?",
        (uid, day),
    ).fetchone()
    daily = conn.execute("SELECT * FROM daily_logs WHERE user_id=? AND date=?", (uid, day)).fetchone()
    daily_d = dict(daily) if daily else {}
    plan_row = conn.execute(
        "SELECT id, name, rest FROM plan_days WHERE user_id=? AND weekday=?", (uid, d.weekday())
    ).fetchone()
    done_today = conn.execute(
        "SELECT COUNT(*) AS c FROM workout_sessions WHERE user_id=? AND status='done' AND date=?", (uid, day)
    ).fetchone()["c"]
    weight_today = conn.execute(
        "SELECT 1 FROM body_logs WHERE user_id=? AND date=? AND weight_kg IS NOT NULL", (uid, day)
    ).fetchone() is not None
    checkin_done = any(daily_d.get(k) is not None for k in ("sleep_hours", "sleep_quality", "soreness", "energy", "mood"))
    is_rest = bool(plan_row and plan_row["rest"])
    steps_today = daily_d.get("steps")
    workout_label = "Rest day: hit 8k steps" if is_rest else "Complete today's workout"
    workout_done = (steps_today or 0) >= 8000 if is_rest else done_today > 0
    missions = [
        {"key": "workout", "label": workout_label, "done": bool(workout_done), "xp": 10},
        {"key": "protein", "label": f"Hit protein target ({round(float(profile['protein_target_g'] or 0))} g)", "done": float(today_food["protein"] or 0) >= 0.95 * float(profile["protein_target_g"] or 0), "xp": 20},
        {"key": "calories", "label": "Stay inside calorie budget", "done": 0 < float(today_food["kcal"] or 0) <= cal_target * 1.05 if cal_target else False, "xp": 15},
        {"key": "water", "label": f"Drink {round(float(profile['water_target_ml'] or 3000) / 1000, 1)} L water", "done": float(daily_d.get("water_ml") or 0) >= 0.9 * float(profile["water_target_ml"] or 3000), "xp": 10},
        {"key": "steps", "label": f"Reach {round(float(profile['steps_target'] or 9000))} steps", "done": (steps_today or 0) >= 0.9 * float(profile["steps_target"] or 9000), "xp": 10},
        {"key": "sleep", "label": "Sleep 7+ hours", "done": float(daily_d.get("sleep_hours") or 0) >= 7.0, "xp": 10},
        {"key": "weigh_in", "label": "Log morning weight", "done": weight_today, "xp": 10},
        {"key": "creatine", "label": "Creatine 3–5 g", "done": bool(daily_d.get("creatine")), "xp": 10},
        {"key": "checkin", "label": "Daily check-in", "done": checkin_done, "xp": 5},
    ]
    earned = sum(m["xp"] for m in missions if m["done"])
    return {
        "score": score,
        "label": label,
        "components": comps,
        "missions": missions,
        "xp_earned": earned,
        "xp_total": sum(m["xp"] for m in missions),
    }


def readiness_for(conn: Any, uid: int, day: str | None = None) -> dict[str, Any]:
    day = parse_date(day)
    d = date.fromisoformat(day)
    loads = training_loads(conn, uid, d)
    ac = acwr(loads, d)
    row = conn.execute(
        """SELECT sleep_hours, sleep_quality, soreness, energy, mood FROM daily_logs
           WHERE user_id = ? AND date = ?""",
        (uid, day),
    ).fetchone()
    has = bool(row and any(row[k] is not None for k in ("sleep_hours", "sleep_quality", "soreness", "energy", "mood")))
    r = readiness_score(
        row["sleep_hours"] if row else None,
        row["sleep_quality"] if row else None,
        row["soreness"] if row else None,
        row["energy"] if row else None,
        row["mood"] if row else None,
        ac["ratio"],
        has,
    )
    return {"date": day, "readiness": r, "acwr": ac, "has_checkin": has}
