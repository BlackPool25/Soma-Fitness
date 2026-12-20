"""Database seeding: global food/exercise catalog + per-user plan and defaults."""
from __future__ import annotations

import sqlite3
from datetime import date

from ..routers.helpers import today_iso
from .foods_seed import FOODS
from .plan_seed import DEFAULT_REMINDERS, EXERCISES, PLAN


def ensure_catalog(conn: sqlite3.Connection) -> None:
    for name, category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium in FOODS:
        cur = conn.execute(
            """UPDATE foods SET category=?, serving_name=?, serving_g=?, kcal=?, protein=?, carbs=?, fat=?,
               fiber=?, sugar=?, sodium=?
               WHERE name = ? AND source = 'seed' AND user_id IS NULL""",
            (category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium, name),
        )
        if cur.rowcount == 0:
            conn.execute(
                """INSERT INTO foods(name, category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'seed')""",
                (name, category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium),
            )
    # Upsert seed exercises so corrected machine names, cues and load types reach existing installs.
    conn.executemany(
        """INSERT INTO exercises(name, muscle_group, secondary, equipment, load_type, increment_kg, is_compound, cue, machine_setup)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(name) DO UPDATE SET
             muscle_group=excluded.muscle_group, secondary=excluded.secondary, equipment=excluded.equipment,
             load_type=excluded.load_type, increment_kg=excluded.increment_kg, is_compound=excluded.is_compound,
             cue=excluded.cue, machine_setup=excluded.machine_setup
           WHERE exercises.user_id IS NULL""",
        EXERCISES,
    )
    # One-time plan refresh for the corrected, balanced Life Fitness volume template.
    has_meta = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone()
    if has_meta:
        row = conn.execute("SELECT value FROM meta WHERE key = 'plan_seed_version'").fetchone()
        if not row or row["value"] != "2":
            for u in conn.execute("SELECT id FROM users").fetchall():
                if conn.execute("SELECT COUNT(*) AS c FROM plan_days WHERE user_id = ?", (u["id"],)).fetchone()["c"]:
                    reseed_plan(conn, u["id"])
            conn.execute(
                "INSERT INTO meta(key, value) VALUES ('plan_seed_version', '2') ON CONFLICT(key) DO UPDATE SET value = excluded.value"
            )


def _insert_plan(conn: sqlite3.Connection, user_id: int) -> None:
    ex_rows = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM exercises WHERE user_id IS NULL")}
    for day in PLAN:
        cursor = conn.execute(
            "INSERT INTO plan_days(user_id, weekday, name, focus, sort, rest) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, day["weekday"], day["name"], day["focus"], day["weekday"], 1 if day.get("rest") else 0),
        )
        plan_day_id = cursor.lastrowid
        for idx, (ex_name, sets, rmin, rmax, rir, rest, notes) in enumerate(day["exercises"]):
            ex_id = ex_rows.get(ex_name)
            if not ex_id:
                continue
            conn.execute(
                """INSERT INTO plan_exercises(plan_day_id, exercise_id, order_index, sets, rep_min, rep_max, target_rir, rest_sec, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (plan_day_id, ex_id, idx, sets, rmin, rmax, rir, rest, notes),
            )


def reseed_plan(conn: sqlite3.Connection, user_id: int) -> None:
    """Replace a user's plan days with the current PLAN template (keeps logged history)."""
    conn.execute("DELETE FROM plan_days WHERE user_id = ?", (user_id,))
    _insert_plan(conn, user_id)


def seed_user(conn: sqlite3.Connection, user_id: int) -> None:
    """Create profile defaults, copy the plan template, program and reminders. Idempotent."""
    conn.execute("INSERT OR IGNORE INTO profiles(user_id) VALUES (?)", (user_id,))
    has_plan = conn.execute("SELECT COUNT(*) AS c FROM plan_days WHERE user_id = ?", (user_id,)).fetchone()["c"]
    if has_plan == 0:
        _insert_plan(conn, user_id)
    conn.execute(
        "INSERT OR IGNORE INTO programs(user_id, name, start_date, block_weeks) VALUES (?, '12-Week Recomp Block', ?, 12)",
        (user_id, today_iso()),
    )
    for key, label, time_hhmm, days_mask, message in DEFAULT_REMINDERS:
        conn.execute(
            """INSERT OR IGNORE INTO reminders(user_id, key, label, time_hhmm, days_mask, enabled, message)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            (user_id, key, label, time_hhmm, days_mask, message),
        )
