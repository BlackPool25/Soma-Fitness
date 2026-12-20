#!/usr/bin/env python3
"""OSMIUM backup, rotation, verification and restore utility (stdlib only).

Runs as a short-lived container (same image as the app, non-root) from
scripts/backup-now.sh or the host backup timer. It uses SQLite's online backup
API for a consistent snapshot while the app is writing, stores a compressed
tar.gz containing the database snapshot, uploads, VAPID keys and a manifest,
then rotates to a small set of daily / weekly / monthly archives.

Usage:
  python backup.py --once                # create one backup + prune (normal use)
  python backup.py --loop                # optional standalone scheduler
  python backup.py --list                # list archives
  python backup.py --verify [latest|FILE]
  python backup.py --restore [latest|FILE] [--force]
  python backup.py --prune               # apply retention to existing archives
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATA_DIR = Path(os.getenv("OSMIUM_DATA_DIR", "/app/data"))
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", "/backups"))
DB_NAME = "osmium.db"
PREFIX = "osmium-backup-"
SUFFIX = ".tar.gz"
KEEP_DAILY = int(os.getenv("BACKUP_KEEP_DAILY", "7"))
KEEP_WEEKLY = int(os.getenv("BACKUP_KEEP_WEEKLY", "4"))
KEEP_MONTHLY = int(os.getenv("BACKUP_KEEP_MONTHLY", "2"))
BACKUP_HOUR = int(os.getenv("BACKUP_HOUR", "3"))
BACKUP_MINUTE = int(os.getenv("BACKUP_MINUTE", "30"))
APP_VERSION = "1.0.0"


def log(msg: str) -> None:
    print(f"[backup {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def _tz():
    try:
        return ZoneInfo(os.getenv("OSMIUM_TZ", "Asia/Kolkata"))
    except Exception:
        return ZoneInfo("UTC")


def _now() -> datetime:
    return datetime.now(_tz())


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _archives() -> list[Path]:
    if not BACKUP_DIR.exists():
        return []
    return sorted(BACKUP_DIR.glob(f"{PREFIX}*{SUFFIX}"), key=lambda p: p.name)


def _resolve_archive(ref: str | None) -> Path:
    files = _archives()
    if not files:
        raise SystemExit("No backups found in " + str(BACKUP_DIR))
    if not ref or ref == "latest":
        return files[-1]
    p = Path(ref)
    if p.is_file():
        return p
    p = BACKUP_DIR / ref
    if p.is_file():
        return p
    matches = [f for f in files if ref in f.name]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise SystemExit(f"Backup not found: {ref}")
    raise SystemExit(f"Ambiguous backup reference: {ref}")


def _table_counts(db_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        for table in ("users", "foods", "food_logs", "body_logs", "workout_sessions", "workout_sets", "cardio_logs", "daily_logs", "photos"):
            try:
                counts[table] = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            except sqlite3.Error:
                counts[table] = 0
        conn.close()
    except sqlite3.Error:
        pass
    return counts


def create_backup(label: str = "manual") -> Path:
    """Create a consistent, compressed backup archive and return its path."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    db_path = DATA_DIR / DB_NAME
    if not db_path.exists():
        raise SystemExit(f"Database not found at {db_path}")
    now = _now()
    tmp = Path(tempfile.mkdtemp(prefix="osmium-backup-"))
    try:
        snap = tmp / DB_NAME
        # SQLite online backup API: safe while the app is running (WAL aware).
        src = sqlite3.connect(str(db_path), timeout=30)
        dst = sqlite3.connect(str(snap))
        with dst:
            src.backup(dst)
        dst.close()
        src.close()
        # Integrity check on the snapshot
        chk = sqlite3.connect(f"file:{snap}?mode=ro", uri=True)
        verdict = chk.execute("PRAGMA integrity_check").fetchone()[0]
        chk.close()
        if verdict != "ok":
            raise SystemExit(f"Snapshot integrity check failed: {verdict}")
        db_sha = _sha256_file(snap)
        counts = _table_counts(snap)

        uploads_src = DATA_DIR / "uploads"
        uploads_dst = tmp / "uploads"
        uploads_files = 0
        if uploads_src.is_dir():
            shutil.copytree(uploads_src, uploads_dst, dirs_exist_ok=True)
            uploads_files = sum(1 for _ in uploads_dst.rglob("*") if _.is_file())
        else:
            uploads_dst.mkdir(parents=True, exist_ok=True)

        manifest = {
            "app": "OSMIUM",
            "version": APP_VERSION,
            "created_at": now.isoformat(),
            "label": label,
            "db_file": DB_NAME,
            "db_bytes": snap.stat().st_size,
            "db_sha256": db_sha,
            "integrity_check": verdict,
            "uploads_files": uploads_files,
            "counts": counts,
            "retention": {"daily": KEEP_DAILY, "weekly": KEEP_WEEKLY, "monthly": KEEP_MONTHLY},
        }
        (tmp / "manifest.json").write_text(json.dumps(manifest, indent=2))

        filename = f"{PREFIX}{now.strftime('%Y-%m-%d_%H%M%S')}{SUFFIX}"
        final_path = BACKUP_DIR / filename
        partial = BACKUP_DIR / (filename + ".part")
        # Explicit gzip compression level 6: good balance for DB + uploads.
        with tarfile.open(partial, "w:gz", compresslevel=6) as tf:
            tf.add(snap, arcname=DB_NAME)
            tf.add(tmp / "manifest.json", arcname="manifest.json")
            for p in sorted(uploads_dst.rglob("*")):
                if p.is_file():
                    tf.add(p, arcname=str(Path("uploads") / p.relative_to(uploads_dst)))
            for extra in ("vapid_private.pem", "vapid_public.txt"):
                src_extra = DATA_DIR / extra
                if src_extra.is_file():
                    tf.add(src_extra, arcname=extra)
        os.replace(partial, final_path)
        try:
            final_path.chmod(0o600)
        except OSError:
            pass
        log(f"created {filename} ({final_path.stat().st_size / 1024:.1f} KB compressed, db {snap.stat().st_size / 1024:.1f} KB, sha {db_sha[:12]}…)")
        return final_path
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def prune_backups() -> list[str]:
    """Keep only a few regular backups: daily / weekly / monthly buckets."""
    files = _archives()
    if not files:
        return []
    newest_first = list(reversed(files))
    keep: set[Path] = set()

    def _parse(p: Path) -> datetime:
        # Filename prefix is in local tz; parse naive and treat as local for bucketing.
        stem = p.name[len(PREFIX):-len(SUFFIX)]
        return datetime.strptime(stem, "%Y-%m-%d_%H%M%S")

    # Always keep the newest archive
    keep.add(newest_first[0])
    # Daily: newest archive for each of the last N distinct days
    seen_days: set[str] = set()
    for p in newest_first:
        if len(seen_days) >= KEEP_DAILY:
            break
        d = _parse(p)
        if d.strftime("%Y-%m-%d") not in seen_days and d.date() >= (_now().date() - timedelta(days=KEEP_DAILY + 1)):
            seen_days.add(d.strftime("%Y-%m-%d"))
            keep.add(p)
    # Weekly: newest archive for each of the last N ISO weeks
    seen_weeks: set[tuple[int, int]] = set()
    for p in newest_first:
        if len(seen_weeks) >= KEEP_WEEKLY:
            break
        iso = _parse(p).isocalendar()
        wk = (iso[0], iso[1])
        if wk not in seen_weeks:
            seen_weeks.add(wk)
            keep.add(p)
    # Monthly: newest archive for each of the last N months
    seen_months: set[str] = set()
    for p in newest_first:
        if len(seen_months) >= KEEP_MONTHLY:
            break
        m = _parse(p).strftime("%Y-%m")
        if m not in seen_months:
            seen_months.add(m)
            keep.add(p)
    removed: list[str] = []
    for p in files:
        if p not in keep:
            try:
                p.unlink()
                removed.append(p.name)
            except OSError as exc:
                log(f"could not remove {p.name}: {exc}")
    if removed:
        log(f"rotated out {len(removed)} old archive(s): {', '.join(removed)}; keeping {len(keep)}")
    return removed


