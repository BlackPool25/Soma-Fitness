"""Daily check-ins (sleep, soreness, steps, water, creatine) and readiness."""
from __future__ import annotations

import math

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from ..db import get_db
from ..security import current_user
from ..services import analytics
from .helpers import parse_date
from .helpers import today_iso

router = APIRouter(prefix="/api", tags=["daily"])

DAILY_FIELDS = {
    "steps": int,
    "water_ml": float,
    "sleep_hours": float,
    "sleep_quality": int,
    "soreness": int,
    "energy": int,
    "mood": int,
    "stress": int,
    "creatine": int,
    "notes": str,
}
SCALE_FIELDS = {"sleep_quality", "soreness", "energy", "mood", "stress"}


class DailyPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    steps: int | None = None
    water_ml: float | None = None
    sleep_hours: float | None = None
    sleep_quality: int | None = None
    soreness: int | None = None
    energy: int | None = None
    mood: int | None = None
    stress: int | None = None
    creatine: int | None = None
    notes: str | None = None


class WaterPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    delta_ml: float


def _get_day(conn, uid: int, day: str) -> dict:
    row = conn.execute("SELECT * FROM daily_logs WHERE user_id = ? AND date = ?", (uid, day)).fetchone()
    base = {
        "date": day, "steps": None, "water_ml": None, "sleep_hours": None,
        "sleep_quality": None, "soreness": None, "energy": None, "mood": None,
        "stress": None, "creatine": 0, "notes": None,
    }
    if row:
        base.update(dict(row))
    return base


@router.get("/daily/{day}")
def get_daily(day: str, user: dict = Depends(current_user)) -> dict:
    day = parse_date(day)
    with get_db() as conn:
        return _get_day(conn, user["id"], day)


@router.put("/daily/{day}")
def put_daily(day: str, payload: DailyPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(day)
    data = payload.model_dump(exclude_unset=True)
    updates: dict = {}
    for k, v in data.items():
        if v is None:
            updates[k] = 0 if k == "creatine" else None  # explicit null clears the field
            continue
        if k in SCALE_FIELDS and not (1 <= int(v) <= 5):
            raise HTTPException(status_code=400, detail=f"{k} must be between 1 and 5")
        if isinstance(v, float) and not math.isfinite(v):
            raise HTTPException(status_code=400, detail=f"{k} must be a finite number")
        if k == "steps" and not (0 <= int(v) <= 200000):
            raise HTTPException(status_code=400, detail="steps must be between 0 and 200000")
        if k == "water_ml" and not (0 <= float(v) <= 20000):
            raise HTTPException(status_code=400, detail="water_ml must be between 0 and 20000")
        if k == "sleep_hours" and not (0 <= float(v) <= 24):
            raise HTTPException(status_code=400, detail="sleep_hours must be between 0 and 24")
        if k == "creatine" and int(v) not in (0, 1):
            raise HTTPException(status_code=400, detail="creatine must be 0 or 1")
        updates[k] = v
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO daily_logs(user_id, date) VALUES (?, ?)", (user["id"], day))
        if updates:
            cols = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE daily_logs SET {cols} WHERE user_id = ? AND date = ?", (*updates.values(), user["id"], day))
        return _get_day(conn, user["id"], day)


@router.post("/daily/{day}/water")
def add_water(day: str, payload: WaterPayload, user: dict = Depends(current_user)) -> dict:
    if not math.isfinite(payload.delta_ml) or abs(payload.delta_ml) > 5000:
        raise HTTPException(status_code=400, detail="Water delta out of range")
    day = parse_date(day)
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO daily_logs(user_id, date, water_ml) VALUES (?, ?, 0)", (user["id"], day))
        conn.execute(
            "UPDATE daily_logs SET water_ml = MAX(0, COALESCE(water_ml, 0) + ?) WHERE user_id = ? AND date = ?",
            (payload.delta_ml, user["id"], day),
        )
        return _get_day(conn, user["id"], day)


@router.get("/readiness")
def get_readiness(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date)
    with get_db() as conn:
        return analytics.readiness_for(conn, user["id"], day)


@router.get("/daily/{day}/history")
def metrics_history(day: str, user: dict = Depends(current_user)) -> dict:
    """Trailing 14-day averages for the check-in metrics."""
    day = parse_date(day)
    with get_db() as conn:
        out = {}
        for col in ("steps", "sleep_hours", "water_ml", "soreness", "energy"):
            out[col] = analytics.daily_metric_avg(conn, user["id"], col, 14, day)
        return {"date": day, "averages_14d": out}
