
from __future__ import annotations
import json, os, threading
from datetime import datetime, timezone
from pathlib import Path
_lock=threading.Lock()
BASE=Path(__file__).resolve().parents[2]
LOG_DIR=BASE/os.getenv("LOG_DIR","data/logs")

def write(event:str, payload:dict):
    LOG_DIR.mkdir(parents=True,exist_ok=True)
    record={
        "ts":datetime.now(timezone.utc).isoformat(),
        "event":event,
        "payload":payload
    }
    with _lock:
        with (LOG_DIR/"audit.jsonl").open("a",encoding="utf-8") as f:
            f.write(json.dumps(record,ensure_ascii=False,default=str)+"\n")
