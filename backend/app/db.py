"""SQLite helpers. One connection per request, row factory for dict-like rows."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from . import config

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def connect() -> sqlite3.Connection:
    config.ensure_dirs()
    conn = sqlite3.connect(config.DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")  # durable enough with WAL + daily backups; much faster writes
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA temp_store = MEMORY")
    conn.execute("PRAGMA cache_size = -20000")  # ~20 MB page cache for this single-user DB
    conn.execute("PRAGMA mmap_size = 134217728")
    return conn


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    config.ensure_dirs()
    with get_db() as conn:
        _migrate(conn)  # pre-add columns so schema.sql indexes on them succeed on existing DBs
        conn.executescript(SCHEMA_PATH.read_text())
        _migrate(conn)


def _migrate(conn: sqlite3.Connection) -> None:
    """Small forward-only migrations for existing named volumes (idempotent)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(cardio_logs)").fetchall()}
    if cols and "speed_kmh" not in cols:
        conn.execute("ALTER TABLE cardio_logs ADD COLUMN speed_kmh REAL")
    set_cols = {r["name"] for r in conn.execute("PRAGMA table_info(workout_sets)").fetchall()}
    if set_cols and "client_id" not in set_cols:
        conn.execute("ALTER TABLE workout_sets ADD COLUMN client_id TEXT")
    if set_cols or "client_id" in set_cols:
        try:
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_workout_sets_client_id "
                "ON workout_sets(client_id) WHERE client_id IS NOT NULL"
            )
        except sqlite3.IntegrityError:
            pass  # pre-existing duplicate client_ids: leave unindexed rather than fail boot
    log_cols = {r["name"] for r in conn.execute("PRAGMA table_info(food_logs)").fetchall()}
    if log_cols and "recipe_id" not in log_cols:
        conn.execute("ALTER TABLE food_logs ADD COLUMN recipe_id INTEGER REFERENCES recipes(id) ON DELETE SET NULL")
    # New tables added after v1.1 are created by executescript(schema.sql) before this.
    conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
