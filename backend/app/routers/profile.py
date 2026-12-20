"""Profile, onboarding baseline and data export."""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_db
from ..ml.tdee import formula_tdee, mifflin_st_jeor, recommended_intake
from ..security import current_user
from ..services.seed import seed_user
from .helpers import get_profile, today_iso

router = APIRouter(prefix="/api/profile", tags=["profile"])


class BaselineItem(BaseModel):
    exercise_id: int | None = None
    exercise_name: str | None = None
    weight_kg: float
    reps: int = 8
    rir: float = 2


class OnboardingPayload(BaseModel):
    name: str = ""
    sex: str = "male"
    age: int = 25
    height_cm: float = 175.0
    weight_kg: float | None = None
    waist_cm: float | None = None
    neck_cm: float | None = None
    hip_cm: float | None = None
    goal_weight_kg: float = 75
    goal_rate_kg_wk: float = 0.5
    activity_level: str = "moderate"
    target_calories: float | None = None
    protein_target_g: float | None = None
    fat_target_g: float | None = None
    carb_target_g: float | None = None
    bedtime: str = "22:45"
    wake_time: str = "06:00"
    steps_target: int = 9000
    training_days: list[int] | None = None
    baselines: list[BaselineItem] = []


PROFILE_FIELDS = {
    "name", "sex", "age", "height_cm", "goal_weight_kg", "goal_rate_kg_wk", "activity_level",
    "target_calories", "protein_target_g", "fat_target_g", "carb_target_g", "fiber_target_g",
    "water_target_ml", "steps_target", "sleep_target_h", "bedtime", "wake_time", "timezone",
}


