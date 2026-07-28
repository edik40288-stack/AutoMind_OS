
import sqlite3,os
from pathlib import Path
from app.domain.entities import Session
DB=Path(__file__).resolve().parents[2]/os.getenv("DATABASE_PATH","data/automind.db")
def db():
    DB.parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
    with db() as c:c.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,updated_at TEXT,status TEXT,payload TEXT)")
def save(s:Session):
    with db() as c:c.execute("INSERT INTO sessions VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated_at=excluded.updated_at,status=excluded.status,payload=excluded.payload",(s.id,s.updated_at,s.status.value,s.model_dump_json()))
def get(i):
    with db() as c:
        r=c.execute("SELECT payload FROM sessions WHERE id=?",(i,)).fetchone()
        return Session.model_validate_json(r["payload"]) if r else None
def recent(limit=50):
    with db() as c:return [dict(r) for r in c.execute("SELECT id,updated_at,status FROM sessions ORDER BY updated_at DESC LIMIT ?",(limit,)).fetchall()]
