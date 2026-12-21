"""Full account export/import (JSON + ZIP with progress photos)."""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from .. import config
from ..db import get_db
from .seed import ensure_catalog, seed_user
from ..routers.helpers import today_iso

APP_VERSION = "1.2.11"
TABLES = [
    "profiles", "foods", "food_favorites", "food_logs", "recipes", "body_logs", "daily_logs",
    "cardio_logs", "photos", "exercises", "plan_days", "plan_exercises", "lift_baselines",
    "workout_sessions", "workout_sets", "reminders", "push_subscriptions", "programs",
    "station_cards", "life_modes", "weekly_reviews",
]


def export_rows(conn, uid: int) -> dict[str, Any]:
    out: dict[str, Any] = {"exported_at": today_iso(), "app": "Soma",
                           "version": APP_VERSION, "schema_version": 2}
    out["profiles"] = [dict(r) for r in conn.execute("SELECT * FROM profiles WHERE user_id = ?", (uid,))]
    out["foods"] = [dict(r) for r in conn.execute("SELECT * FROM foods WHERE user_id = ? OR source = 'seed'", (uid,))]
    out["food_favorites"] = [dict(r) for r in conn.execute(
        "SELECT ff.* FROM food_favorites ff JOIN foods f ON f.id = ff.food_id WHERE ff.user_id = ?", (uid,))]
    out["food_logs"] = [dict(r) for r in conn.execute("SELECT * FROM food_logs WHERE user_id = ? ORDER BY id", (uid,))]
    out["recipes"] = [dict(r) for r in conn.execute("SELECT * FROM recipes WHERE user_id = ? ORDER BY id", (uid,))]
    out["body_logs"] = [dict(r) for r in conn.execute("SELECT * FROM body_logs WHERE user_id = ? ORDER BY date", (uid,))]
    out["daily_logs"] = [dict(r) for r in conn.execute("SELECT * FROM daily_logs WHERE user_id = ? ORDER BY date", (uid,))]
    out["cardio_logs"] = [dict(r) for r in conn.execute("SELECT * FROM cardio_logs WHERE user_id = ? ORDER BY date", (uid,))]
    out["photos"] = [dict(r) for r in conn.execute("SELECT * FROM photos WHERE user_id = ? ORDER BY date", (uid,))]
    out["exercises"] = [dict(r) for r in conn.execute(
        "SELECT * FROM exercises WHERE user_id IS NULL OR user_id = ? ORDER BY id", (uid,))]
    out["plan_days"] = [dict(r) for r in conn.execute("SELECT * FROM plan_days WHERE user_id = ? ORDER BY id", (uid,))]
    out["plan_exercises"] = [dict(r) for r in conn.execute(
        """SELECT pe.* FROM plan_exercises pe JOIN plan_days pd ON pd.id = pe.plan_day_id
           WHERE pd.user_id = ? ORDER BY pe.id""", (uid,))]
    out["lift_baselines"] = [dict(r) for r in conn.execute("SELECT * FROM lift_baselines WHERE user_id = ?", (uid,))]
    out["workout_sessions"] = [dict(r) for r in conn.execute("SELECT * FROM workout_sessions WHERE user_id = ? ORDER BY id", (uid,))]
    out["workout_sets"] = [dict(r) for r in conn.execute(
        """SELECT ws.* FROM workout_sets ws JOIN workout_sessions s ON s.id = ws.session_id
           WHERE s.user_id = ? ORDER BY ws.id""", (uid,))]
    out["reminders"] = [dict(r) for r in conn.execute("SELECT * FROM reminders WHERE user_id = ?", (uid,))]
    out["push_subscriptions"] = [dict(r) for r in conn.execute("SELECT * FROM push_subscriptions WHERE user_id = ?", (uid,))]
    out["programs"] = [dict(r) for r in conn.execute("SELECT * FROM programs WHERE user_id = ?", (uid,))]
    out["station_cards"] = [dict(r) for r in conn.execute("SELECT * FROM station_cards WHERE user_id = ?", (uid,))]
    out["life_modes"] = [dict(r) for r in conn.execute("SELECT * FROM life_modes WHERE user_id = ? ORDER BY id", (uid,))]
    out["weekly_reviews"] = [dict(r) for r in conn.execute("SELECT * FROM weekly_reviews WHERE user_id = ? ORDER BY id", (uid,))]
    return out


def export_zip(conn, uid: int) -> bytes:
    data = export_rows(conn, uid)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("soma-export.json", json.dumps(data, indent=1))
        for p in data["photos"]:
            name = Path(str(p.get("filename") or "")).name
            if not name:
                continue
            src = (config.UPLOAD_DIR / name).resolve()
            try:
                src.relative_to(config.UPLOAD_DIR.resolve())
            except ValueError:
                continue
            if src.is_file():
                zf.write(src, f"uploads/{name}")
    return buf.getvalue()


