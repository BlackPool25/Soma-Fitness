"""Life-mode lookup (exam / fest / travel / sick grace periods)."""
from __future__ import annotations

from typing import Any

LIFE_MODES = {"normal", "exam", "fest", "travel", "sick"}
MODE_LABELS = {
    "normal": "Normal",
    "exam": "Exam mode",
    "fest": "Fest / holiday mode",
    "travel": "Travel mode",
    "sick": "Sick / recovery mode",
}


def active_life_mode(conn: Any, uid: int, day: str) -> dict[str, Any] | None:
    try:
        row = conn.execute(
            """SELECT * FROM life_modes WHERE user_id = ? AND start_date <= ?
               AND (end_date IS NULL OR end_date >= ?) ORDER BY id DESC LIMIT 1""",
            (uid, day, day),
        ).fetchone()
    except Exception:
        return None
    if not row:
        return None
    d = dict(row)
    if (d.get("mode") or "normal") == "normal":
        return None
    d["label"] = MODE_LABELS.get(d.get("mode", "normal"), d.get("mode", "Normal"))
    return d
