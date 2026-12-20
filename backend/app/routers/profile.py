"""Profile, onboarding baseline and data export."""
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from ..db import get_db
from ..ml.tdee import formula_tdee, mifflin_st_jeor, recommended_intake
from ..security import current_user
from ..services.seed import seed_user
from ..services import transfer
from .helpers import get_profile, today_iso

router = APIRouter(prefix="/api/profile", tags=["profile"])


class BaselineItem(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    exercise_id: int | None = None
    exercise_name: str | None = None
    weight_kg: float
    reps: int = 8
    rir: float = 2


class OnboardingPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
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
        w = weight_row["weight_kg"] if weight_row else p.get("start_weight_kg")
        if w is None:
            formula = {"tdee": None, "bmr": None, "recommended_calories": None, "weight_used": None}
        else:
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
    if "training_days" in payload:
        td = payload["training_days"]
        if not isinstance(td, list) or any(isinstance(x, bool) or not isinstance(x, int) or not (0 <= x <= 6) for x in td):
            raise HTTPException(status_code=400, detail="training_days must be a list of weekday ints 0-6")
        deduped = list(dict.fromkeys(td))
        updates["training_days"] = json.dumps(deduped)
    if not updates:
        raise HTTPException(status_code=400, detail="No editable fields provided")
    # numeric sanitation
    for k in ("age", "height_cm", "goal_weight_kg", "goal_rate_kg_wk", "target_calories",
              "protein_target_g", "fat_target_g", "carb_target_g", "fiber_target_g",
              "water_target_ml", "steps_target", "sleep_target_h"):
        if k in updates and updates[k] is not None:
            try:
                val = float(updates[k])
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail=f"{k} must be a number")
            import math
            if not math.isfinite(val):
                raise HTTPException(status_code=400, detail=f"{k} must be a finite number")
            updates[k] = val
    _RANGES = {
        "age": (10, 100), "height_cm": (100, 250), "goal_weight_kg": (30, 350),
        "goal_rate_kg_wk": (-1.0, 1.0), "sleep_target_h": (0, 24),
    }
    _MIN_ONLY = {"target_calories": 800, "protein_target_g": 0, "fat_target_g": 0,
                 "carb_target_g": 0, "fiber_target_g": 0, "water_target_ml": 0, "steps_target": 0}
    for k, (lo, hi) in _RANGES.items():
        if k in updates and updates[k] is not None and not (lo <= float(updates[k]) <= hi):
            raise HTTPException(status_code=400, detail=f"{k} must be between {lo:g} and {hi:g}")
    for k, lo in _MIN_ONLY.items():
        if k in updates and updates[k] is not None and float(updates[k]) < lo:
            raise HTTPException(status_code=400, detail=f"{k} must be >= {lo:g}")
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
        weight = payload.weight_kg or p.get("start_weight_kg")
        if not weight or weight <= 0:
            raise HTTPException(status_code=400, detail="Enter your current body weight to build your plan.")
        if not (100 <= payload.height_cm <= 250) or not (10 <= payload.age <= 100):
            raise HTTPException(status_code=400, detail="Height or age out of range.")
        if not (30 <= weight <= 350) or not (30 <= payload.goal_weight_kg <= 350):
            raise HTTPException(status_code=400, detail="Weight out of range.")
        if not (-1.0 <= payload.goal_rate_kg_wk <= 1.0):
            raise HTTPException(status_code=400, detail="Pace must be between -1 and 1 kg/week.")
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
def export_data(format: str = "json", user: dict = Depends(current_user)):
    """Download every user-owned record. Use `?format=zip` to include progress photos."""
    with get_db() as conn:
        if format == "zip":
            blob = transfer.export_zip(conn, user["id"])
            return Response(
                blob, media_type="application/zip",
                headers={"Content-Disposition": 'attachment; filename="soma-export.zip"'},
            )
        data = transfer.export_rows(conn, user["id"])
    data["user"] = {"email": user["email"]}
    return data


@router.post("/import")
async def import_data(file: UploadFile = File(...), user: dict = Depends(current_user)) -> dict:
    """Restore a Soma JSON or ZIP export into the signed-in account (replaces its data)."""
    raw = await file.read(80 * 1024 * 1024 + 1)
    if len(raw) > 80 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Import file too large (max 80 MB).")
    payload, uploads = transfer.read_import_file(file.filename or "", raw)
    payload["_uid"] = user["id"]
    return transfer.import_payload(payload, uploads)
