"""Weekly Body Lab Brief, Station Cards, life modes and backup status."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import config
from ..db import get_db
from ..security import current_user
from ..services import analytics
from ..services.life_mode import LIFE_MODES, MODE_LABELS, active_life_mode
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api", tags=["labs"])


# ---------- Weekly Body Lab Brief ----------
def _brief(conn, uid: int, day: str) -> dict[str, Any]:
    profile = get_profile(conn, uid)
    scorecard = analytics.weekly_scorecard(conn, uid, day)
    est = analytics.estimator(conn, uid, end=day, lookback_days=60)["estimate"]
    series = est.get("series") or []
    end_d = datetime.fromisoformat(day).date()
    week_start = (end_d - timedelta(days=6)).isoformat()
    prev_start = (end_d - timedelta(days=13)).isoformat()
    prev_end = (end_d - timedelta(days=7)).isoformat()

    trend_now = series[-1]["trend_weight"] if series else None
    trend_prev = series[-8]["trend_weight"] if len(series) >= 8 else None
    weight_change = round(trend_now - trend_prev, 2) if trend_now is not None and trend_prev is not None else None

    def _measure_delta(col: str) -> dict[str, Any]:
        cur = conn.execute(
            f"SELECT {col} AS v, date FROM body_logs WHERE user_id=? AND {col} IS NOT NULL AND date BETWEEN ? AND ? ORDER BY date DESC LIMIT 1",
            (uid, week_start, day),
        ).fetchone()
        prev = conn.execute(
            f"SELECT {col} AS v, date FROM body_logs WHERE user_id=? AND {col} IS NOT NULL AND date <= ? ORDER BY date DESC LIMIT 1",
            (uid, prev_end),
        ).fetchone()
        cur_v = float(cur["v"]) if cur else None
        prev_v = float(prev["v"]) if prev else None
        delta = round(cur_v - prev_v, 2) if cur_v is not None and prev_v is not None else None
        return {"value": cur_v, "date": cur["date"] if cur else None, "delta": delta}

    waist = _measure_delta("waist_cm")
    arm = _measure_delta("arm_cm")

    food_rows = conn.execute(
        """SELECT date, SUM(kcal) AS kcal, SUM(protein) AS protein FROM food_logs
           WHERE user_id=? AND date BETWEEN ? AND ? GROUP BY date""",
        (uid, week_start, day),
    ).fetchall()
    prot_target = float(profile.get("protein_target_g") or 0)
    protein_days = sum(1 for r in food_rows if analytics.protein_hit(r["protein"], prot_target))
    logged_days = len(food_rows)
    avg_intake = round(sum(float(r["kcal"] or 0) for r in food_rows) / logged_days, 0) if logged_days else None
    sessions = conn.execute(
        "SELECT COUNT(*) AS c FROM workout_sessions WHERE user_id=? AND status='done' AND date BETWEEN ? AND ?",
        (uid, week_start, day),
    ).fetchone()["c"]
    target_sessions = max(1, len(profile.get("training_days") or []))

    comps = {c["key"]: c for c in scorecard.get("breakdown", [])}
    wins: list[str] = []
    if protein_days >= 5:
        wins.append(f"Protein target hit {protein_days} of 7 days.")
    if sessions >= target_sessions:
        wins.append(f"All {sessions} planned sessions completed.")
    elif sessions > 0:
        wins.append(f"{sessions} training session{'s' if sessions != 1 else ''} logged.")
    if scorecard["zone"] == "green":
        wins.append("Weekly scorecard in the green zone.")
    pr_detail = (comps.get("pr") or {}).get("detail", "")
    if pr_detail.startswith("PR:"):
        wins.append(pr_detail.replace("PR:", "Strength PR:"))
    if trend_prev is not None and weight_change is not None:
        goal_rate = float(profile.get("goal_rate_kg_wk") or 0)
        if goal_rate > 0 and -1.2 <= weight_change / 7 <= -0.05:
            wins.append(f"Trend weight moved {weight_change:+.2f} kg toward your goal.")
        elif goal_rate > 0 and abs(weight_change) < 0.15:
            wins.append("Trend weight held steady — a stable maintenance week.")
    if waist["delta"] is not None and waist["delta"] <= -0.3:
        wins.append(f"Waist down {abs(waist['delta']):.1f} cm.")
    sleep_detail = (comps.get("sleep") or {}).get("points", 0)
    if sleep_detail >= 4:
        wins.append(f"{sleep_detail} nights of 7+ hours sleep.")
    if not wins:
        wins.append("You opened the lab and logged data — that counts as the start line.")

    # One concrete change for next week: fix the lowest-scoring category first.
    priority = sorted(scorecard.get("breakdown", []), key=lambda b: (b["points"] / b["max"] if b["max"] else 0))[:2]
    suggestions = {
        "training": "Schedule the two shortest sessions first (Wed/Sat 35-min full-body) so a busy week cannot zero the streak.",
        "protein": f"Anchor breakfast at 35–40 g protein so {round(prot_target)} g is reachable by dinner.",
        "sleep": "Set a lights-out alarm 30 minutes earlier for 5 nights — sleep is the highest-leverage recovery lever.",
        "steps": "Add a 10-minute walk after lunch and dinner; that covers ~2,000 steps without a separate outing.",
        "food_log": "Log breakfast and dinner only (2 photos/quick adds) so the model still gets a usable calibration signal.",
        "pr": "Pick one loaded lift and add one rep at the same weight next week.",
    }
    priorities = [{"key": b["key"], "label": b["label"], "detail": b["detail"],
                   "suggestion": suggestions.get(b["key"], "Keep the current routine steady.")} for b in priority]

    warnings: list[str] = []
    if weight_change is not None and weight_change / 7 < -1.0:
        warnings.append("Trend weight is falling faster than ~1 kg/week — consider adding 150–200 kcal to protect muscle.")
    if weight_change is not None and weight_change / 7 > 0.6 and float(profile.get("goal_rate_kg_wk") or 0) > 0:
        warnings.append("Trend weight is drifting up while your goal is a cut — check cooking oils, drinks and weekend portions.")
    if logged_days < 5:
        warnings.append(f"Food logged {logged_days}/7 days — TDEE confidence stays low and the model may miss a logging bias.")
    if weight_change is not None and weight_change / 7 < -0.8 and logged_days >= 5:
        warnings.append("Logging bias check: if you eat the same meals you don't log, expenditure may be under-estimated.")

    saved = conn.execute(
        "SELECT * FROM weekly_reviews WHERE user_id=? AND week_start=?", (uid, week_start)
    ).fetchone()
    lab_tdee = est.get("adaptive_tdee")
    ci = est.get("tdee_ci")
    return {
        "week_start": week_start,
        "week_end": day,
        "scorecard": {k: scorecard.get(k) for k in ("score", "max", "zone", "zone_label", "advice", "grace", "life_mode")},
        "weight": {"trend_kg": trend_now, "change_kg": weight_change},
        "waist": waist,
        "arm": arm,
        "nutrition": {"logged_days": logged_days, "protein_hit_days": protein_days, "avg_kcal": avg_intake,
                      "protein_target_g": prot_target, "calorie_target": profile.get("target_calories")},
        "training": {"sessions": sessions, "target_sessions": target_sessions},
        "lab": {
            "adaptive_tdee": lab_tdee,
            "tdee_ci": ci,
            "confidence": est.get("confidence"),
            "logged_intake_bias_note": "If intake is under-logged, the model's expenditure estimate will be conservative.",
        },
        "wins": wins,
        "warnings": warnings,
        "priorities": priorities,
        "saved": dict(saved) if saved else None,
    }


@router.get("/weekly-brief")
def weekly_brief(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        return {"brief": _brief(conn, user["id"], day)}


class ReviewPayload(BaseModel):
    week_start: str
    wins: list[str] = []
    change_text: str = ""
    applied_action: str = ""
    note: str = ""


@router.post("/weekly-brief/review")
def save_review(payload: ReviewPayload, user: dict = Depends(current_user)) -> dict:
    week_start = parse_date(payload.week_start)
    with get_db() as conn:
        conn.execute(
            """INSERT INTO weekly_reviews(user_id, week_start, wins, change_text, applied_action, note)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id, week_start) DO UPDATE SET
                 wins=excluded.wins, change_text=excluded.change_text,
                 applied_action=excluded.applied_action, note=excluded.note""",
            (user["id"], week_start, __import__("json").dumps(payload.wins[:10]), payload.change_text[:500],
             payload.applied_action[:100], payload.note[:1000]),
        )
        row = conn.execute("SELECT * FROM weekly_reviews WHERE user_id=? AND week_start=?", (user["id"], week_start)).fetchone()
    return {"review": dict(row)}


# ---------- Station Cards ----------
class StationCardPayload(BaseModel):
    gym: str = "Main gym"
    machine_series: str = ""
    base_kg: float = Field(default=0, ge=0, le=500)
    increment_kg: float | None = Field(default=None, gt=0, le=50)
    seat_setting: str = ""
    pad_setting: str = ""
    notes: str = ""
    pain_flag: bool = False
    pain_note: str = ""
    swap_exercise_id: int | None = None


def _station_dict(row: Any) -> dict[str, Any]:
    d = dict(row)
    d["pain_flag"] = bool(d.get("pain_flag"))
    return d


@router.get("/stations")
def list_stations(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute(
            """SELECT sc.*, e.name AS exercise_name, e.equipment, e.load_type
               FROM station_cards sc JOIN exercises e ON e.id = sc.exercise_id
               WHERE sc.user_id = ? ORDER BY e.name""",
            (user["id"],),
        ).fetchall()
    return {"stations": [_station_dict(r) for r in rows]}


@router.put("/stations/{exercise_id}")
def upsert_station(exercise_id: int, payload: StationCardPayload, user: dict = Depends(current_user)) -> dict:
    if payload.swap_exercise_id is not None:
        with get_db() as conn:
            if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (payload.swap_exercise_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Swap exercise not found")
    with get_db() as conn:
        if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (exercise_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Exercise not found")
        conn.execute(
            """INSERT INTO station_cards(user_id, exercise_id, gym, machine_series, base_kg, increment_kg,
                 seat_setting, pad_setting, notes, pain_flag, pain_note, swap_exercise_id, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
               ON CONFLICT(user_id, exercise_id) DO UPDATE SET
                 gym=excluded.gym, machine_series=excluded.machine_series, base_kg=excluded.base_kg,
                 increment_kg=excluded.increment_kg, seat_setting=excluded.seat_setting,
                 pad_setting=excluded.pad_setting, notes=excluded.notes, pain_flag=excluded.pain_flag,
                 pain_note=excluded.pain_note, swap_exercise_id=excluded.swap_exercise_id,
                 updated_at=datetime('now')""",
            (user["id"], exercise_id, payload.gym[:80], payload.machine_series[:120], payload.base_kg,
             payload.increment_kg, payload.seat_setting[:120], payload.pad_setting[:120], payload.notes[:600],
             1 if payload.pain_flag else 0, payload.pain_note[:300], payload.swap_exercise_id),
        )
        row = conn.execute(
            "SELECT * FROM station_cards WHERE user_id = ? AND exercise_id = ?", (user["id"], exercise_id)
        ).fetchone()
    return {"station": _station_dict(row)}


@router.delete("/stations/{exercise_id}")
def delete_station(exercise_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM station_cards WHERE user_id = ? AND exercise_id = ?", (user["id"], exercise_id))
    return {"ok": True}


# ---------- Life modes ----------
class LifeModePayload(BaseModel):
    mode: str = "normal"
    start_date: str | None = None
    end_date: str | None = None
    note: str = ""


@router.get("/life-modes")
def list_life_modes(user: dict = Depends(current_user)) -> dict:
    day = today_iso()
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM life_modes WHERE user_id = ? ORDER BY start_date DESC, id DESC LIMIT 20",
                            (user["id"],)).fetchall()
        active = active_life_mode(conn, user["id"], day)
    modes = [{**dict(r), "label": MODE_LABELS.get(r["mode"], r["mode"])} for r in rows]
    return {"modes": modes, "active": active, "labels": MODE_LABELS}


@router.post("/life-modes")
def create_life_mode(payload: LifeModePayload, user: dict = Depends(current_user)) -> dict:
    if payload.mode not in LIFE_MODES:
        raise HTTPException(status_code=400, detail="Unknown life mode")
    start = parse_date(payload.start_date or today_iso())
    end = parse_date(payload.end_date) if payload.end_date else None
    if end and end < start:
        raise HTTPException(status_code=400, detail="End date must be on or after start date")
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO life_modes(user_id, mode, start_date, end_date, note) VALUES (?, ?, ?, ?, ?)",
            (user["id"], payload.mode, start, end, payload.note[:300]),
        )
        row = conn.execute("SELECT * FROM life_modes WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"mode": {**dict(row), "label": MODE_LABELS.get(row["mode"], row["mode"])}}


@router.delete("/life-modes/{mode_id}")
def delete_life_mode(mode_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM life_modes WHERE id = ? AND user_id = ?", (mode_id, user["id"]))
    return {"ok": True}


# ---------- Backup status ----------
@router.get("/backups/status")
def backup_status(user: dict = Depends(current_user)) -> dict:
    base: Path = config.BACKUP_DIR
    files: list[dict[str, Any]] = []
    if base.is_dir():
        for p in sorted(base.glob("soma-backup-*.tar.gz"), key=lambda x: x.stat().st_mtime, reverse=True)[:12]:
            st = p.stat()
            files.append({
                "name": p.name,
                "bytes": st.st_size,
                "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
                "age_hours": round((datetime.now(timezone.utc).timestamp() - st.st_mtime) / 3600.0, 1),
            })
    latest = files[0] if files else None
    stale = latest is None or latest["age_hours"] > 26
    return {
        "backup_dir": str(base),
        "accessible": base.is_dir(),
        "latest": latest,
        "count": len(files),
        "stale": stale,
        "files": files,
        "note": "Daily automatic backups run from the host systemd timer (soma-backup.timer).",
    }