@router.get("")
def read_profile(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        p = get_profile(conn, user["id"])
        weight_row = conn.execute(
            "SELECT weight_kg FROM body_logs WHERE user_id = ? AND weight_kg IS NOT NULL ORDER BY date DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
        w = weight_row["weight_kg"] if weight_row else (p.get("start_weight_kg") or 80.0)
        prior = formula_tdee(w, p["height_cm"], p["age"], p["sex"], p["activity_level"])
        rec = recommended_intake(prior, p["goal_rate_kg_wk"], prior, "calibrating")
        formula = {
            "tdee": round(prior, 0),
            "bmr": round(mifflin_st_jeor(w, p["height_cm"], p["age"], p["sex"]), 0),
            "recommended_calories": rec["calories"],
            "weight_used": w,
        }
    return {"profile": p, "formula": formula}


@router.put("")
def update_profile(payload: dict[str, Any], user: dict = Depends(current_user)) -> dict:
    updates = {k: v for k, v in payload.items() if k in PROFILE_FIELDS}
    if "training_days" in payload and isinstance(payload["training_days"], list):
        updates["training_days"] = json.dumps(payload["training_days"])
    if not updates:
        raise HTTPException(status_code=400, detail="No editable fields provided")
    # numeric sanitation
    for k in ("age", "height_cm", "goal_weight_kg", "goal_rate_kg_wk", "target_calories",
              "protein_target_g", "fat_target_g", "carb_target_g", "fiber_target_g",
              "water_target_ml", "steps_target", "sleep_target_h"):
        if k in updates and updates[k] is not None:
            try:
                updates[k] = float(updates[k])
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail=f"{k} must be a number")
    with get_db() as conn:
        cols = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE profiles SET {cols} WHERE user_id = ?", (*updates.values(), user["id"]))
        p = get_profile(conn, user["id"])
    return {"profile": p}


@router.post("/onboarding")
def onboarding(payload: OnboardingPayload, user: dict = Depends(current_user)) -> dict:
    uid = user["id"]
    with get_db() as conn:
        seed_user(conn, uid)
        p = get_profile(conn, uid)
        weight = payload.weight_kg or p.get("start_weight_kg") or 80.0
        tdee = formula_tdee(weight, payload.height_cm, payload.age, payload.sex, payload.activity_level)
        rec = recommended_intake(tdee, payload.goal_rate_kg_wk, tdee, "calibrating")
        cal = payload.target_calories or rec["calories"]
        protein = payload.protein_target_g or round(max(140.0, min(175.0, 1.8 * weight)))
        fat = payload.fat_target_g or round(max(50.0, min(80.0, 0.75 * weight)))
        carbs = payload.carb_target_g
        if not carbs:
            carbs = round(max(120.0, (cal - protein * 4 - fat * 9) / 4.0))
        training_days = payload.training_days if payload.training_days is not None else [0, 1, 3, 4, 5]
        conn.execute(
            """UPDATE profiles SET name=?, sex=?, age=?, height_cm=?, start_weight_kg=?, goal_weight_kg=?,
               goal_rate_kg_wk=?, activity_level=?, target_calories=?, protein_target_g=?, fat_target_g=?,
               carb_target_g=?, bedtime=?, wake_time=?, steps_target=?, training_days=?, onboarding_done=1
               WHERE user_id=?""",
            (payload.name, payload.sex, payload.age, payload.height_cm, weight, payload.goal_weight_kg,
             payload.goal_rate_kg_wk, payload.activity_level, cal, protein, fat, carbs, payload.bedtime,
             payload.wake_time, payload.steps_target, json.dumps(training_days), uid),
        )
        today = today_iso()
        existing = conn.execute("SELECT id FROM body_logs WHERE user_id=? AND date=?", (uid, today)).fetchone()
        if existing:
            conn.execute(
                """UPDATE body_logs SET weight_kg=COALESCE(?, weight_kg), waist_cm=COALESCE(?, waist_cm),
                   neck_cm=COALESCE(?, neck_cm), hip_cm=COALESCE(?, hip_cm) WHERE id=?""",
                (payload.weight_kg, payload.waist_cm, payload.neck_cm, payload.hip_cm, existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO body_logs(user_id, date, weight_kg, waist_cm, neck_cm, hip_cm) VALUES (?,?,?,?,?,?)",
                (uid, today, payload.weight_kg, payload.waist_cm, payload.neck_cm, payload.hip_cm),
            )
        conn.execute("INSERT OR IGNORE INTO daily_logs(user_id, date) VALUES (?, ?)", (uid, today))
        for b in payload.baselines:
            if not b.weight_kg or b.weight_kg <= 0:
                continue
            ex_id = b.exercise_id
            if not ex_id and b.exercise_name:
                row = conn.execute(
                    "SELECT id FROM exercises WHERE name = ? COLLATE NOCASE", (b.exercise_name,)
                ).fetchone()
                ex_id = row["id"] if row else None
            if ex_id:
                conn.execute(
                    """INSERT INTO lift_baselines(user_id, exercise_id, weight_kg, reps, rir)
                       VALUES (?, ?, ?, ?, ?)
                       ON CONFLICT(user_id, exercise_id) DO UPDATE SET
                       weight_kg=excluded.weight_kg, reps=excluded.reps, rir=excluded.rir""",
                    (uid, ex_id, b.weight_kg, b.reps, b.rir),
                )
        p = get_profile(conn, uid)
    return {"profile": p, "targets": {"calories": cal, "protein": protein, "fat": fat, "carbs": carbs}}


@router.get("/export")
def export_data(user: dict = Depends(current_user)) -> dict:
    uid = user["id"]
    tables = ["profiles", "foods", "food_logs", "recipes", "body_logs", "daily_logs", "cardio_logs",
              "photos", "plan_days", "plan_exercises", "lift_baselines", "workout_sessions", "workout_sets",
              "reminders", "push_subscriptions"]
    out: dict[str, Any] = {"exported_at": today_iso(), "user": user}
    with get_db() as conn:
        for t in tables:
            if t == "profiles":
                rows = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (uid,)).fetchall()
            elif t == "plan_exercises":
                rows = conn.execute(
                    """SELECT pe.* FROM plan_exercises pe JOIN plan_days pd ON pd.id=pe.plan_day_id
                       WHERE pd.user_id=?""", (uid,)).fetchall()
            elif t == "workout_sets":
                rows = conn.execute(
                    """SELECT ws.* FROM workout_sets ws JOIN workout_sessions s ON s.id=ws.session_id
                       WHERE s.user_id=?""", (uid,)).fetchall()
            elif t == "foods":
                rows = conn.execute("SELECT * FROM foods WHERE user_id = ? OR source = 'seed'", (uid,)).fetchall()
            else:
                rows = conn.execute(f"SELECT * FROM {t} WHERE user_id = ?", (uid,)).fetchall()
            out[t] = [dict(r) for r in rows]
    return out
