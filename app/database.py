
from __future__ import annotations
import json, os, sqlite3
from pathlib import Path
from typing import Any, Dict, List

BASE = Path(__file__).resolve().parent.parent
DB_PATH = BASE / os.getenv("DATABASE_PATH", "data/autodiag.db")

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS scans(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            vin TEXT,
            make TEXT,
            model TEXT,
            year INTEGER,
            engine TEXT,
            source TEXT,
            scan_json TEXT NOT NULL,
            diagnosis_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_scans_vin ON scans(vin);
        CREATE TABLE IF NOT EXISTS cases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            scan_id INTEGER,
            complaint TEXT,
            confirmed_fault TEXT,
            repair_action TEXT,
            outcome TEXT
        );
        """)

def save_scan(scan: Dict[str, Any], diagnosis: Dict[str, Any], source: str) -> int:
    v = scan.get("vehicle", {})
    with connect() as db:
        cur = db.execute(
            """INSERT INTO scans(vin,make,model,year,engine,source,scan_json,diagnosis_json)
               VALUES(?,?,?,?,?,?,?,?)""",
            (v.get("vin"),v.get("make"),v.get("model"),v.get("year"),v.get("engine"),
             source,json.dumps(scan,ensure_ascii=False),json.dumps(diagnosis,ensure_ascii=False))
        )
        return int(cur.lastrowid)

def history(limit: int=50) -> List[Dict[str, Any]]:
    with connect() as db:
        rows = db.execute(
            "SELECT id,created_at,vin,make,model,year,engine,source FROM scans ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

def get_scan(scan_id: int):
    with connect() as db:
        r = db.execute("SELECT * FROM scans WHERE id=?", (scan_id,)).fetchone()
        if not r: return None
        d = dict(r)
        d["scan"] = json.loads(d.pop("scan_json"))
        d["diagnosis"] = json.loads(d.pop("diagnosis_json"))
        return d
