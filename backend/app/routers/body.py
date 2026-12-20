"""Body weight, tape measurements, progress photos and body forecasts."""
from __future__ import annotations

import math
import secrets
from datetime import date, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict

from .. import config
from ..db import get_db
from ..ml.bodycomp import body_composition
from ..ml.tdee import forecast_weight, recommended_intake
from ..security import current_user
from ..services import analytics
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api/body", tags=["body"])

MEASURES = ("weight_kg", "waist_cm", "neck_cm", "chest_cm", "arm_cm", "forearm_cm", "thigh_cm", "calf_cm", "hip_cm")


class BodyLogPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: str | None = None
    weight_kg: float | None = None
    waist_cm: float | None = None
    neck_cm: float | None = None
    chest_cm: float | None = None
    arm_cm: float | None = None
    forearm_cm: float | None = None
    thigh_cm: float | None = None
    calf_cm: float | None = None
    hip_cm: float | None = None
    notes: str | None = None


@router.get("/logs")
def logs(days: int = 365, user: dict = Depends(current_user)) -> dict:
    days = max(1, min(3650, days))
    start = (date.fromisoformat(today_iso()) - timedelta(days=days)).isoformat()
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM body_logs WHERE user_id = ? AND date >= ? ORDER BY date ASC",
            (user["id"], start),
        ).fetchall()
    return {"logs": [dict(r) for r in rows]}


@router.post("/logs")
def upsert_log(payload: BodyLogPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(payload.date or today_iso())
    data = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if k != "date" and v is not None}
    if not data:
        raise HTTPException(status_code=400, detail="Add at least one measurement or note")
    for k in MEASURES:
        if k in data:
            try:
                val = float(data[k])
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail=f"{k} must be a number")
            if not math.isfinite(val) or val <= 0 or val > 400:
                raise HTTPException(status_code=400, detail=f"{k} out of range")
            data[k] = val
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM body_logs WHERE user_id = ? AND date = ?", (user["id"], day)).fetchone()
        if existing:
            cols = ", ".join(f"{k} = ?" for k in data)
            conn.execute(f"UPDATE body_logs SET {cols} WHERE user_id = ? AND date = ?", (*data.values(), user["id"], day))
        else:
            cols = ["user_id", "date", *data.keys()]
            qs = ", ".join("?" for _ in cols)
            conn.execute(f"INSERT INTO body_logs({', '.join(cols)}) VALUES ({qs})", (user["id"], day, *data.values()))
        row = conn.execute("SELECT * FROM body_logs WHERE user_id = ? AND date = ?", (user["id"], day)).fetchone()
    return {"log": dict(row)}


