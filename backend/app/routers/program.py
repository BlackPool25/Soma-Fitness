"""Program block status endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ..db import get_db
from ..security import current_user
from ..services.program import program_status
from .helpers import parse_date, today_iso

router = APIRouter(prefix="/api/program", tags=["program"])


@router.get("")
def get_program(date: str | None = None, user: dict = Depends(current_user)) -> dict:
    day = parse_date(date or today_iso())
    with get_db() as conn:
        status = program_status(conn, user["id"], day)
    if not status:
        return {"program": None}
    return {"date": day, **status}


class ProgramUpdate(BaseModel):
    name: str | None = None
    start_date: str | None = None
    block_weeks: int | None = None


@router.put("")
def update_program(payload: ProgramUpdate, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM programs WHERE user_id = ?", (user["id"],)).fetchone()
        if not row:
            from datetime import date
            conn.execute(
                "INSERT INTO programs(user_id, name, start_date, block_weeks) VALUES (?, ?, ?, ?)",
                (user["id"], payload.name or "12-Week Recomp Block", payload.start_date or date.today().isoformat(), payload.block_weeks or 12),
            )
        else:
            updates = {}
            if payload.name:
                updates["name"] = payload.name[:100]
            if payload.start_date:
                updates["start_date"] = parse_date(payload.start_date)
            if payload.block_weeks:
                updates["block_weeks"] = max(4, min(52, payload.block_weeks))
            if updates:
                cols = ", ".join(f"{k} = ?" for k in updates)
                conn.execute(f"UPDATE programs SET {cols} WHERE user_id = ?", (*updates.values(), user["id"]))
        status = program_status(conn, user["id"], today_iso())
    return {"program": status}