def _inspect_archive(path: Path) -> tuple[dict, Path]:
    """Extract archive into a temp dir; verify manifest and DB hash/integrity."""
    tmp = Path(tempfile.mkdtemp(prefix="osmium-verify-"))
    try:
        with tarfile.open(path, "r:gz") as tf:
            members = tf.getmembers()
            for m in members:
                # Path traversal guard
                target = (tmp / m.name).resolve()
                if not str(target).startswith(str(tmp.resolve())):
                    raise SystemExit(f"Unsafe path in archive: {m.name}")
            tf.extractall(tmp, filter="data")
        manifest_path = tmp / "manifest.json"
        db_path = tmp / DB_NAME
        if not manifest_path.is_file() or not db_path.is_file():
            raise SystemExit("Archive missing manifest or database")
        manifest = json.loads(manifest_path.read_text())
        actual_sha = _sha256_file(db_path)
        if manifest.get("db_sha256") and actual_sha != manifest["db_sha256"]:
            raise SystemExit("Database SHA-256 does not match manifest")
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        verdict = conn.execute("PRAGMA integrity_check").fetchone()[0]
        conn.close()
        if verdict != "ok":
            raise SystemExit(f"SQLite integrity check failed: {verdict}")
        return manifest, tmp
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def verify_backup(ref: str | None) -> None:
    path = _resolve_archive(ref)
    manifest, tmp = _inspect_archive(path)
    try:
        log(f"VERIFIED {path.name}: integrity={manifest.get('integrity_check')} db_sha={manifest.get('db_sha256', '')[:12]}… size={path.stat().st_size / 1024:.1f} KB counts={manifest.get('counts')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def restore_backup(ref: str | None, force: bool) -> None:
    path = _resolve_archive(ref)
    if not force:
        raise SystemExit("Restore replaces the live database and uploads. Re-run with --force (or use scripts/restore.sh).")
    manifest, tmp = _inspect_archive(path)
    log(f"restoring {path.name} (created {manifest.get('created_at')}, counts={manifest.get('counts')})")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale WAL/SHM so SQLite starts cleanly from restored file
    for stale in ("osmium.db-wal", "osmium.db-shm"):
        try:
            (DATA_DIR / stale).unlink()
        except FileNotFoundError:
            pass
    tmp_db = DATA_DIR / (DB_NAME + ".restoring")
    shutil.copy2(tmp / DB_NAME, tmp_db)
    os.replace(tmp_db, DATA_DIR / DB_NAME)
    uploads_tmp = DATA_DIR / "uploads.restoring"
    if uploads_tmp.exists():
        shutil.rmtree(uploads_tmp)
    src_uploads = tmp / "uploads"
    if src_uploads.is_dir():
        shutil.copytree(src_uploads, uploads_tmp)
    else:
        uploads_tmp.mkdir(parents=True, exist_ok=True)
    live_uploads = DATA_DIR / "uploads"
    old_uploads = DATA_DIR / "uploads.old"
    if old_uploads.exists():
        shutil.rmtree(old_uploads)
    if live_uploads.exists():
        live_uploads.rename(old_uploads)
    uploads_tmp.rename(live_uploads)
    if old_uploads.exists():
        shutil.rmtree(old_uploads, ignore_errors=True)
    for extra in ("vapid_private.pem", "vapid_public.txt"):
        src_extra = tmp / extra
        if src_extra.is_file():
            shutil.copy2(src_extra, DATA_DIR / extra)
            try:
                (DATA_DIR / extra).chmod(0o600)
            except OSError:
                pass
    shutil.rmtree(tmp, ignore_errors=True)
    log("restore complete — restart the app container now")


def list_backups() -> None:
    files = _archives()
    if not files:
        print("No backups in", BACKUP_DIR)
        return
    print(f"{'FILE':<44} {'SIZE':>10}  {'CREATED (local)':<22}")
    for p in reversed(files):
        try:
            m = json.loads(tarfile.open(p, "r:gz").extractfile("manifest.json").read())
            created = m.get("created_at", "")
            label = m.get("label", "")
        except Exception:
            created = ""
            label = "?"
        print(f"{p.name:<44} {p.stat().st_size / 1024:>8.1f}KB  {created:<22} {label}")


def _todays_backups() -> list[Path]:
    today = _now().strftime("%Y-%m-%d")
    return [p for p in _archives() if f"{PREFIX}{today}_" in p.name]


def loop_forever() -> None:
    log(f"scheduler started: daily at {BACKUP_HOUR:02d}:{BACKUP_MINUTE:02d} {_tz()}, retention daily={KEEP_DAILY} weekly={KEEP_WEEKLY} monthly={KEEP_MONTHLY}, dir={BACKUP_DIR}")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    # On fresh container start, make sure today's backup exists (catch-up) and prune once.
    try:
        if not _todays_backups():
            create_backup("startup")
            prune_backups()
    except Exception as exc:  # noqa: BLE001
        log(f"startup backup failed: {exc}")
    last_day_checked = ""
    while True:
        try:
            now = _now()
            if not _todays_backups() and (now.hour, now.minute) >= (BACKUP_HOUR, BACKUP_MINUTE) and _todays_backups() == []:
                if now.strftime("%Y-%m-%d") != last_day_checked:
                    create_backup("scheduled")
                    prune_backups()
                    last_day_checked = now.strftime("%Y-%m-%d")
            # Safety: if a backup exists today, ensure pruning happened recently (cheap)
            time.sleep(20)
        except Exception as exc:  # noqa: BLE001
            log(f"scheduler error: {exc}")
            time.sleep(60)


def main() -> None:
    ap = argparse.ArgumentParser(description="OSMIUM backup utility")
    ap.add_argument("--once", action="store_true", help="create one backup and prune")
    ap.add_argument("--loop", action="store_true", help="run the daily scheduler loop")
    ap.add_argument("--list", action="store_true", help="list backups")
    ap.add_argument("--verify", nargs="?", const="latest", help="verify archive (default latest)")
    ap.add_argument("--restore", nargs="?", const="latest", help="restore archive (requires --force)")
    ap.add_argument("--prune", action="store_true", help="rotate backups now")
    ap.add_argument("--force", action="store_true", help="confirm destructive restore")
    ap.add_argument("--label", default="manual", help="label stored in manifest")
    args = ap.parse_args()
    if args.list:
        list_backups()
    elif args.verify is not None and args.verify is not False:
        verify_backup(args.verify)
    elif args.restore is not None and args.restore is not False:
        restore_backup(args.restore, args.force)
    elif args.prune:
        removed = prune_backups()
        log(f"prune complete; removed {len(removed)}")
    elif args.once:
        create_backup(args.label)
        prune_backups()
    elif args.loop:
        loop_forever()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
