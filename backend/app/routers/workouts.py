"""Workout plan, sessions, set logging, PRs and ML next-session targets."""
from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ..db import get_db
from ..ml.strength import e1rm, is_loaded, recommend_next, safe_rir, set_volume, strength_trend, summarize_history
from ..security import current_user
from ..services import analytics
from ..services.program import program_status
from .helpers import get_profile, parse_date, today_iso

router = APIRouter(prefix="/api/workouts", tags=["workouts"])


# ---------- helpers ----------
def _history_sets(conn, uid: int, exclude_session_id: int | None = None) -> dict[int, list[dict]]:
    rows = conn.execute(
        """SELECT ws.id, ws.session_id, ws.exercise_id, ws.set_number, ws.weight_kg, ws.reps, ws.rir,
                  ws.is_warmup, ws.created_at, s.date, s.started_at
           FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
           WHERE s.user_id = ? AND s.status IN ('done', 'active')
           ORDER BY s.date ASC, s.id ASC, ws.set_number ASC""",
        (uid,),
    ).fetchall()
    out: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        if exclude_session_id is not None and r["session_id"] == exclude_session_id:
            continue
        out[int(r["exercise_id"])].append(dict(r))
    return out


def _baselines(conn, uid: int) -> dict[int, dict]:
    rows = conn.execute("SELECT * FROM lift_baselines WHERE user_id = ?", (uid,)).fetchall()
    return {int(r["exercise_id"]): dict(r) for r in rows}


def _stations(conn, uid: int) -> dict[int, dict]:
    try:
        rows = conn.execute("SELECT * FROM station_cards WHERE user_id = ?", (uid,)).fetchall()
    except Exception:
        return {}
    return {int(r["exercise_id"]): dict(r) for r in rows}


def _is_deload(conn, uid: int, day: str | None) -> bool:
    try:
        prog = program_status(conn, uid, day)
    except Exception:
        return False
    return bool(prog and prog.get("is_deload"))


def _plan_layout(conn, uid: int) -> list[dict[str, Any]]:
    days = conn.execute("SELECT * FROM plan_days WHERE user_id = ? ORDER BY weekday", (uid,)).fetchall()
    pe_rows = conn.execute(
        """SELECT pe.*, e.name, e.muscle_group, e.secondary, e.equipment, e.load_type, e.increment_kg,
                  e.is_compound, e.cue, e.machine_setup
           FROM plan_exercises pe
           JOIN plan_days pd ON pd.id = pe.plan_day_id
           JOIN exercises e ON e.id = pe.exercise_id
           WHERE pd.user_id = ? ORDER BY pe.plan_day_id, pe.order_index""",
        (uid,),
    ).fetchall()
    by_day: dict[int, list[dict]] = defaultdict(list)
    for r in pe_rows:
        by_day[int(r["plan_day_id"])].append(dict(r))
    out = []
    for d in days:
        dd = dict(d)
        dd["exercises"] = by_day.get(int(d["id"]), [])
        out.append(dd)
    return out


def _exercise_payload(pe: dict, rec: dict) -> dict:
    return {
        "plan_exercise_id": pe["id"],
        "exercise_id": pe["exercise_id"],
        "name": pe["name"],
        "muscle_group": pe["muscle_group"],
        "secondary": pe.get("secondary", ""),
        "equipment": pe.get("equipment", ""),
        "load_type": pe.get("load_type", "machine"),
        "increment_kg": pe.get("increment_kg", 2.5),
        "is_compound": bool(pe.get("is_compound")),
        "cue": pe.get("cue", ""),
        "machine_setup": pe.get("machine_setup", ""),
        "sets": pe["sets"],
        "rep_min": pe["rep_min"],
        "rep_max": pe["rep_max"],
        "target_rir": pe["target_rir"],
        "rest_sec": pe["rest_sec"],
        "notes": pe.get("notes", ""),
        "recommendation": rec,
    }


