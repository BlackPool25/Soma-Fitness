"""Soma API + SPA server."""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from . import config
from .db import get_db, init_db
from .routers import ai, auth, body, cardio, daily, dashboard, insights, labs, nutrition, profile, program, push, workouts
from .security import current_user
from .services.push import reminder_loop
from .services.seed import ensure_catalog, seed_user

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("soma")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with get_db() as conn:
        ensure_catalog(conn)
        for u in conn.execute("SELECT id FROM users").fetchall():
            seed_user(conn, u["id"])
    task = None
    if os.getenv("SOMA_DISABLE_SCHEDULER", "0") != "1":
        task = asyncio.create_task(reminder_loop())
    log.info("Soma ready. data=%s ollama=%s", config.DATA_DIR, config.OLLAMA_URL)
    try:
        yield
    finally:
        if task:
            task.cancel()


app = FastAPI(title="Soma", version="1.2.10", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:8642", "http://127.0.0.1:8642"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Compress JSON/JS/CSS/SVG responses over the LAN and tunnel (Cloudflare + local browsers).
app.add_middleware(GZipMiddleware, minimum_size=800)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(self), geolocation=(), microphone=()")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


for r in (auth.router, profile.router, nutrition.router, workouts.router, body.router, cardio.router, daily.router,
          dashboard.router, insights.router, program.router, labs.router, ai.router, push.router):
    app.include_router(r)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "service": "soma", "version": "1.2.10"}


config.ensure_dirs()


@app.get("/uploads/{filename}")
def serve_upload(filename: str, user: dict = Depends(current_user)):
    """Progress photos are private: only serve files owned by the signed-in user."""
    if not filename or Path(filename).name != filename:
        raise HTTPException(status_code=404, detail="Not found")
    with get_db() as conn:
        row = conn.execute("SELECT id FROM photos WHERE filename = ? AND user_id = ?", (filename, user["id"])).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Not found")
    path = (config.UPLOAD_DIR / filename).resolve()
    try:
        path.relative_to(config.UPLOAD_DIR.resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="Not found")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(path, headers={"Cache-Control": "private, max-age=3600"})


DIST = config.FRONTEND_DIST


@app.get("/{full_path:path}")
def spa(full_path: str):
    if full_path.startswith("api/") or full_path == "api":
        raise HTTPException(status_code=404, detail="Not found")
    # static file from the built frontend if it exists
    if DIST.exists():
        candidate = (DIST / full_path).resolve()
        try:
            candidate.relative_to(DIST.resolve())
            if full_path and candidate.is_file():
                if full_path.startswith("assets/"):
                    # Vite emits content-hashed filenames: cache them forever.
                    return FileResponse(candidate, headers={"Cache-Control": "public, max-age=31536000, immutable"})
                if full_path == "sw.js":
                    return FileResponse(candidate, headers={"Cache-Control": "no-cache"})
                if full_path.startswith("icons/") or full_path == "manifest.webmanifest":
                    return FileResponse(candidate, headers={"Cache-Control": "public, max-age=86400"})
                return FileResponse(candidate, headers={"Cache-Control": "no-cache"})
        except ValueError:
            pass
        index = DIST / "index.html"
        if index.is_file():
            return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Soma frontend not built yet. Run the frontend build."}, status_code=503)
