"""Cross-domain analytics helpers shared by dashboard, insights, body and AI routers."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from ..ml.readiness import acwr, readiness_score
from ..ml.tdee import date_grid, formula_tdee, kalman_energy_balance, recommended_intake
from .life_mode import active_life_mode
from ..routers import helpers as h
from ..routers.helpers import parse_date


def _d(s: str | None) -> date:
    return date.fromisoformat(s) if s else date.fromisoformat(h.today_iso())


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


def latest_weight(conn: Any, uid: int, end: str | None = None) -> float | None:
    if end:
        row = conn.execute(
            "SELECT weight_kg FROM body_logs WHERE user_id = ? AND weight_kg IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
            (uid, end),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT weight_kg FROM body_logs WHERE user_id = ? AND weight_kg IS NOT NULL ORDER BY date DESC LIMIT 1",
            (uid,),
        ).fetchone()
    return float(row["weight_kg"]) if row else None


def protein_hit(value: Any, target: Any) -> bool:
    """A protein day counts only at ~100% of target (no 95% rounding loophole)."""
    try:
        t = float(target or 0)
        return t > 0 and float(value or 0) >= t * 0.995
    except (TypeError, ValueError):
        return False


def estimator(conn: Any, uid: int, end: str | None = None, lookback_days: int = 120) -> dict[str, Any]:
    profile = h.get_profile(conn, uid)
    end_day = end or h.today_iso()
    series = build_daily_series(conn, uid, end=end_day, lookback_days=lookback_days)
    w = latest_weight(conn, uid, end_day) or profile.get("start_weight_kg")
    prior = formula_tdee(w, profile["height_cm"], profile["age"], profile["sex"], profile["activity_level"]) if w else None
    est = kalman_energy_balance(
        [s["date"] for s in series],
        [s["weight"] for s in series],
        [s["intake"] for s in series],
        prior_tdee=prior or 0.0,
        fallback_weight=w,
    )
    est["prior_tdee"] = round(prior, 0) if prior is not None else None
    est["has_weight"] = w is not None
    # Auto-apply calibrated targets so downstream consumers stop using stale calories.
    try:
        if est.get("confidence") == "calibrated" and est.get("adaptive_tdee"):
            rec = recommended_intake(
                est["adaptive_tdee"], profile.get("goal_rate_kg_wk"),
                est.get("prior_tdee"), est.get("confidence"),
            )
            rec_cal = rec.get("calories")
            stored_cal = float(profile.get("target_calories") or 0)
            if rec_cal is not None and abs(float(rec_cal) - stored_cal) >= 10:
                lw = est.get("trend_weight_kg") or est.get("latest_weight_kg") or w
                if lw:
                    lw_f = float(lw)
                    prot = round(min(175.0, max(140.0, 1.8 * lw_f)))
                    fat = round(min(80.0, max(50.0, 0.75 * lw_f)))
                    carbs = round(max(120.0, (float(rec_cal) - prot * 4 - fat * 9) / 4.0))
                    conn.execute(
                        "UPDATE profiles SET target_calories=?, protein_target_g=?, fat_target_g=?, carb_target_g=? WHERE user_id=?",
                        (float(rec_cal), prot, fat, carbs, uid),
                    )
                    profile["target_calories"] = float(rec_cal)
                    profile["protein_target_g"] = prot
                    profile["fat_target_g"] = fat
                    profile["carb_target_g"] = carbs
    except Exception:
        pass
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
    protein_hit_days = sum(1 for r in food_rows if protein_hit(r["protein"], profile["protein_target_g"]))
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
         "detail": f"{protein_hit_days}/7 days at ≥100% protein ({logged_days} logged)"},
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
    daily_any = conn.execute(
        """SELECT COUNT(*) AS c FROM daily_logs WHERE user_id=? AND date BETWEEN ? AND ?
           AND (steps IS NOT NULL OR water_ml IS NOT NULL OR sleep_hours IS NOT NULL OR creatine = 1)""",
        (uid, start7, end),
    ).fetchone()["c"]
    empty_state = sessions == 0 and logged_days == 0 and sleep_avg is None and steps_avg is None and weight_days <= 1 and daily_any == 0
    if empty_state:
        score = 0
        for c in comps:
            c["score"] = 0
    label = "Start today" if empty_state else ("Locked in" if score >= 80 else "Building" if score >= 60 else "Drifting" if score >= 40 else "Reset week")
    life_mode = active_life_mode(conn, uid, day)
    if life_mode and label in ("Drifting", "Reset week"):
        label = "Life mode"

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
        {"key": "protein", "label": f"Hit protein target ({round(float(profile['protein_target_g'] or 0))} g)", "done": protein_hit(today_food["protein"], profile["protein_target_g"]), "xp": 20},
        {"key": "calories", "label": "Stay inside calorie budget", "done": bool(cal_target and cal_target * 0.8 <= float(today_food["kcal"] or 0) <= cal_target * 1.05), "xp": 15},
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
        "empty": empty_state,
        "components": comps,
        "missions": missions,
        "xp_earned": earned,
        "xp_total": sum(m["xp"] for m in missions),
        "life_mode": life_mode,
    }


def weekly_scorecard(conn: Any, uid: int, day: str | None = None) -> dict[str, Any]:
    """Seven-metric progress dashboard + weekly scorecard out of 30.

    Score: sessions (5) + protein days (6) + sleep 7h+ nights (5) + 8k step
    days (6) + food-log days (4) + at least one rep/weight PR (4) = 30.
    Zones: 24-30 green (keep going), 18-23 amber (fix lowest), <18 simplify.
    """
    from ..ml.strength import e1rm as _e1rm, safe_rir as _safe_rir

    profile = h.get_profile(conn, uid)
    end = date.fromisoformat(day) if day else date.fromisoformat(h.today_iso())
    start = end - timedelta(days=6)
    prev_start = start - timedelta(days=7)
    prev_end = start - timedelta(days=1)
    s7, e7 = start.isoformat(), end.isoformat()
    ps7, pe7 = prev_start.isoformat(), prev_end.isoformat()
    cal_target = float(profile.get("target_calories") or 0)
    prot_target = float(profile.get("protein_target_g") or 0)
    prot_floor = prot_target * 0.995 if prot_target else 0.0

    # Training sessions + strength sets
    sessions = conn.execute(
        "SELECT COUNT(*) AS c FROM workout_sessions WHERE user_id=? AND status='done' AND date BETWEEN ? AND ?",
        (uid, s7, e7),
    ).fetchone()["c"]
    target_days = max(1, len(profile.get("training_days") or []))
    training_pts = round(5 * min(1.0, int(sessions) / target_days))

    # Food days
    food_rows = conn.execute(
        """SELECT date, SUM(kcal) AS kcal, SUM(protein) AS protein FROM food_logs
           WHERE user_id=? AND date BETWEEN ? AND ? GROUP BY date""",
        (uid, s7, e7),
    ).fetchall()
    logged_days = len(food_rows)
    protein_days = sum(1 for r in food_rows if prot_target and float(r["protein"] or 0) >= prot_floor)
    protein_pts = min(6, protein_days)
    log_pts = min(4, (logged_days * 2) // 3)

    # Sleep & steps days
    dl_rows = conn.execute(
        "SELECT date, sleep_hours, steps, energy FROM daily_logs WHERE user_id=? AND date BETWEEN ? AND ?",
        (uid, s7, e7),
    ).fetchall()
    sleep_days = sum(1 for r in dl_rows if r["sleep_hours"] is not None and float(r["sleep_hours"]) >= 7.0)
    sleep_pts = min(5, sleep_days)
    step_days = sum(1 for r in dl_rows if r["steps"] is not None and int(r["steps"]) >= 8000)
    steps_pts = min(6, step_days)

    # PR detection: best e1RM in window vs any prior finished session
    rows = conn.execute(
        """SELECT ws.session_id, ws.exercise_id, ws.weight_kg, ws.reps, ws.rir, ws.is_warmup,
                  s.date, e.name AS exercise_name, e.load_type
           FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
           JOIN exercises e ON e.id = ws.exercise_id
           WHERE s.user_id = ? AND s.status = 'done' AND s.date <= ?
           ORDER BY s.date ASC, ws.id ASC""",
        (uid, e7),
    ).fetchall()
    win_best: dict[int, float] = {}
    first_win: dict[int, float] = {}
    prior_best: dict[int, float] = {}
    names: dict[int, str] = {}
    sets_in_window = 0
    for r in rows:
        if r["is_warmup"]:
            continue
        if (r["load_type"] or "machine") in ("assisted", "bodyweight"):
            if r["date"] >= s7:
                sets_in_window += 1
            continue
        val = _e1rm(r["weight_kg"], r["reps"], _safe_rir(r["rir"]))
        ex_id = int(r["exercise_id"])
        names[ex_id] = r["exercise_name"]
        if r["date"] >= s7:
            sets_in_window += 1
            if ex_id not in first_win:
                first_win[ex_id] = val
            if val > win_best.get(ex_id, 0.0):
                win_best[ex_id] = val
        else:
            if val > prior_best.get(ex_id, 0.0):
                prior_best[ex_id] = val
    pr_names = [
        names[ex] for ex, val in win_best.items()
        if ex in prior_best and val > prior_best[ex] + 0.25
    ]
    if not pr_names and not prior_best:
        # First week: no baseline yet, so improvement vs first-in-week session counts.
        pr_names = [
            names[ex] for ex, val in win_best.items()
            if val > 0 and ex in first_win and val > first_win[ex] + 0.25
        ]
    has_pr = bool(pr_names)
    pr_pts = 4 if has_pr else 0
    total = training_pts + protein_pts + sleep_pts + steps_pts + log_pts + pr_pts
    empty_week = (sessions == 0 and logged_days == 0 and len(dl_rows) == 0 and sets_in_window == 0)
    if empty_week:
        zone, zone_label, advice = "empty", "No data yet", "Log sessions, food, sleep, steps and a daily check-in for 7 days to unlock your weekly scorecard."
    elif total >= 24:
        zone, zone_label, advice = "green", "Green · keep going", "24–30 · Green: keep going, change nothing."
    elif total >= 18:
        zone, zone_label, advice = "amber", "Amber · fix the lowest", "18–23 · Amber: fix the lowest category next week."
    else:
        zone, zone_label, advice = "red", "Red · simplify", "Under 18 · Simplify: drop to 4 sessions and 8k steps until back on track — don't quit."

    life_mode = active_life_mode(conn, uid, e7)
    if life_mode and life_mode.get("mode") != "normal":
        advice = f"{life_mode['label']} active — scores are informational. Protect the minimum (protein, steps, sleep) and resume when you can; no guilt."
    breakdown = [
        {"key": "training", "label": "Training sessions", "points": training_pts, "max": 5,
         "detail": f"{sessions}/{target_days} sessions completed in the last 7 days"},
        {"key": "protein", "label": "Protein days", "points": protein_pts, "max": 6,
         "detail": f"{protein_days}/7 days at ≥{round(prot_floor)} g protein"},
        {"key": "sleep", "label": "Sleep 7h+", "points": sleep_pts, "max": 5,
         "detail": f"{sleep_days}/7 nights at 7 h or more"},
        {"key": "steps", "label": "8k+ steps", "points": steps_pts, "max": 6,
         "detail": f"{step_days}/7 days at 8,000+ steps"},
        {"key": "food_log", "label": "Food log complete", "points": log_pts, "max": 4,
         "detail": f"{logged_days}/7 days logged"},
        {"key": "pr", "label": "Rep / weight PR", "points": pr_pts, "max": 4,
         "detail": ("PR: " + ", ".join(pr_names[:3])) if has_pr else "Beat last week by +1 rep or smallest load jump"},
    ]

    # --- seven progress metrics ---
    def _avg_weight(a: str, b: str) -> float | None:
        r = conn.execute(
            "SELECT AVG(weight_kg) AS a, COUNT(weight_kg) AS c FROM body_logs WHERE user_id=? AND weight_kg IS NOT NULL AND date BETWEEN ? AND ?",
            (uid, a, b),
        ).fetchone()
        return round(float(r["a"]), 2) if r and r["c"] else None

    w_cur = _avg_weight(s7, e7)
    w_prev = _avg_weight(ps7, pe7)

    def _latest(col: str) -> tuple[float | None, str | None]:
        if col not in ("waist_cm", "arm_cm"):
            return None, None
        r = conn.execute(
            f"SELECT {col} AS v, date FROM body_logs WHERE user_id=? AND {col} IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
            (uid, e7),
        ).fetchone()
        return (float(r["v"]), r["date"]) if r else (None, None)

    def _first(col: str) -> tuple[float | None, str | None]:
        r = conn.execute(
            f"SELECT {col} AS v, date FROM body_logs WHERE user_id=? AND {col} IS NOT NULL AND date <= ? ORDER BY date ASC LIMIT 1",
            (uid, e7),
        ).fetchone()
        return (float(r["v"]), r["date"]) if r else (None, None)

    waist, waist_date = _latest("waist_cm")
    waist_first, _ = _first("waist_cm")
    waist_delta = round(waist - waist_first, 1) if waist is not None and waist_first is not None else None
    arm, arm_date = _latest("arm_cm")
    arm_first, _ = _first("arm_cm")
    arm_delta = round(arm - arm_first, 1) if arm is not None and arm_first is not None else None
    photo_row = conn.execute(
        "SELECT date FROM photos WHERE user_id=? AND date <= ? ORDER BY date DESC LIMIT 1", (uid, e7)
    ).fetchone()
    photo_count = conn.execute("SELECT COUNT(*) AS c FROM photos WHERE user_id=? AND date <= ?", (uid, e7)).fetchone()["c"]
    photo_recent = conn.execute(
        "SELECT COUNT(*) AS c FROM photos WHERE user_id=? AND date BETWEEN ? AND ?", (uid, (end - timedelta(days=30)).isoformat(), e7)
    ).fetchone()["c"]
    e_cur = conn.execute(
        "SELECT AVG(energy) AS a, COUNT(energy) AS c FROM daily_logs WHERE user_id=? AND date BETWEEN ? AND ?", (uid, s7, e7)
    ).fetchone()
    e_prev = conn.execute(
        "SELECT AVG(energy) AS a, COUNT(energy) AS c FROM daily_logs WHERE user_id=? AND date BETWEEN ? AND ?", (uid, ps7, pe7)
    ).fetchone()
    energy_now = round(float(e_cur["a"]), 1) if e_cur and e_cur["c"] else None
    energy_prev = round(float(e_prev["a"]), 1) if e_prev and e_prev["c"] else None

    seven = [
        {"key": "strength", "label": "Strength log", "value": f"{sets_in_window} sets · {len(pr_names)} PR(s)",
         "detail": "Every set logged; beat last week by +1 rep or smallest load jump. This is the No. 1 metric.",
         "status": "good" if has_pr else ("info" if sets_in_window else "warn")},
        {"key": "weight7", "label": "7-day weight average",
         "value": f"{w_cur:.2f} kg" if w_cur is not None else "Not enough weigh-ins",
         "detail": (f"vs {w_prev:.2f} kg previous week ({round(w_cur - w_prev, 2):+.2f} kg)" if w_cur is not None and w_prev is not None else "Weigh each morning after toilet, before food; compare weekly averages only."),
         "status": "good" if w_cur is not None and w_prev is not None and -0.8 <= (w_cur - w_prev) <= -0.15 else ("info" if w_cur is not None else "warn")},
        {"key": "waist", "label": "Waist at navel",
         "value": (f"{waist:.1f} cm" + (f" ({waist_delta:+.1f} cm)" if waist_delta is not None else "")) if waist is not None else "Measure tomorrow",
         "detail": "Every 2 weeks, same time, relaxed. 12-week target: −5 to −7 cm.",
         "status": "good" if waist_delta is not None and waist_delta <= -0.5 else ("info" if waist is not None else "warn")},
        {"key": "photos", "label": "Progress photos",
         "value": f"{photo_count} total · {photo_recent} in 30 days" if photo_count else "None yet",
         "detail": (f"Latest {photo_row['date']} · same light, same pose (front relaxed + side), every 2 weeks; compare month-to-month only." if photo_row else "Every 2 weeks: same light, same pose (front relaxed + side)."),
         "status": "good" if photo_recent else ("info" if photo_count else "warn")},
        {"key": "arm", "label": "Flexed arm tape",
         "value": (f"{arm:.1f} cm" + (f" ({arm_delta:+.1f} cm)" if arm_delta is not None else "")) if arm is not None else "Measure at baseline",
         "detail": "Every 4 weeks, same side, mid-biceps peak flex. +0.5 to +1.5 cm across the block is a win.",
         "status": "good" if arm_delta is not None and arm_delta >= 0.4 else ("info" if arm is not None else "warn")},
        {"key": "gym_feel", "label": "Gym feel",
         "value": (f"Energy {energy_now}/5" + (f" ({energy_now - energy_prev:+.1f} vs last week)" if energy_prev is not None else "")) if energy_now is not None else "Log check-ins",
         "detail": "Shorter rests, stronger pumps, lighter-feeling weights, mood clears after sessions.",
         "status": "good" if energy_now is not None and energy_now >= 4 else ("info" if energy_now is not None else "warn")},
        {"key": "habit_score", "label": "Weekly habit score", "value": f"{total}/30 · {zone_label}",
         "detail": advice.replace("Green: ", "").replace("Amber: ", "").replace("Simplify: ", ""),
         "status": "info" if zone == "empty" else ("good" if zone == "green" else ("warn" if zone == "amber" else "bad"))},
    ]

    return {
        "start": s7,
        "end": e7,
        "score": total,
        "max": 30,
        "zone": zone,
        "zone_label": zone_label,
        "advice": advice,
        "grace": bool(life_mode and life_mode.get("mode") != "normal"),
        "life_mode": life_mode,
        "breakdown": breakdown,
        "seven_metrics": seven,
        "calorie_target": round(cal_target) if cal_target else None,
        "protein_target": round(prot_target) if prot_target else None,
    }


def readiness_for(conn: Any, uid: int, day: str | None = None) -> dict[str, Any]:
    day = parse_date(day)
    d = date.fromisoformat(day)
    loads = training_loads(conn, uid, d)
    ac = acwr(loads, d)
    row = conn.execute(
        """SELECT sleep_hours, sleep_quality, soreness, energy, mood, stress FROM daily_logs
           WHERE user_id = ? AND date = ?""",
        (uid, day),
    ).fetchone()
    row_d = dict(row) if row else {}
    has = bool(row and any(row_d.get(k) is not None for k in ("sleep_hours", "sleep_quality", "soreness", "energy", "mood")))
    complete = bool(row and all(row_d.get(k) is not None for k in ("sleep_hours", "sleep_quality", "soreness", "energy", "mood")))
    try:
        sleep_target = float((h.get_profile(conn, uid) or {}).get("sleep_target_h") or 7.5)
    except Exception:
        sleep_target = 7.5
    r = readiness_score(
        row_d.get("sleep_hours"),
        row_d.get("sleep_quality"),
        row_d.get("soreness"),
        row_d.get("energy"),
        row_d.get("mood"),
        ac["ratio"] if ac["zone"] != "none" else None,
        has,
        complete=complete,
        stress=row_d.get("stress"),
        sleep_target_h=sleep_target,
    )
    return {"date": day, "readiness": r, "acwr": ac, "has_checkin": has}
