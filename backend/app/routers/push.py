"""Push subscription, reminders and notification test endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_db
from ..security import current_user
from ..services import push as push_service

router = APIRouter(prefix="/api", tags=["push"])


class SubscriptionKeys(BaseModel):
    p256dh: str
    auth: str


class SubscribePayload(BaseModel):
    endpoint: str
    keys: SubscriptionKeys


class UnsubscribePayload(BaseModel):
    endpoint: str


@router.get("/push/public-key")
def push_public_key(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM push_subscriptions WHERE user_id = ?", (user["id"],)).fetchone()["c"]
    return {
        "public_key": push_service.public_key(),
        "subscriptions": count,
        "vapid_sub": push_service.config.VAPID_SUB,
    }


@router.post("/push/subscribe")
def subscribe(payload: SubscribePayload, user: dict = Depends(current_user)) -> dict:
    if len(payload.endpoint) > 2000:
        raise HTTPException(status_code=400, detail="Invalid subscription endpoint")
    with get_db() as conn:
        conn.execute(
            """INSERT INTO push_subscriptions(user_id, endpoint, p256dh, auth) VALUES (?, ?, ?, ?)
               ON CONFLICT(endpoint) DO UPDATE SET user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth""",
            (user["id"], payload.endpoint, payload.keys.p256dh, payload.keys.auth),
        )
        count = conn.execute("SELECT COUNT(*) AS c FROM push_subscriptions WHERE user_id = ?", (user["id"],)).fetchone()["c"]
    return {"ok": True, "subscriptions": count}


@router.post("/push/unsubscribe")
def unsubscribe(payload: UnsubscribePayload, user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        conn.execute("DELETE FROM push_subscriptions WHERE endpoint = ? AND user_id = ?", (payload.endpoint, user["id"]))
    return {"ok": True}


@router.post("/push/test")
def push_test(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        result = push_service.send_to_user(
            conn, user["id"],
            {"title": "OSMIUM connected", "body": "Notifications are live. Your reminders will arrive here.", "url": "/", "tag": "osmium-test"},
        )
    return result


@router.get("/reminders")
def get_reminders(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM reminders WHERE user_id = ? ORDER BY time_hhmm", (user["id"],)).fetchall()
    return {"reminders": [dict(r) for r in rows]}


class ReminderUpdate(BaseModel):
    label: str | None = None
    time_hhmm: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days_mask: int | None = Field(default=None, ge=0, le=127)
    enabled: int | None = Field(default=None, ge=0, le=1)
    message: str | None = None


@router.put("/reminders/{reminder_id}")
def update_reminder(reminder_id: int, payload: ReminderUpdate, user: dict = Depends(current_user)) -> dict:
    updates = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="Nothing to update")
    with get_db() as conn:
        row = conn.execute("SELECT id FROM reminders WHERE id = ? AND user_id = ?", (reminder_id, user["id"])).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Reminder not found")
        cols = ", ".join(f"{k} = ?" for k in updates)
        conn.execute(f"UPDATE reminders SET {cols} WHERE id = ?", (*updates.values(), reminder_id))
        out = conn.execute("SELECT * FROM reminders WHERE id = ?", (reminder_id,)).fetchone()
    return {"reminder": dict(out)}
