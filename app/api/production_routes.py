
from __future__ import annotations
import json
from pathlib import Path
from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse
from app.repositories import session_repo
from app.services.report_service import create_html
from app.core.backup import create_backup
from app.core.audit import write

BASE=Path(__file__).resolve().parents[2]
router=APIRouter(prefix="/api/production",tags=["Production"])

@router.get("/scenarios")
def scenarios():
    return json.loads((BASE/"data/knowledge/scenarios.json").read_text(encoding="utf-8"))

@router.post("/sessions/{session_id}/report")
def report(session_id:str):
    s=session_repo.get(session_id)
    if not s: raise HTTPException(404,"Сессия не найдена")
    path=create_html(s)
    write("report_created",{"session_id":session_id,"path":path})
    return {"path":path,"download":f"/api/production/reports/{session_id}"}

@router.get("/reports/{session_id}")
def download_report(session_id:str):
    s=session_repo.get(session_id)
    if not s: raise HTTPException(404,"Сессия не найдена")
    path=Path(create_html(s))
    return FileResponse(path,media_type="text/html",filename=path.name)

@router.post("/backup")
def backup():
    path=create_backup()
    write("backup_created",{"path":path})
    return {"path":path}