def _recommend_pe(pe: dict, history: dict[int, list[dict]], baselines: dict[int, dict], readiness: dict | None,
                  station: dict | None = None, deload: bool = False) -> dict:
    ex_id = int(pe["exercise_id"])
    rec = recommend_next(
        exercise={
            "id": ex_id,
            "name": pe["name"],
            "muscle_group": pe["muscle_group"],
            "load_type": pe.get("load_type", "machine"),
            "increment_kg": pe.get("increment_kg", 2.5),
        },
        history_sets=history.get(ex_id, []),
        baseline=baselines.get(ex_id),
        sets=pe["sets"],
        rep_min=pe["rep_min"],
        rep_max=pe["rep_max"],
        target_rir=pe["target_rir"],
        rest_sec=pe["rest_sec"],
        readiness=readiness,
        deload=deload,
        station=station,
    )
    if station:
        rec["pain_flag"] = bool(station.get("pain_flag"))
        rec["pain_note"] = station.get("pain_note") or ""
        rec["swap_exercise_id"] = station.get("swap_exercise_id")
        rec["station"] = station
    return rec


def _with_swap_name(conn, rec: dict) -> dict:
    swap_id = rec.get("swap_exercise_id")
    if swap_id:
        row = conn.execute("SELECT name FROM exercises WHERE id = ?", (swap_id,)).fetchone()
        rec["swap_exercise_name"] = row["name"] if row else None
    return rec


def _enriched_plan(conn, uid: int, readiness: dict, exclude_session_id: int | None = None, day: str | None = None) -> list[dict]:
    days = _plan_layout(conn, uid)
    history = _history_sets(conn, uid, exclude_session_id)
    baselines = _baselines(conn, uid)
    stations = _stations(conn, uid)
    ref_day = day or today_iso()
    today_weekday = date.fromisoformat(ref_day).weekday()
    deload = _is_deload(conn, uid, ref_day)
    for d in days:
        enriched = []
        day_readiness = readiness if (int(d["weekday"]) == today_weekday and not d.get("rest")) else None
        for pe in d["exercises"]:
            rec = _with_swap_name(conn, _recommend_pe(pe, history, baselines, day_readiness, stations.get(int(pe["exercise_id"])), deload))
            enriched.append(_exercise_payload(pe, rec))
        d["exercises"] = enriched
    return days


