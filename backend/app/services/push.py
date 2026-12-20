"""Web Push (VAPID) + reminder scheduler."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from .. import config
from ..db import get_db

log = logging.getLogger("soma.push")


def _key_paths() -> tuple[Path, Path]:
    config.ensure_dirs()
    return config.DATA_DIR / "vapid_private.pem", config.DATA_DIR / "vapid_public.txt"


def ensure_vapid_keys() -> str:
    """Generate (once) or load the VAPID keypair, returning the URL-safe public key."""
    priv_path, pub_path = _key_paths()
    if not priv_path.exists():
        private_key = ec.generate_private_key(ec.SECP256R1())
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        priv_path.write_bytes(pem)
        try:
            priv_path.chmod(0o600)
        except OSError:
            pass
        raw_pub = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        pub_b64 = base64.urlsafe_b64encode(raw_pub).decode().rstrip("=")
        pub_path.write_text(pub_b64)
    return pub_path.read_text().strip()


def public_key() -> str:
    return ensure_vapid_keys()


def _send_one(sub: dict, payload: dict) -> str:
    """Return 'ok', 'gone' or 'error'."""
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        log.warning("pywebpush not installed; cannot send push")
        return "error"
    priv_path, _ = _key_paths()
    sub_info = {"endpoint": sub["endpoint"], "keys": {"p256dh": sub["p256dh"], "auth": sub["auth"]}}
    try:
        webpush(
            subscription_info=sub_info,
            data=json.dumps(payload),
            vapid_private_key=str(priv_path),
            vapid_claims={"sub": config.VAPID_SUB},
            timeout=10,
        )
        return "ok"
    except WebPushException as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status in (404, 410):
            return "gone"
        log.warning("push failed (%s): %s", status, exc)
        return "error"
    except Exception as exc:  # noqa: BLE001
        log.warning("push error: %s", exc)
        return "error"


def send_to_user(conn: sqlite3.Connection, user_id: int, payload: dict) -> dict:
    subs = conn.execute("SELECT * FROM push_subscriptions WHERE user_id = ?", (user_id,)).fetchall()
    sent = failed = 0
    for sub in subs:
        result = _send_one(dict(sub), payload)
        if result == "ok":
            sent += 1
        elif result == "gone":
            conn.execute("DELETE FROM push_subscriptions WHERE id = ?", (sub["id"],))
        else:
            failed += 1
    return {"sent": sent, "failed": failed, "subscriptions": len(subs)}


def due_reminders(conn: sqlite3.Connection, now: datetime, catchup_minutes: int) -> list[dict]:
    """Reminders due today inside the catch-up window and not yet sent."""
    weekday = now.weekday()
    now_min = now.hour * 60 + now.minute
    rows = conn.execute(
        """SELECT r.*, u.id AS uid FROM reminders r JOIN users u ON u.id = r.user_id
           WHERE r.enabled = 1 AND ((r.days_mask >> ?) & 1) = 1""",
        (weekday,),
    ).fetchall()
    due: list[dict] = []
    for r in rows:
        try:
            hh, mm = [int(x) for x in str(r["time_hhmm"]).split(":")[:2]]
        except (ValueError, TypeError):
            continue
        sched = hh * 60 + mm
        if sched <= now_min <= sched + max(0, catchup_minutes):
            due.append(dict(r))
    return due


async def scheduler_tick() -> None:
    try:
        tz = ZoneInfo(config.TIMEZONE)
    except Exception:
        tz = ZoneInfo("UTC")
    now = datetime.now(ZoneInfo("UTC")).astimezone(tz)
    day = now.strftime("%Y-%m-%d")
    # A short stall/restart shouldn't silently drop a reminder: send anything still
    # inside a catch-up window and dedupe by reminder + calendar day.
    window = int(os.getenv("SOMA_REMINDER_CATCHUP_MINUTES", "120"))
    with get_db() as conn:
        for r in due_reminders(conn, now, window):
            k = f"push:{r['id']}:{day}:{r['time_hhmm']}"
            if conn.execute("SELECT 1 FROM ai_cache WHERE cache_key = ?", (k,)).fetchone():
                continue
            payload = {
                "title": r["label"], "body": r["message"] or r["label"],
                "url": "/", "tag": f"soma-{r['key']}",
            }
            result = send_to_user(conn, r["uid"], payload)
            if result.get("sent", 0) > 0:
                conn.execute("INSERT OR IGNORE INTO ai_cache(cache_key, payload) VALUES (?, ?)", (k, json.dumps(result)))


async def reminder_loop() -> None:
    while True:
        try:
            await scheduler_tick()
        except Exception as exc:  # noqa: BLE001
            log.warning("scheduler error: %s", exc)
        await asyncio.sleep(20)
