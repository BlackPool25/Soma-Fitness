"""Runtime configuration for OSMIUM."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(os.getenv("OSMIUM_BASE_DIR", Path(__file__).resolve().parents[2]))
DATA_DIR = Path(os.getenv("OSMIUM_DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = Path(os.getenv("OSMIUM_DB_PATH", str(DATA_DIR / "osmium.db")))
FRONTEND_DIST = Path(os.getenv("OSMIUM_FRONTEND_DIST", str(BASE_DIR / "frontend" / "dist")))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_TEXT_MODEL = os.getenv("OLLAMA_TEXT_MODEL", "qwen3.5:4b")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "qwen3-vl:8b-instruct")

COOKIE_SECURE = os.getenv("OSMIUM_COOKIE_SECURE", "0") == "1"
SESSION_DAYS = int(os.getenv("OSMIUM_SESSION_DAYS", "180"))
VAPID_SUB = os.getenv("OSMIUM_VAPID_SUB", "mailto:osmium@localhost")
TIMEZONE = os.getenv("OSMIUM_TZ", "Asia/Kolkata")


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
