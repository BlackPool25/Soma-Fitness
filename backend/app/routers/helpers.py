"""Shared small helpers for routers."""
from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from .. import config


def local_tz() -> ZoneInfo:
    try:
        return ZoneInfo(config.TIMEZONE)
    except Exception:
        return ZoneInfo("UTC")


def now_local() -> datetime:
    return datetime.now(local_tz())


def today_iso() -> str:
    return now_local().date().isoformat()


def parse_date(s: str | None) -> str:
    if not s:
        return today_iso()
    try:
        return date.fromisoformat(str(s)[:10]).isoformat()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date, use YYYY-MM-DD")


def loads_json(v: Any, default: Any = None) -> Any:
    if v is None:
        return default
    if isinstance(v, (list, dict)):
        return v
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return default


def row_dict(row: Any) -> dict[str, Any]:
    return dict(row) if row is not None else None


def rows_dict(rows: list[Any]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


def get_profile(conn: Any, user_id: int) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Profile missing")
    d = dict(row)
    d["training_days"] = loads_json(d.get("training_days"), [0, 1, 3, 4, 5])
    return d