def _get_day(conn, uid: int, plan_day_id: int) -> dict:
    row = conn.execute("SELECT * FROM plan_days WHERE id = ? AND user_id = ?", (plan_day_id, uid)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Plan day not found")
    return dict(row)


def _session_detail(conn, uid: int, session_id: int) -> dict:
    s = conn.execute("SELECT * FROM workout_sessions WHERE id = ? AND user_id = ?", (session_id, uid)).fetchone()
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")
    session = dict(s)
    plan_day = None
    exercises: list[dict] = []
    readiness = analytics.readiness_for(conn, uid, session["date"])["readiness"]
    history = _history_sets(conn, uid, exclude_session_id=session_id)
    baselines = _baselines(conn, uid)
    stations = _stations(conn, uid)
    deload = _is_deload(conn, uid, session["date"])
    if session.get("plan_day_id"):
        pd = conn.execute("SELECT * FROM plan_days WHERE id = ? AND user_id = ?", (session["plan_day_id"], uid)).fetchone()
        plan_day = dict(pd) if pd else None
        pe_rows = conn.execute(
            """SELECT pe.*, e.name, e.muscle_group, e.secondary, e.equipment, e.load_type, e.increment_kg,
                      e.is_compound, e.cue, e.machine_setup
               FROM plan_exercises pe JOIN exercises e ON e.id = pe.exercise_id
               WHERE pe.plan_day_id = ? ORDER BY pe.order_index""",
            (session["plan_day_id"],),
        ).fetchall()
        for r in pe_rows:
            pe = dict(r)
            rec = _with_swap_name(conn, _recommend_pe(pe, history, baselines, readiness, stations.get(int(pe["exercise_id"])), deload))
            exercises.append(_exercise_payload(pe, rec))
    logged_rows = conn.execute(
        """SELECT ws.*, e.name AS exercise_name, e.muscle_group, e.load_type FROM workout_sets ws
           JOIN exercises e ON e.id = ws.exercise_id
           WHERE ws.session_id = ? ORDER BY ws.exercise_id, ws.is_warmup, ws.set_number, ws.id""",
        (session_id,),
    ).fetchall()
    logged: list[dict] = []
    by_ex: dict[int, list[dict]] = defaultdict(list)
    for r in logged_rows:
        d = dict(r)
        logged.append(d)
        by_ex[int(d["exercise_id"])].append(d)
    # include any exercise logged that wasn't in the plan (e.g. if plan edited mid-session)
    known = {e["exercise_id"] for e in exercises}
    for ex_id, sets in by_ex.items():
        if ex_id not in known:
            ex_row = conn.execute("SELECT * FROM exercises WHERE id = ?", (ex_id,)).fetchone()
            if ex_row:
                pe_stub = {
                    "id": None, "exercise_id": ex_id, "name": ex_row["name"], "muscle_group": ex_row["muscle_group"],
                    "secondary": ex_row["secondary"], "equipment": ex_row["equipment"], "load_type": ex_row["load_type"],
                    "increment_kg": ex_row["increment_kg"], "is_compound": ex_row["is_compound"], "cue": ex_row["cue"],
                    "machine_setup": ex_row["machine_setup"], "sets": len([x for x in sets if not x["is_warmup"]]) or 3,
                    "rep_min": 8, "rep_max": 12, "target_rir": 2, "rest_sec": 90, "notes": "",
                }
                pe_stub["load_type"] = ex_row["load_type"]
                pe_stub["increment_kg"] = ex_row["increment_kg"]
                rec = _with_swap_name(conn, _recommend_pe(pe_stub, history, baselines, readiness, stations.get(int(ex_id)), deload))
                payload = _exercise_payload(pe_stub, rec)
                payload["plan_exercise_id"] = None
                exercises.append(payload)
    total_volume = sum(set_volume(x["weight_kg"], x["reps"], x.get("load_type")) for x in logged if not x["is_warmup"])
    working_sets = [x for x in logged if not x["is_warmup"]]
    return {
        "session": session,
        "plan_day": plan_day,
        "exercises": exercises,
        "sets": logged,
        "sets_by_exercise": {str(k): v for k, v in by_ex.items()},
        "working_sets": len(working_sets),
        "total_volume_kg": round(total_volume, 1),
    }


def _streak_weeks(dates: list[str], as_of: date) -> int:
    if not dates:
        return 0
    weeks: dict[tuple[int, int], int] = defaultdict(int)
    for ds in dates:
        try:
            d = date.fromisoformat(ds)
        except ValueError:
            continue
        iso = d.isocalendar()
        weeks[(iso[0], iso[1])] += 1
    # Current week starts Monday
    monday = as_of - timedelta(days=as_of.weekday())
    streak = 0
    for i in range(52):
        wk = monday - timedelta(weeks=i)
        iso = wk.isocalendar()
        if weeks.get((iso[0], iso[1]), 0) >= 4:
            streak += 1
        else:
            break
    return streak


# ---------- plan ----------
@router.get("/plan")
def get_plan(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        readiness = analytics.readiness_for(conn, user["id"], day)["readiness"]
        days = _enriched_plan(conn, user["id"], readiness, day=day)
        active = conn.execute(
            "SELECT * FROM workout_sessions WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (user["id"],)
        ).fetchone()
    return {
        "date": day,
        "weekday": datetime.fromisoformat(day).weekday(),
        "days": days,
        "active_session": dict(active) if active else None,
    }


@router.get("/exercises")
def exercise_library(muscle: str | None = None, q: str | None = None, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM exercises WHERE user_id IS NULL OR user_id = ? ORDER BY muscle_group, is_compound DESC, name",
            (user["id"],),
        ).fetchall()
    items = [dict(r) for r in rows]
    if muscle:
        items = [e for e in items if e["muscle_group"] == muscle]
    if q:
        ql = q.lower()
        items = [e for e in items if ql in e["name"].lower() or ql in (e["equipment"] or "").lower()]
    return {"exercises": items}


class PlanExerciseUpdate(BaseModel):
    sets: int | None = None
    rep_min: int | None = None
    rep_max: int | None = None
    target_rir: float | None = None
    rest_sec: int | None = None
    notes: str | None = None
    exercise_id: int | None = None


class PlanExerciseAdd(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    exercise_id: int
    sets: int = 3
    rep_min: int = 8
    rep_max: int = 12
    target_rir: float = 2
    rest_sec: int = 90
    notes: str = ""


def _own_plan_day(conn, uid: int, day_id: int) -> None:
    if not conn.execute("SELECT 1 FROM plan_days WHERE id = ? AND user_id = ?", (day_id, uid)).fetchone():
        raise HTTPException(status_code=404, detail="Plan day not found")


@router.put("/plan/exercises/{pe_id}")
def update_plan_exercise(pe_id: int, payload: PlanExerciseUpdate, user: dict = Depends(current_user)) -> dict:
    data = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if not data:
        raise HTTPException(status_code=400, detail="Nothing to update")
    with get_db() as conn:
        row = conn.execute(
            """SELECT pe.* FROM plan_exercises pe JOIN plan_days pd ON pd.id = pe.plan_day_id
               WHERE pe.id = ? AND pd.user_id = ?""", (pe_id, user["id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Plan exercise not found")
        if "exercise_id" in data:
            if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (data["exercise_id"],)).fetchone():
                raise HTTPException(status_code=404, detail="Exercise not found")
        if "sets" in data and not (1 <= int(data["sets"]) <= 10):
            raise HTTPException(status_code=400, detail="Sets must be 1-10")
        if "rep_min" in data and "rep_max" in data and int(data["rep_min"]) > int(data["rep_max"]):
            raise HTTPException(status_code=400, detail="rep_min must be <= rep_max")
        cols = ", ".join(f"{k} = ?" for k in data)
        conn.execute(f"UPDATE plan_exercises SET {cols} WHERE id = ?", (*data.values(), pe_id))
        updated = conn.execute("SELECT * FROM plan_exercises WHERE id = ?", (pe_id,)).fetchone()
    return {"plan_exercise": dict(updated)}


@router.post("/plan/days/{day_id}/exercises")
def add_plan_exercise(day_id: int, payload: PlanExerciseAdd, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        _own_plan_day(conn, user["id"], day_id)
        if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (payload.exercise_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Exercise not found")
        max_order = conn.execute("SELECT COALESCE(MAX(order_index), -1) AS m FROM plan_exercises WHERE plan_day_id = ?", (day_id,)).fetchone()["m"]
        cur = conn.execute(
            """INSERT INTO plan_exercises(plan_day_id, exercise_id, order_index, sets, rep_min, rep_max, target_rir, rest_sec, notes)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (day_id, payload.exercise_id, int(max_order) + 1, payload.sets, payload.rep_min, payload.rep_max,
             payload.target_rir, payload.rest_sec, payload.notes),
        )
        row = conn.execute("SELECT * FROM plan_exercises WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"plan_exercise": dict(row)}


@router.delete("/plan/exercises/{pe_id}")
def delete_plan_exercise(pe_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute(
            """SELECT pe.id FROM plan_exercises pe JOIN plan_days pd ON pd.id = pe.plan_day_id
               WHERE pe.id = ? AND pd.user_id = ?""", (pe_id, user["id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Plan exercise not found")
        conn.execute("DELETE FROM plan_exercises WHERE id = ?", (pe_id,))
    return {"ok": True}


# ---------- sessions ----------
class StartPayload(BaseModel):
    plan_day_id: int | None = None
    date: str | None = None


@router.post("/start")
def start_session(payload: StartPayload, user: dict = Depends(current_user)) -> dict:
    day = parse_date(payload.date or today_iso())
    with get_db() as conn:
        if payload.plan_day_id:
            pd = _get_day(conn, user["id"], payload.plan_day_id)
        else:
            row = conn.execute(
                "SELECT * FROM plan_days WHERE user_id = ? AND weekday = ?", (user["id"], date.fromisoformat(day).weekday())
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="No plan for this weekday")
            pd = dict(row)
        if pd.get("rest"):
            raise HTTPException(status_code=400, detail="This is a rest day — pick another workout or rest.")
        existing = conn.execute(
            """SELECT * FROM workout_sessions WHERE user_id = ? AND status = 'active'
               ORDER BY id DESC LIMIT 1""", (user["id"],)
        ).fetchone()
        if existing:
            detail = _session_detail(conn, user["id"], existing["id"])
            return {"session": detail["session"], "created": False, "detail": detail,
                    "message": "A session is already active — finish or discard it before starting another."}
        cur = conn.execute(
            "INSERT INTO workout_sessions(user_id, date, plan_day_id, name, status, started_at) VALUES (?, ?, ?, ?, 'active', ?)",
            (user["id"], day, pd["id"], pd["name"], datetime.now(timezone.utc).isoformat()),
        )
        sid = cur.lastrowid
        detail = _session_detail(conn, user["id"], sid)
    return {"created": True, "session": detail["session"], "detail": detail}


@router.get("/session/{session_id}")
def get_session(session_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        return _session_detail(conn, user["id"], session_id)


@router.get("/active")
def active_session(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM workout_sessions WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (user["id"],)
        ).fetchone()
        if not row:
            return {"detail": None}
        return {"detail": _session_detail(conn, user["id"], row["id"])}


class SetPayload(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    exercise_id: int
    weight_kg: float = Field(ge=0, le=1000)
    reps: int = Field(ge=0, le=100)
    rir: float | None = Field(default=None, ge=0, le=10)
    set_number: int | None = None
    is_warmup: bool = False
    target_weight: float | None = None
    target_reps: int | None = None
    notes: str = ""


@router.post("/session/{session_id}/sets")
def add_set(session_id: int, payload: SetPayload, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        s = conn.execute("SELECT * FROM workout_sessions WHERE id = ? AND user_id = ?", (session_id, user["id"])).fetchone()
        if not s:
            raise HTTPException(status_code=404, detail="Session not found")
        if s["status"] != "active":
            raise HTTPException(status_code=400, detail="Session is already finished")
        if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (payload.exercise_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Exercise not found")
        set_number = payload.set_number
        if set_number is None:
            row = conn.execute(
                "SELECT COALESCE(MAX(set_number), 0) AS m FROM workout_sets WHERE session_id = ? AND exercise_id = ? AND is_warmup = 0",
                (session_id, payload.exercise_id),
            ).fetchone()
            set_number = int(row["m"]) + 1
        cur = conn.execute(
            """INSERT INTO workout_sets(session_id, exercise_id, set_number, weight_kg, reps, rir, is_warmup,
               target_weight, target_reps, notes) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (session_id, payload.exercise_id, set_number, payload.weight_kg, payload.reps, payload.rir,
             1 if payload.is_warmup else 0, payload.target_weight, payload.target_reps, payload.notes),
        )
        row = conn.execute("SELECT * FROM workout_sets WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"set": dict(row)}


class SetUpdate(BaseModel):
    weight_kg: float | None = Field(default=None, ge=0, le=1000)
    reps: int | None = Field(default=None, ge=0, le=100)
    rir: float | None = Field(default=None, ge=0, le=10)
    notes: str | None = None


@router.put("/sets/{set_id}")
def update_set(set_id: int, payload: SetUpdate, user: dict = Depends(current_user)) -> dict:
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="Nothing to update")
    with get_db() as conn:
        row = conn.execute(
            """SELECT ws.id FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
               WHERE ws.id = ? AND s.user_id = ?""", (set_id, user["id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Set not found")
        cols = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE workout_sets SET {cols} WHERE id = ?", (*updates.values(), set_id))
        new_row = conn.execute("SELECT * FROM workout_sets WHERE id = ?", (set_id,)).fetchone()
    return {"set": dict(new_row)}


@router.delete("/sets/{set_id}")
def delete_set(set_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute(
            """SELECT ws.id FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
               WHERE ws.id = ? AND s.user_id = ?""", (set_id, user["id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Set not found")
        conn.execute("DELETE FROM workout_sets WHERE id = ?", (set_id,))
    return {"ok": True}


class FinishPayload(BaseModel):
    session_rpe: float | None = Field(default=None, ge=1, le=10)
    notes: str | None = None
    duration_min: float | None = Field(default=None, ge=1, le=600)


@router.post("/session/{session_id}/finish")
def finish_session(session_id: int, payload: FinishPayload, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        s = conn.execute("SELECT * FROM workout_sessions WHERE id = ? AND user_id = ?", (session_id, user["id"])).fetchone()
        if not s:
            raise HTTPException(status_code=404, detail="Session not found")
        if s["status"] != "active":
            raise HTTPException(status_code=400, detail="Session already finished")
        sets = conn.execute(
            """SELECT ws.*, s2.date, e.load_type, e.name AS exercise_name FROM workout_sets ws
               JOIN workout_sessions s2 ON s2.id = ws.session_id
               JOIN exercises e ON e.id = ws.exercise_id
               WHERE ws.session_id = ?""", (session_id,)
        ).fetchall()
        work = [dict(r) for r in sets if not r["is_warmup"]]
        # PR detection vs earlier finished sessions (loaded exercises only; assist/bodyweight excluded)
        prs = []
        ex_ids = {int(r["exercise_id"]) for r in work}
        for ex_id in ex_ids:
            sample = next(r for r in work if int(r["exercise_id"]) == ex_id)
            if not is_loaded(sample.get("load_type")):
                continue
            now_best = max((e1rm(r["weight_kg"], r["reps"], safe_rir(r["rir"])) for r in work if r["exercise_id"] == ex_id), default=0)
            prev_rows = conn.execute(
                """SELECT ws.weight_kg, ws.reps, ws.rir FROM workout_sets ws JOIN workout_sessions s
                   ON s.id = ws.session_id JOIN exercises e ON e.id = ws.exercise_id
                   WHERE s.user_id = ? AND s.status = 'done' AND ws.exercise_id = ?
                   AND ws.is_warmup = 0 AND ws.weight_kg > 0 AND ws.reps > 0""",
                (user["id"], ex_id),
            ).fetchall()
            prev_best = max((e1rm(r["weight_kg"], r["reps"], safe_rir(r["rir"])) for r in prev_rows), default=0)
            threshold = max(0.25, prev_best * 0.01) if prev_best > 0 else 0.0
            if now_best > prev_best + threshold and now_best > 0:
                prs.append({"exercise_id": ex_id, "name": sample["exercise_name"], "e1rm": round(now_best, 1),
                            "previous_best": round(prev_best, 1)})
        now = datetime.now(timezone.utc)
        duration = payload.duration_min
        if not duration:
            try:
                started = datetime.fromisoformat(s["started_at"])
                if started.tzinfo is None:
                    started = started.replace(tzinfo=timezone.utc)
                duration = max(1.0, round((now - started).total_seconds() / 60.0, 1))
            except (ValueError, TypeError):
                duration = 60.0
        conn.execute(
            "UPDATE workout_sessions SET status='done', finished_at=?, duration_min=?, session_rpe=?, notes=? WHERE id=?",
            (now.isoformat(), duration, payload.session_rpe or 7.0, payload.notes or "", session_id),
        )
        summary = {
            "session_id": session_id,
            "name": s["name"],
            "date": s["date"],
            "duration_min": duration,
            "session_rpe": payload.session_rpe or 7.0,
            "working_sets": len(work),
            "total_volume_kg": round(sum(set_volume(r["weight_kg"], r["reps"], r["load_type"]) for r in work), 1),
            "prs": prs,
            "session_load": round(duration * (payload.session_rpe or 7.0), 0),
        }
    return {"summary": summary}


@router.delete("/session/{session_id}")
def delete_session(session_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT id FROM workout_sessions WHERE id = ? AND user_id = ?", (session_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")
        conn.execute("DELETE FROM workout_sessions WHERE id = ?", (session_id,))
    return {"ok": True}


@router.get("/history")
def history(limit: int = 30, user: dict = Depends(current_user)) -> dict:
    limit = max(1, min(100, limit))
    with get_db() as conn:
        sessions = conn.execute(
            "SELECT * FROM workout_sessions WHERE user_id = ? AND status = 'done' ORDER BY date DESC, id DESC LIMIT ?",
            (user["id"], limit),
        ).fetchall()
        out = []
        for s in sessions:
            sets = conn.execute(
                """SELECT ws.*, e.name AS exercise_name, e.load_type FROM workout_sets ws JOIN exercises e ON e.id = ws.exercise_id
                   WHERE ws.session_id = ? AND ws.is_warmup = 0 ORDER BY ws.exercise_id, ws.set_number""",
                (s["id"],),
            ).fetchall()
            work = [dict(r) for r in sets]
            names = []
            for r in work:
                if r["exercise_name"] not in names:
                    names.append(r["exercise_name"])
            out.append({
                **dict(s),
                "working_sets": len(work),
                "total_volume_kg": round(sum(set_volume(r["weight_kg"], r["reps"], r["load_type"]) for r in work), 1),
                "exercise_names": names,
            })
    return {"sessions": out}


@router.get("/stats")
def stats(days: int = 90, user: dict = Depends(current_user)) -> dict:
    days = max(7, min(730, days))
    today_d = date.fromisoformat(today_iso())
    start = (today_d - timedelta(days=days - 1)).isoformat()
    monday = today_d - timedelta(days=today_d.weekday())
    week_start = monday.isoformat()
    week_end = (monday + timedelta(days=6)).isoformat()
    with get_db() as conn:
        uid = user["id"]
        profile = get_profile(conn, uid)
        sessions = conn.execute(
            "SELECT * FROM workout_sessions WHERE user_id = ? AND status = 'done' ORDER BY date ASC", (uid,)
        ).fetchall()
        session_dates = [s["date"] for s in sessions]
        week_sessions = sum(1 for s in sessions if week_start <= s["date"] <= week_end)
        sessions_in_range = [s for s in sessions if s["date"] >= start]
        total_volume = 0.0
        weekly_muscle: dict[str, float] = defaultdict(float)
        ex_rows = conn.execute(
            """SELECT ws.session_id, ws.exercise_id, ws.set_number, ws.weight_kg, ws.reps, ws.rir, ws.is_warmup, ws.created_at,
                      s.date, e.name, e.muscle_group, e.load_type
               FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
               JOIN exercises e ON e.id = ws.exercise_id
               WHERE s.user_id = ? AND s.status = 'done' ORDER BY s.date ASC, s.id ASC, ws.set_number ASC""",
            (uid,),
        ).fetchall()
        by_ex: dict[int, list[dict]] = defaultdict(list)
        week_start_date = monday.isoformat()
        for r in ex_rows:
            if r["is_warmup"]:
                continue
            if week_start_date <= r["date"] <= week_end:
                weekly_muscle[r["muscle_group"]] += 1
            if not is_loaded(r["load_type"]):
                continue
            by_ex[int(r["exercise_id"])].append(dict(r))
            if r["date"] >= start:
                total_volume += set_volume(r["weight_kg"], r["reps"], r["load_type"])
        exercises = []
        for ex_id, rows in by_ex.items():
            sessions_sum = summarize_history(rows, load_type=rows[0].get("load_type"))
            if not sessions_sum:
                continue
            tr = strength_trend(sessions_sum)
            exercises.append({
                "exercise_id": ex_id,
                "name": rows[0]["name"],
                "muscle_group": rows[0]["muscle_group"],
                "e1rm_now": tr["e1rm_now"],
                "e1rm_best": tr["e1rm_best"],
                "slope_kg_wk": tr["slope_kg_wk"],
                "change_pct": tr["change_pct"],
                "sessions": tr["sessions"],
                "plateau": tr["plateau"],
                "last_date": sessions_sum[-1]["date"],
            })
        exercises.sort(key=lambda x: (x["plateau"], -x["sessions"]))
        durs = [float(s["duration_min"]) for s in sessions_in_range if s["duration_min"]]
        # weekly volume over last 12 weeks
        week_buckets: dict[str, float] = defaultdict(float)
        for r in ex_rows:
            if r["is_warmup"]:
                continue
            try:
                d = date.fromisoformat(r["date"])
            except ValueError:
                continue
            if d < today_d - timedelta(days=83):
                continue
            wk = (d - timedelta(days=d.weekday())).isoformat()
            week_buckets[wk] += set_volume(r["weight_kg"], r["reps"], r["load_type"])
        weekly_volume = [{"week": k, "volume": round(v, 0)} for k, v in sorted(week_buckets.items())]
    return {
        "sessions_total": len(sessions),
        "sessions_in_range": len(sessions_in_range),
        "week_sessions": week_sessions,
        "target_sessions": len(profile.get("training_days") or []),
        "total_volume_kg": round(total_volume, 0),
        "avg_duration_min": round(sum(durs) / len(durs), 1) if durs else None,
        "streak_weeks": _streak_weeks(session_dates, today_d),
        "weekly_volume": weekly_volume,
        "volume_by_muscle_week": dict(weekly_muscle),
        "exercises": exercises,
        "session_dates": session_dates,
        "week_start": week_start,
    }


@router.get("/exercise/{exercise_id}")
def exercise_detail(exercise_id: int, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        ex = conn.execute("SELECT * FROM exercises WHERE id = ?", (exercise_id,)).fetchone()
        if not ex:
            raise HTTPException(status_code=404, detail="Exercise not found")
        rows = conn.execute(
            """SELECT ws.*, s.date FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
               WHERE s.user_id = ? AND ws.exercise_id = ? AND s.status IN ('done','active')
               ORDER BY s.date ASC, s.id ASC, ws.set_number ASC""", (user["id"], exercise_id)
        ).fetchall()
        sets = [dict(r) for r in rows]
        sessions = summarize_history(sets)
        trend = strength_trend(sessions)
        baseline = conn.execute("SELECT * FROM lift_baselines WHERE user_id = ? AND exercise_id = ?", (user["id"], exercise_id)).fetchone()
        readiness = analytics.readiness_for(conn, user["id"])["readiness"]
        rec = recommend_next(dict(ex), sets, dict(baseline) if baseline else None, 3, 8, 12, 2, 90, readiness)
    return {"exercise": dict(ex), "history": sessions, "trend": trend, "baseline": dict(baseline) if baseline else None, "recommendation": rec}


@router.get("/baselines")
def get_baselines(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute(
            """SELECT b.*, e.name, e.muscle_group, e.load_type, e.increment_kg FROM lift_baselines b
               JOIN exercises e ON e.id = b.exercise_id WHERE b.user_id = ? ORDER BY e.muscle_group, e.name""",
            (user["id"],),
        ).fetchall()
    return {"baselines": [dict(r) for r in rows]}


class BaselineItem(BaseModel):
    exercise_id: int
    weight_kg: float = Field(ge=0, le=1000)
    reps: int = Field(default=8, ge=1, le=50)
    rir: float = Field(default=2, ge=0, le=10)


class BaselinePayload(BaseModel):
    items: list[BaselineItem]


@router.put("/baselines")
def put_baselines(payload: BaselinePayload, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        for it in payload.items:
            if not conn.execute("SELECT 1 FROM exercises WHERE id = ?", (it.exercise_id,)).fetchone():
                continue
            conn.execute(
                """INSERT INTO lift_baselines(user_id, exercise_id, weight_kg, reps, rir) VALUES (?,?,?,?,?)
                   ON CONFLICT(user_id, exercise_id) DO UPDATE SET weight_kg=excluded.weight_kg, reps=excluded.reps, rir=excluded.rir""",
                (user["id"], it.exercise_id, it.weight_kg, it.reps, it.rir),
            )
        rows = conn.execute(
            """SELECT b.*, e.name FROM lift_baselines b JOIN exercises e ON e.id=b.exercise_id WHERE b.user_id=?""",
            (user["id"],),
        ).fetchall()
    return {"baselines": [dict(r) for r in rows]}