@router.delete("/logs/{log_id}")
def delete_log(log_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM body_logs WHERE id = ? AND user_id = ?", (log_id, user["id"]))
    return {"ok": True}


def _latest_measure(conn, uid: int, col: str, end: str | None = None) -> tuple[float | None, str | None]:
    if end:
        row = conn.execute(
            f"SELECT date, {col} FROM body_logs WHERE user_id = ? AND {col} IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
            (uid, end),
        ).fetchone()
    else:
        row = conn.execute(
            f"SELECT date, {col} FROM body_logs WHERE user_id = ? AND {col} IS NOT NULL ORDER BY date DESC LIMIT 1",
            (uid,),
        ).fetchone()
    return (float(row[col]), row["date"]) if row else (None, None)


def _analysis(conn, uid: int, end_day: str) -> dict:
    profile = get_profile(conn, uid)
    est = analytics.estimator(conn, uid, end=end_day)
    estimate = est["estimate"]
    trend_w = estimate["trend_weight_kg"]
    latest_w = analytics.latest_weight(conn, uid, end_day) or trend_w
    waist, _ = _latest_measure(conn, uid, "waist_cm", end_day)
    neck, _ = _latest_measure(conn, uid, "neck_cm", end_day)
    hip, _ = _latest_measure(conn, uid, "hip_cm", end_day)
    comp = body_composition(latest_w, profile["height_cm"], waist, neck, hip, profile["sex"], profile["age"])
    bf = comp.get("bodyfat_pct")
    start_w = profile.get("start_weight_kg") or latest_w
    goal_w = profile.get("goal_weight_kg") or latest_w
    progress_pct = None
    if start_w and goal_w and trend_w is not None and abs(start_w - goal_w) > 0.1:
        progress_pct = round(max(0.0, min(1.2, (start_w - trend_w) / (start_w - goal_w))) * 100, 1)
    training_days = len(profile.get("training_days") or [])
    forecast = None
    if trend_w is not None and estimate.get("adaptive_tdee") is not None:
        forecast = forecast_weight(
            start_weight_kg=trend_w,
            bodyfat_pct=bf,
            tdee=estimate["adaptive_tdee"],
            tdee_sd=estimate["tdee_sd"] or 250,
            intake_kcal=profile["target_calories"] or max(1200.0, estimate["adaptive_tdee"] - 400),
            protein_g=profile["protein_target_g"] or 160,
            weeks=12,
            training_days=training_days,
        )
    # measurement latest values + deltas vs first log
    latest_measures: dict[str, float | None] = {}
    first_measures: dict[str, float | None] = {}
    for col in MEASURES:
        val, _ = _latest_measure(conn, uid, col, end_day)
        latest_measures[col] = val
        first = conn.execute(
            f"SELECT {col} AS v FROM body_logs WHERE user_id = ? AND {col} IS NOT NULL AND date <= ? ORDER BY date ASC LIMIT 1",
            (uid, end_day),
        ).fetchone()
        first_measures[col] = float(first["v"]) if first else None

    waist_by_day = {
        r["date"]: float(r["waist_cm"])
        for r in conn.execute(
            "SELECT date, waist_cm FROM body_logs WHERE user_id = ? AND waist_cm IS NOT NULL AND date <= ?",
            (uid, end_day),
        ).fetchall()
    }
    rows = [r for r in estimate["series"] if r["date"] >= (date.fromisoformat(end_day) - timedelta(days=119)).isoformat()]
    series = [
        {
            "date": r["date"],
            "weight": r["weight"],
            "trend": r["trend_weight"],
            "tdee": r["tdee"],
            "waist": waist_by_day.get(r["date"]),
        }
        for r in rows
    ]
    waist_series = [
        {"date": r["date"], "waist_cm": r["waist"]} for r in est["series"] if r["waist"] is not None
    ]
    rec = recommended_intake(
        estimate["adaptive_tdee"], profile["goal_rate_kg_wk"], estimate["prior_tdee"], estimate["confidence"]
    )
    return {
        "date": end_day,
        "latest": {
            "weight_kg": latest_w,
            "trend_weight_kg": trend_w,
            "bodyfat_pct": bf,
            "bodyfat_range": comp.get("bodyfat_range"),
            "bodyfat_method": comp.get("method_label"),
            "lean_mass_kg": comp.get("lean_mass_kg"),
            "fat_mass_kg": comp.get("fat_mass_kg"),
            "bmi": comp.get("bmi"),
            "ffmi": comp.get("ffmi"),
            "category": comp.get("category"),
            "waist_cm": waist,
            "neck_cm": neck,
        },
        "bodycomp": comp,
        "start_weight_kg": start_w,
        "goal_weight_kg": goal_w,
        "goal_progress_pct": progress_pct,
        "estimate": estimate,
        "recommendation": rec,
        "forecast": forecast,
        "series": series,
        "waist_series": waist_series,
        "measurements": {"latest": latest_measures, "first": first_measures},
        "training_days": training_days,
    }


@router.get("/analysis")
def analysis(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    end_day = parse_date(date or today_iso())
    with get_db() as conn:
        return _analysis(conn, user["id"], end_day)


@router.get("/forecast")
def scenario_forecast(
    weeks: int = 12,
    calories: float | None = None,
    protein_g: float | None = None,
    date: str | None = None,
    user: dict = Depends(current_user),
) -> dict:
    end_day = parse_date(date or today_iso())
    with get_db() as conn:
        profile = get_profile(conn, user["id"])
        est = analytics.estimator(conn, user["id"], end=end_day)["estimate"]
        latest_w = analytics.latest_weight(conn, user["id"], end_day)
        trend_w = est["trend_weight_kg"]
        waist, _ = _latest_measure(conn, user["id"], "waist_cm", end_day)
        neck, _ = _latest_measure(conn, user["id"], "neck_cm", end_day)
        hip, _ = _latest_measure(conn, user["id"], "hip_cm", end_day)
        comp = body_composition(latest_w or trend_w, profile["height_cm"], waist, neck, hip, profile["sex"], profile["age"])
        tdee = est.get("adaptive_tdee")
        intake = calories if calories is not None else (profile["target_calories"] or ((tdee - 400) if tdee is not None else 2000))
        protein = protein_g if protein_g is not None else (profile["protein_target_g"] or 160)
        fc = None
        if trend_w is not None and tdee is not None:
            fc = forecast_weight(
                trend_w, comp.get("bodyfat_pct"), tdee, est["tdee_sd"] or 250,
                intake, protein, weeks=weeks, training_days=len(profile.get("training_days") or []),
            )
        # calorie recommendation to hit goal, plus forecast at recommended rate
        rec = recommended_intake(est["adaptive_tdee"], profile["goal_rate_kg_wk"], est["prior_tdee"], est["confidence"])
        return {"forecast": fc, "recommendation": rec, "tdee": est["adaptive_tdee"], "trend_weight": trend_w}


# ---------- photos ----------
@router.get("/photos")
def list_photos(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM photos WHERE user_id = ? ORDER BY date DESC, id DESC", (user["id"],)).fetchall()
    return {"photos": [{**dict(r), "url": f"/uploads/{r['filename']}"} for r in rows]}


@router.post("/photos")
async def upload_photo(
    file: UploadFile = File(...),
    date: str = Form(None),
    angle: str = Form("front"),
    notes: str = Form(""),
    user: dict = Depends(current_user),
) -> dict:
    data = await file.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Photo too large (max 8 MB)")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    ctype = (file.content_type or "").lower()
    allowed = {"image/jpeg": ".jpg", "image/jpg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    if ctype not in allowed:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG or WebP images are allowed. The app compresses camera photos automatically.")
    ext = allowed[ctype]
    if data[:3] == b"\xff\xd8\xff":
        sniffed = ".jpg"
    elif data[:8] == b"\x89PNG\r\n\x1a\n" or data[:2] == b"\x89\x50":
        sniffed = ".png"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        sniffed = ".webp"
    else:
        sniffed = None
    if sniffed is None or sniffed != ext:
        raise HTTPException(status_code=415, detail="File content does not match its image type.")
    filename = f"{user['id']}_{secrets.token_hex(8)}{ext}"
    config.ensure_dirs()
    (config.UPLOAD_DIR / filename).write_bytes(data)
    day = parse_date(date or today_iso())
    angle = angle if angle in {"front", "side", "back", "other"} else "other"
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO photos(user_id, date, angle, filename, notes) VALUES (?,?,?,?,?)",
            (user["id"], day, angle, filename, notes[:500]),
        )
        row = conn.execute("SELECT * FROM photos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"photo": {**dict(row), "url": f"/uploads/{row['filename']}"}}


@router.delete("/photos/{photo_id}")
def delete_photo(photo_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT filename FROM photos WHERE id = ? AND user_id = ?", (photo_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Photo not found")
        conn.execute("DELETE FROM photos WHERE id = ? AND user_id = ?", (photo_id, user["id"]))
    try:
        (config.UPLOAD_DIR / row["filename"]).unlink(missing_ok=True)
    except OSError:
        pass
    return {"ok": True}
