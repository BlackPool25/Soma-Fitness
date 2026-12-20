"""Cardio logging (incline walks, runs, cycling), steps and race predictions."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ..db import get_db
from ..ml.running import cardio_calories, default_run_speed, format_time, running_predictions
from ..security import current_user
from ..services import analytics
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api/cardio", tags=["cardio"])

CARDIO_TYPES = {"incline_walk", "walk", "run", "cycle", "elliptical", "sports", "stairs", "other"}


class CardioPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: str | None = None
    type: str = "incline_walk"
    duration_min: float = Field(gt=0, le=600)
    distance_km: float | None = Field(default=None, ge=0, le=500)
    incline_pct: float | None = Field(default=None, ge=0, le=40)
    speed_kmh: float | None = Field(default=None, ge=0, le=60)
    calories: float | None = Field(default=None, ge=0, le=10000)
    avg_hr: float | None = Field(default=None, ge=30, le=240)
    notes: str = ""


@router.get("/logs")
def logs(days: int = 90, user: dict = Depends(current_user)) -> dict:
    days = max(1, min(3650, days))
    start = (date.fromisoformat(today_iso()) - timedelta(days=days - 1)).isoformat()
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM cardio_logs WHERE user_id = ? AND date >= ? ORDER BY date DESC, id DESC",
            (user["id"], start),
        ).fetchall()
    return {"logs": [dict(r) for r in rows]}


@router.post("/logs")
def add_log(payload: CardioPayload, user: dict = Depends(current_user)) -> dict:
    if payload.type not in CARDIO_TYPES:
        raise HTTPException(status_code=400, detail="Unknown cardio type")
    day = parse_date(payload.date or today_iso())
    with get_db() as conn:
        profile = get_profile(conn, user["id"])
        weight = analytics.latest_weight(conn, user["id"]) or profile.get("start_weight_kg")
        calories = payload.calories
        if calories is None and weight:
            speed = payload.speed_kmh or default_run_speed(payload.distance_km, payload.duration_min)
            if speed is None and payload.type == "incline_walk":
                speed = 6.0  # Life Fitness 9 incline / 6 speed default
            elif speed is None and payload.type == "walk":
                speed = 4.2
            if speed is None and payload.type == "run":
                speed = 8.5
            calories = cardio_calories(payload.type, payload.duration_min, weight, speed, payload.incline_pct)
        cur = conn.execute(
            """INSERT INTO cardio_logs(user_id, date, type, duration_min, distance_km, incline_pct, speed_kmh, calories, avg_hr, notes)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (user["id"], day, payload.type, payload.duration_min, payload.distance_km, payload.incline_pct,
             payload.speed_kmh, round(float(calories), 1) if calories is not None else None, payload.avg_hr, payload.notes[:500]),
        )
        row = conn.execute("SELECT * FROM cardio_logs WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"log": dict(row)}


@router.delete("/logs/{log_id}")
def delete_log(log_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM cardio_logs WHERE id = ? AND user_id = ?", (log_id, user["id"]))
    return {"ok": True}


def _best_run(rows: list[dict]) -> dict | None:
    best = None
    best_vdot = -1.0
    for r in rows:
        if r["type"] != "run" or not r["distance_km"] or not r["duration_min"] or r["distance_km"] < 1.0:
            continue
        pred = running_predictions(r["distance_km"], r["duration_min"])
        if pred["vdot"] and pred["vdot"] > best_vdot:
            best_vdot = pred["vdot"]
            best = {**r, "predictions": pred}
    return best


@router.get("/stats")
def stats(days: int = 90, end: str | None = None, user: dict = Depends(current_user)) -> dict:
    days = max(1, min(365, days))
    end_day = parse_date(end or today_iso())
    end_d = date.fromisoformat(end_day)
    start = (end_d - timedelta(days=days - 1)).isoformat()
    with get_db() as conn:
        uid = user["id"]
        rows = conn.execute(
            "SELECT * FROM cardio_logs WHERE user_id = ? AND date BETWEEN ? AND ? ORDER BY date ASC, id ASC",
            (uid, start, end_day),
        ).fetchall()
        all_runs = conn.execute(
            "SELECT * FROM cardio_logs WHERE user_id = ? AND type = 'run' AND date <= ? ORDER BY date DESC LIMIT 60",
            (uid, end_day),
        ).fetchall()
        daily = conn.execute(
            "SELECT date, steps FROM daily_logs WHERE user_id = ? AND date BETWEEN ? AND ? ORDER BY date ASC",
            (uid, start, end_day),
        ).fetchall()
        rows14 = conn.execute(
            "SELECT * FROM cardio_logs WHERE user_id = ? AND date BETWEEN ? AND ? ORDER BY date ASC, id ASC",
            (uid, (end_d - timedelta(days=13)).isoformat(), end_day),
        ).fetchall()
    logs = [dict(r) for r in rows]
    by_type: dict[str, dict[str, float]] = {}
    for r in logs:
        t = by_type.setdefault(r["type"], {"sessions": 0, "duration_min": 0.0, "distance_km": 0.0, "calories": 0.0})
        t["sessions"] += 1
        t["duration_min"] += float(r["duration_min"] or 0)
        t["distance_km"] += float(r["distance_km"] or 0)
        t["calories"] += float(r["calories"] or 0)
    totals = {
        "sessions": len(logs),
        "duration_min": round(sum(float(r["duration_min"] or 0) for r in logs), 1),
        "distance_km": round(sum(float(r["distance_km"] or 0) for r in logs), 2),
        "calories": round(sum(float(r["calories"] or 0) for r in logs), 1),
    }
    # week to date
    monday = end_d - timedelta(days=end_d.weekday())
    week_logs = [r for r in logs if r["date"] >= monday.isoformat()]
    week_totals = {
        "sessions": len(week_logs),
        "duration_min": round(sum(float(r["duration_min"] or 0) for r in week_logs), 1),
        "distance_km": round(sum(float(r["distance_km"] or 0) for r in week_logs), 2),
        "calories": round(sum(float(r["calories"] or 0) for r in week_logs), 1),
    }
    steps_series = [{"date": r["date"], "steps": r["steps"]} for r in daily]
    step_vals = [r["steps"] for r in daily if r["steps"] is not None]
    steps_avg = round(sum(step_vals) / len(step_vals)) if step_vals else 0
    # weekly totals for chart
    weeks: dict[str, dict[str, float]] = {}
    for r in logs:
        d = date.fromisoformat(r["date"])
        wk = (d - timedelta(days=d.weekday())).isoformat()
        b = weeks.setdefault(wk, {"week": wk, "duration_min": 0.0, "calories": 0.0, "distance_km": 0.0})
        b["duration_min"] += float(r["duration_min"] or 0)
        b["calories"] += float(r["calories"] or 0)
        b["distance_km"] += float(r["distance_km"] or 0)
    logs14 = [dict(r) for r in rows14]
    minutes_14d = round(sum(float(r["duration_min"] or 0) for r in logs14), 1)
    sessions_14d = len(logs14)
    start7 = (end_d - timedelta(days=6)).isoformat()
    minutes_7d = round(sum(float(r["duration_min"] or 0) for r in logs14 if r["date"] >= start7), 1)
    if minutes_7d > 0:
        target_min = round(min(minutes_7d * 1.1, minutes_7d + 60.0, 600.0), 1)
        suggestion_text = (
            f"Last 14 days: {sessions_14d} sessions, {minutes_14d:g} min. "
            f"Last 7 days: {minutes_7d:g} min — aim for ~{target_min:g} min this week (+10%, capped)."
        )
    else:
        target_min = 120.0
        suggestion_text = (
            f"Last 14 days: {sessions_14d} sessions, {minutes_14d:g} min. "
            "No cardio in the last 7 days — start with the blueprint default of ~120 min/week (e.g. 2–3 incline walks)."
        )
    suggestion = {
        "text": suggestion_text,
        "target_min_week": target_min,
        "target_minutes_week": target_min,
        "minutes_last_7d": minutes_7d,
        "minutes_last_14d": minutes_14d,
        "sessions_last_14d": sessions_14d,
    }
    vdot_trend = []
    for r in logs:
        if r["type"] != "run" or not r["distance_km"] or not r["duration_min"] or float(r["distance_km"]) < 1.0:
            continue
        pred = running_predictions(float(r["distance_km"]), float(r["duration_min"]))
        if pred.get("vdot") is not None:
            vdot_trend.append({"date": r["date"], "vdot": pred["vdot"]})
    best_run = _best_run([dict(r) for r in all_runs])
    return {
        "days": days,
        "end": end_day,
        "totals": totals,
        "week": week_totals,
        "by_type": by_type,
        "logs": logs,
        "steps_avg": steps_avg,
        "steps_series": steps_series,
        "weekly": sorted(weeks.values(), key=lambda x: x["week"]),
        "best_run": best_run,
        "predictions": best_run["predictions"] if best_run else None,
        "suggestion": suggestion,
        "vdot_trend": vdot_trend,
    }


@router.get("/running-predictions")
def predictions(distance_km: float | None = None, time_min: float | None = None, user: dict = Depends(current_user)) -> dict:
    if distance_km and time_min and distance_km > 0 and time_min > 0:
        return {"predictions": running_predictions(distance_km, time_min)}
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM cardio_logs WHERE user_id = ? AND type = 'run' ORDER BY date DESC LIMIT 60", (user["id"],)
        ).fetchall()
    best = _best_run([dict(r) for r in rows])
    if not best:
        return {"predictions": None}
    return {"predictions": best["predictions"], "source_log": {k: best[k] for k in ("id", "date", "distance_km", "duration_min")}}
