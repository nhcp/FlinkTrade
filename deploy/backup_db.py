#!/usr/bin/env python3
"""
deploy/backup_db.py — Daily backup for FlinkTrade.

Backs up users.db and state.db (SQLite .backup API — safe during active writes).
Deletes backups older than 7 days.

Cron (installed by deploy/setup_cron.sh):
  0 3 * * * cd /home/deploy/FlinkTrade && venv/bin/python deploy/backup_db.py >> logs/backup.log 2>&1
"""

import glob
import os
import shutil
import sqlite3
from datetime import datetime, timedelta

PROJ       = "/home/deploy/FlinkTrade"
BACKUP_DIR = "/home/deploy/backups"
LOG_FILE   = os.path.join(PROJ, "logs", "backup.log")
KEEP_DAYS  = 7

SQLITE_FILES = [
    os.path.join(PROJ, "data", "users.db"),
    os.path.join(PROJ, "data", "strategy_lab", "state.db"),
]


def _log(msg: str):
    ts   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


def _backup_sqlite(src_path: str, dst_path: str) -> int:
    """Atomic SQLite backup — safe while the database is being written to."""
    src = sqlite3.connect(src_path, timeout=30)
    dst = sqlite3.connect(dst_path)
    src.backup(dst)
    dst.close()
    src.close()
    return os.path.getsize(dst_path)


def run():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    _log("=== Backup started ===")

    backed_up  = []
    total_size = 0

    for src in SQLITE_FILES:
        if not os.path.exists(src):
            _log(f"  SKIP {src} — file not found")
            continue
        name = os.path.splitext(os.path.basename(src))[0]
        dst  = os.path.join(BACKUP_DIR, f"{name}_{ts}.db")
        try:
            size = _backup_sqlite(src, dst)
            total_size += size
            backed_up.append(dst)
            _log(f"  OK  {os.path.basename(src)} → {os.path.basename(dst)} ({size:,} bytes)")
        except Exception as e:
            _log(f"  ERR {os.path.basename(src)}: {e}")

    # Delete backups older than KEEP_DAYS
    cutoff  = datetime.now() - timedelta(days=KEEP_DAYS)
    deleted = 0
    for pattern in ["users_*.db", "state_*.db"]:
        for old in glob.glob(os.path.join(BACKUP_DIR, pattern)):
            try:
                if datetime.fromtimestamp(os.path.getmtime(old)) < cutoff:
                    os.remove(old)
                    deleted += 1
                    _log(f"  DEL {os.path.basename(old)} (older than {KEEP_DAYS}d)")
            except Exception as e:
                _log(f"  ERR could not delete {old}: {e}")

    stored = (len(glob.glob(os.path.join(BACKUP_DIR, "users_*.db"))) +
              len(glob.glob(os.path.join(BACKUP_DIR, "state_*.db"))))

    summary = (f"Done: {len(backed_up)} files backed up "
               f"({total_size / 1024:.1f} KB total), "
               f"{deleted} old backups deleted, "
               f"{stored} backups stored")
    _log(summary)
    _log("=== Backup complete ===")
    print(summary)


if __name__ == "__main__":
    run()
