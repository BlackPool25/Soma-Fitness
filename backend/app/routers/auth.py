"""Auth: single-user instance with email + password and long-lived cookie sessions."""
from __future__ import annotations

import re
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from ..db import get_db
from ..security import (
    clear_session_cookie,
    create_session,
    current_user,
    delete_session,
    hash_password,
    set_session_cookie,
    verify_password,
    COOKIE_NAME,
)
from ..services.seed import seed_user

router = APIRouter(prefix="/api/auth", tags=["auth"])

_failures: dict[str, list[float]] = defaultdict(list)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Credentials(BaseModel):
    email: str
    password: str


def _client_key(request: Request) -> str:
    fwd = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "")
    return (fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "local"))


def _check_rate(key: str) -> None:
    now = time.time()
    recent = [t for t in _failures[key] if now - t < 300]
    _failures[key] = recent
    if len(recent) >= 8:
        raise HTTPException(status_code=429, detail="Too many attempts. Wait a few minutes and try again.")


@router.get("/status")
def status(request: Request) -> dict:
    with get_db() as conn:
        has_user = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] > 0
        authed = False
        user = None
        token = request.cookies.get(COOKIE_NAME)
        if token and has_user:
            try:
                u = current_user(request)
                authed = True
                user = u
            except HTTPException:
                authed = False
    return {"has_user": has_user, "authenticated": authed, "user": user}


@router.post("/register")
def register(payload: Credentials, request: Request, response: Response) -> dict:
    email = payload.email.strip().lower()
    if not _EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    if len(payload.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters.")
    with get_db() as conn:
        has_user = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"] > 0
        if has_user:
            raise HTTPException(status_code=403, detail="This OSMIUM instance is already claimed. Sign in instead.")
        cur = conn.execute(
            "INSERT INTO users(email, password_hash) VALUES (?, ?)",
            (email, hash_password(payload.password)),
        )
        user_id = cur.lastrowid
        seed_user(conn, user_id)
    token = create_session(user_id)
    set_session_cookie(response, token)
    return {"user": {"id": user_id, "email": email}}


@router.post("/login")
def login(payload: Credentials, request: Request, response: Response) -> dict:
    key = _client_key(request)
    _check_rate(key)
    email = payload.email.strip().lower()
    with get_db() as conn:
        row = conn.execute("SELECT id, email, password_hash FROM users WHERE email = ?", (email,)).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        _failures[key].append(time.time())
        raise HTTPException(status_code=401, detail="Wrong email or password.")
    _failures[key].clear()
    token = create_session(row["id"])
    set_session_cookie(response, token)
    return {"user": {"id": row["id"], "email": row["email"]}}


@router.post("/logout")
def logout(request: Request, response: Response) -> dict:
    delete_session(request.cookies.get(COOKIE_NAME))
    clear_session_cookie(response)
    return {"ok": True}


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password")
def change_password(payload: PasswordChange, user: dict = Depends(current_user)) -> dict:
    if len(payload.new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters.")
    with get_db() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not row or not verify_password(payload.current_password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Current password is incorrect.")
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(payload.new_password), user["id"]))
    return {"ok": True}


@router.get("/me")
def me(user: dict = Depends(current_user)) -> dict:
    with get_db() as conn:
        profile = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user["id"],)).fetchone()
    return {"user": user, "profile": dict(profile) if profile else None}
