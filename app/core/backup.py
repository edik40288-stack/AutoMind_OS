
from __future__ import annotations
import os, shutil
from datetime import datetime, timezone
from pathlib import Path
BASE=Path(__file__).resolve().parents[2]
DB=BASE/os.getenv("DATABASE_PATH","data/automind.db")
BACKUPS=BASE/os.getenv("BACKUP_DIR","data/backups")

def create_backup():
    if not DB.exists(): return None
    BACKUPS.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target=BACKUPS/f"automind_{stamp}.db"
    shutil.copy2(DB,target)
    backups=sorted(BACKUPS.glob("automind_*.db"),reverse=True)
    for old in backups[20:]:
        old.unlink(missing_ok=True)
    return str(target)
