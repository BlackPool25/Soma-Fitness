"""Database seeding: global food/exercise catalog + per-user plan and defaults."""
from __future__ import annotations

import sqlite3
from datetime import date

from .foods_seed import FOODS
from .plan_seed import DEFAULT_REMINDERS, EXERCISES, PLAN


def ensure_catalog(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) AS c FROM foods WHERE source = 'seed'").fetchone()["c"]
    if count == 0:
        conn.executemany(
            """INSERT INTO foods(name, category, serving_name, serving_g, kcal, protein, carbs, fat, fiber, sugar, sodium, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'seed')""",
            FOODS,
        )
    # Idempotent per-name upsert so the library expands on existing installs too.
    conn.executemany(
        """INSERT OR IGNORE INTO exercises(name, muscle_group, secondary, equipment, load_type, increment_kg, is_compound, cue, machine_setup)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        EXERCISES,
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
        (user_id, date.today().isoformat()),
    )
    for key, label, time_hhmm, days_mask, message in DEFAULT_REMINDERS:
        conn.execute(
            """INSERT OR IGNORE INTO reminders(user_id, key, label, time_hhmm, days_mask, enabled, message)
               VALUES (?, ?, ?, ?, ?, 1, ?)""",
            (user_id, key, label, time_hhmm, days_mask, message),
        )