def _row(d: dict[str, Any], cols: list[str]) -> tuple:
    return tuple(d.get(c) for c in cols)


def import_payload(payload: dict[str, Any], upload_files: dict[str, bytes] | None = None) -> dict[str, Any]:
    uid = int(payload.get("_uid"))
    if not isinstance(payload, dict) or "profiles" not in payload:
        raise HTTPException(status_code=400, detail="Not a valid Soma export file.")
    upload_files = upload_files or {}
    counts: dict[str, int] = {}
    with get_db() as conn:
        # Wipe this user's imported data (account + login stay untouched).
        for t in ("food_logs", "recipes", "food_favorites", "photos", "workout_sessions", "lift_baselines",
                  "plan_days", "reminders", "push_subscriptions", "programs", "station_cards",
                  "life_modes", "weekly_reviews", "body_logs", "daily_logs", "cardio_logs"):
            conn.execute(f"DELETE FROM {t} WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM foods WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM exercises WHERE user_id = ?", (uid,))

        # Profile
        prof = (payload.get("profiles") or [{}])[0]
        pcols = [c for c in prof if c not in ("user_id", "created_at")]
        if pcols:
            sets = ", ".join(f"{c} = ?" for c in pcols)
            conn.execute(f"UPDATE profiles SET {sets} WHERE user_id = ?", (*_row(prof, pcols), uid))
        counts["profile"] = 1

        # Exercises: map old ids -> current (seed by name, custom inserted)
        ex_map: dict[int, int] = {}
        existing_ex = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM exercises").fetchall()}
        for e in payload.get("exercises") or []:
            old_id = e.get("id")
            name = e.get("name")
            if not old_id or not name:
                continue
            if name in existing_ex:
                ex_map[int(old_id)] = int(existing_ex[name])
                continue
            cols = ["name", "muscle_group", "secondary", "equipment", "load_type", "increment_kg",
                    "is_compound", "cue", "machine_setup", "user_id"]
            cur = conn.execute(
                f"INSERT INTO exercises({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
                (*_row(e, cols[:-1]), uid),
            )
            new_id = int(cur.lastrowid)
            ex_map[int(old_id)] = new_id
            existing_ex[name] = new_id
        counts["exercises"] = len(ex_map)

        # Foods: map seed by name, insert custom
        food_map: dict[int, int] = {}
        seed_by_name = {r["name"]: r["id"] for r in conn.execute(
            "SELECT id, name FROM foods WHERE user_id IS NULL AND source = 'seed'").fetchall()}
        fcols = ["name", "brand", "category", "serving_name", "serving_g", "kcal", "protein", "carbs",
                 "fat", "fiber", "sugar", "sodium", "source", "barcode", "is_favorite"]
        for f in payload.get("foods") or []:
            old_id = f.get("id")
            if not old_id:
                continue
            if f.get("source") == "seed" and f.get("name") in seed_by_name:
                food_map[int(old_id)] = int(seed_by_name[f["name"]])
                continue
            vals = list(_row(f, fcols))
            # barcode is globally unique; drop it if it already belongs to another row
            if vals[13] and conn.execute("SELECT 1 FROM foods WHERE barcode = ?", (vals[13],)).fetchone():
                vals[13] = None
            if f.get("source") == "seed":
                vals[12] = "custom"
            cur = conn.execute(
                f"INSERT INTO foods({', '.join(fcols)}, user_id) VALUES ({', '.join('?' for _ in fcols)}, ?)",
                (*vals, uid),
            )
            food_map[int(old_id)] = int(cur.lastrowid)
        counts["foods"] = len(food_map)

        for fav in payload.get("food_favorites") or []:
            nf = food_map.get(int(fav.get("food_id") or 0))
            if nf:
                conn.execute("INSERT OR IGNORE INTO food_favorites(user_id, food_id) VALUES (?, ?)", (uid, nf))

        # Recipes (remap item food ids)
        recipe_map: dict[int, int] = {}
        rcols = ["name", "servings", "serving_name", "kcal", "protein", "carbs", "fat", "fiber"]
        for r in payload.get("recipes") or []:
            try:
                items = json.loads(r.get("items") or "[]")
            except (TypeError, ValueError):
                items = []
            for it in items:
                if isinstance(it, dict) and it.get("food_id") is not None:
                    it["food_id"] = food_map.get(int(it["food_id"]))
            cur = conn.execute(
                f"INSERT INTO recipes(user_id, items, {', '.join(rcols)}) VALUES (?, ?, {', '.join('?' for _ in rcols)})",
                (uid, json.dumps(items), *_row(r, rcols)),
            )
            recipe_map[int(r["id"])] = int(cur.lastrowid)
        counts["recipes"] = len(recipe_map)

        # Food logs
        lcols = ["date", "meal", "name", "quantity_g", "serving_label", "kcal", "protein", "carbs",
                 "fat", "fiber", "sugar", "sodium", "created_at"]
        for l in payload.get("food_logs") or []:
            old_f = l.get("food_id")
            new_f = food_map.get(int(old_f)) if old_f else None
            conn.execute(
                f"INSERT INTO food_logs(user_id, food_id, {', '.join(lcols)}) VALUES (?, ?, {', '.join('?' for _ in lcols)})",
                (uid, new_f, *_row(l, lcols)),
            )
        counts["food_logs"] = len(payload.get("food_logs") or [])

        # Simple user tables
        for table, cols in {
            "body_logs": ["date", "weight_kg", "waist_cm", "neck_cm", "chest_cm", "arm_cm", "forearm_cm",
                          "thigh_cm", "calf_cm", "hip_cm", "notes", "created_at"],
            "daily_logs": ["date", "steps", "water_ml", "sleep_hours", "sleep_quality", "soreness", "energy",
                           "mood", "stress", "creatine", "notes", "created_at"],
            "cardio_logs": ["date", "type", "duration_min", "distance_km", "incline_pct", "speed_kmh", "calories",
                            "avg_hr", "notes", "created_at"],
            "photos": ["date", "angle", "filename", "notes", "created_at"],
            "life_modes": ["mode", "start_date", "end_date", "note", "created_at"],
            "weekly_reviews": ["week_start", "wins", "change_text", "applied_action", "note", "created_at"],
        }.items():
            rows = payload.get(table) or []
            for row in rows:
                conn.execute(
                    f"INSERT INTO {table}(user_id, {', '.join(cols)}) VALUES (?, {', '.join('?' for _ in cols)})",
                    (uid, *_row(row, cols)),
                )
            counts[table] = len(rows)

        # Plan days + exercises
        day_map: dict[int, int] = {}
        for d in payload.get("plan_days") or []:
            cur = conn.execute(
                "INSERT INTO plan_days(user_id, weekday, name, focus, sort, rest) VALUES (?, ?, ?, ?, ?, ?)",
                (uid, d.get("weekday"), d.get("name"), d.get("focus") or "", d.get("sort") or 0, d.get("rest") or 0),
            )
            day_map[int(d["id"])] = int(cur.lastrowid)
        pcols = ["order_index", "sets", "rep_min", "rep_max", "target_rir", "rest_sec", "notes"]
        for pe in payload.get("plan_exercises") or []:
            nd = day_map.get(int(pe.get("plan_day_id") or 0))
            ne = ex_map.get(int(pe.get("exercise_id") or 0))
            if not nd or not ne:
                continue
            conn.execute(
                f"INSERT INTO plan_exercises(plan_day_id, exercise_id, {', '.join(pcols)}) VALUES (?, ?, {', '.join('?' for _ in pcols)})",
                (nd, ne, *_row(pe, pcols)),
            )
        counts["plan_days"] = len(day_map)

        for b in payload.get("lift_baselines") or []:
            ne = ex_map.get(int(b.get("exercise_id") or 0))
            if not ne:
                continue
            conn.execute(
                """INSERT INTO lift_baselines(user_id, exercise_id, weight_kg, reps, rir, created_at)
                   VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, exercise_id) DO UPDATE SET
                   weight_kg=excluded.weight_kg, reps=excluded.reps, rir=excluded.rir""",
                (uid, ne, b.get("weight_kg", 0), b.get("reps", 8), b.get("rir", 2), b.get("created_at")),
            )

        # Sessions + sets
        sess_map: dict[int, int] = {}
        scols = ["date", "name", "status", "started_at", "finished_at", "duration_min", "session_rpe", "notes"]
        for s in payload.get("workout_sessions") or []:
            nplan = day_map.get(int(s["plan_day_id"])) if s.get("plan_day_id") else None
            cur = conn.execute(
                f"INSERT INTO workout_sessions(user_id, plan_day_id, {', '.join(scols)}) VALUES (?, ?, {', '.join('?' for _ in scols)})",
                (uid, nplan, *_row(s, scols)),
            )
            sess_map[int(s["id"])] = int(cur.lastrowid)
        wcols = ["set_number", "weight_kg", "reps", "rir", "is_warmup", "target_weight", "target_reps", "notes", "created_at"]
        for ws in payload.get("workout_sets") or []:
            ns = sess_map.get(int(ws.get("session_id") or 0))
            ne = ex_map.get(int(ws.get("exercise_id") or 0))
            if not ns or not ne:
                continue
            conn.execute(
                f"INSERT INTO workout_sets(session_id, exercise_id, {', '.join(wcols)}) VALUES (?, ?, {', '.join('?' for _ in wcols)})",
                (ns, ne, *_row(ws, wcols)),
            )
        counts["workout_sessions"] = len(sess_map)

        # Reminders
        for r in payload.get("reminders") or []:
            conn.execute(
                """INSERT INTO reminders(user_id, key, label, time_hhmm, days_mask, enabled, message)
                   VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(user_id, key) DO UPDATE SET
                   label=excluded.label, time_hhmm=excluded.time_hhmm, days_mask=excluded.days_mask,
                   enabled=excluded.enabled, message=excluded.message""",
                (uid, r.get("key"), r.get("label"), r.get("time_hhmm"), r.get("days_mask", 127),
                 r.get("enabled", 1), r.get("message", "")),
            )
        for p in payload.get("push_subscriptions") or []:
            conn.execute(
                """INSERT INTO push_subscriptions(user_id, endpoint, p256dh, auth) VALUES (?, ?, ?, ?)
                   ON CONFLICT(endpoint) DO UPDATE SET user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth""",
                (uid, p.get("endpoint"), p.get("p256dh"), p.get("auth")),
            )

        prog = (payload.get("programs") or [None])[0]
        if prog:
            conn.execute(
                """INSERT INTO programs(user_id, name, start_date, block_weeks) VALUES (?, ?, ?, ?)
                   ON CONFLICT(user_id) DO UPDATE SET name=excluded.name, start_date=excluded.start_date,
                   block_weeks=excluded.block_weeks""",
                (uid, prog.get("name") or "12-Week Recomp Block", prog.get("start_date") or today_iso(),
                 prog.get("block_weeks") or 12),
            )

        for sc in payload.get("station_cards") or []:
            ne = ex_map.get(int(sc.get("exercise_id") or 0))
            if not ne:
                continue
            swap = ex_map.get(int(sc["swap_exercise_id"])) if sc.get("swap_exercise_id") else None
            conn.execute(
                """INSERT INTO station_cards(user_id, exercise_id, gym, machine_series, base_kg, increment_kg,
                     seat_setting, pad_setting, notes, pain_flag, pain_note, swap_exercise_id, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
                   ON CONFLICT(user_id, exercise_id) DO UPDATE SET
                     gym=excluded.gym, machine_series=excluded.machine_series, base_kg=excluded.base_kg,
                     increment_kg=excluded.increment_kg, seat_setting=excluded.seat_setting,
                     pad_setting=excluded.pad_setting, notes=excluded.notes, pain_flag=excluded.pain_flag,
                     pain_note=excluded.pain_note, swap_exercise_id=excluded.swap_exercise_id""",
                (uid, ne, sc.get("gym") or "Main gym", sc.get("machine_series") or "", sc.get("base_kg") or 0,
                 sc.get("increment_kg"), sc.get("seat_setting") or "", sc.get("pad_setting") or "",
                 sc.get("notes") or "", 1 if sc.get("pain_flag") else 0, sc.get("pain_note") or "", swap),
            )

        # Restore uploaded photos from the ZIP (safe basenames only).
        restored_photos = 0
        for name, data in upload_files.items():
            safe = Path(name).name
            if not safe or safe != name:
                continue
            if len(data) > 8 * 1024 * 1024:
                continue
            if not conn.execute("SELECT 1 FROM photos WHERE user_id = ? AND filename = ?", (uid, safe)).fetchone():
                continue
            config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            (config.UPLOAD_DIR / safe).write_bytes(data)
            restored_photos += 1
        counts["photos_restored"] = restored_photos

        if not conn.execute("SELECT 1 FROM programs WHERE user_id = ?", (uid,)).fetchone():
            seed_user(conn, uid)
    return {"ok": True, "imported": counts}


def read_import_file(filename: str, raw: bytes) -> tuple[dict[str, Any], dict[str, bytes]]:
    if len(raw) > 80 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Import file too large (max 80 MB).")
    name = (filename or "").lower()
    uploads: dict[str, bytes] = {}
    if name.endswith(".zip") or raw[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                names = zf.namelist()
                js = next((n for n in names if n.endswith("soma-export.json") or n == "export.json"), None)
                if not js:
                    raise HTTPException(status_code=400, detail="ZIP is missing soma-export.json")
                payload = json.loads(zf.read(js).decode("utf-8"))
                for n in names:
                    if n.startswith("uploads/") and not n.endswith("/"):
                        base = n.split("/", 1)[1]
                        if base and "/" not in base and base not in (".", ".."):
                            info = zf.getinfo(n)
                            if info.file_size <= 8 * 1024 * 1024:
                                uploads[base] = zf.read(n)
        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="Invalid ZIP file")
    else:
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(status_code=400, detail="File is not valid JSON or ZIP")
    if not isinstance(payload, dict) or "profiles" not in payload:
        raise HTTPException(status_code=400, detail="Not a valid Soma export file.")
    return payload, uploads
