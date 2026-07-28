
from __future__ import annotations
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .diagnosis import diagnose
from .elm327 import ELM327, ELM327Error, available_ports
from .models import ScanRequest, ScanResult, ImportScanRequest, AIRequest
from .simulator import simulated_scan
from .database import init_db, save_scan, history, get_scan
from .ai_engine import analyze as ai_analyze, enabled as ai_enabled
from app.api.routes_v3 import r as v3_router
from app.repositories import session_repo
from app.api.production_routes import router as production_router
from app.api.public_data_routes import router as public_data_router
from app.core.safety import SafetyPolicy
from app.core.audit import write as audit_write
from app.core.backup import create_backup

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
CATALOG_PATH = BASE_DIR.parent / "data" / "vehicles.json"

app = FastAPI(title="AutoDiag AI Pro", version="2026.1")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(v3_router)
app.include_router(production_router)
app.include_router(public_data_router)

@app.on_event("startup")
def startup():
    SafetyPolicy.from_env().assert_safe()
    init_db()
    session_repo.init()
    create_backup()
    audit_write('startup', {'version':'production-2026'})

@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/api/health")
def health():
    return {"ok":True,"version":"2026.1","read_only":True,"ai_enabled":ai_enabled()}

@app.get("/api/catalog")
def catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

@app.get("/api/ports")
def ports():
    return {"ports":available_ports()}

@app.get("/api/history")
def scan_history(limit:int=50):
    return {"items":history(max(1,min(limit,200)))}

@app.get("/api/history/{scan_id}")
def scan_history_item(scan_id:int):
    item = get_scan(scan_id)
    if not item: raise HTTPException(404,"Скан не найден")
    return item

def finalize(result: ScanResult, source: str, complaint: str=""):
    local = diagnose(result).model_dump()
    ai = None
    ai_error = None
    if ai_enabled():
        try:
            ai = ai_analyze(result.model_dump(), complaint)
        except Exception as exc:
            ai_error = str(exc)
    scan_id = save_scan(result.model_dump(), {"local":local,"ai":ai,"ai_error":ai_error}, source)
    return {"scan_id":scan_id,"scan":result.model_dump(),"diagnosis":local,"ai":ai,"ai_error":ai_error}

@app.post("/api/scan")
def scan(req: ScanRequest):
    if req.mode == "simulator":
        return finalize(simulated_scan(req.vehicle),"simulator")

    if not req.port: raise HTTPException(400,"Не выбран COM-порт")
    elm = ELM327(req.port, req.baudrate)
    try:
        elm.connect()
        result = ScanResult(
            adapter=elm.adapter_name() or "ELM327",
            protocol=elm.protocol() or "Auto",
            vehicle=req.vehicle,
            dtcs=elm.read_dtcs(),
            live_data=elm.read_live_data(),
            warnings=["ELM327 не обеспечивает полный доступ ко всем блокам автомобиля."]
        )
        return finalize(result,"elm327")
    except ELM327Error as exc:
        raise HTTPException(502,str(exc))
    finally:
        elm.close()

@app.post("/api/import")
def import_scan(req: ImportScanRequest):
    result = ScanResult(
        adapter=req.adapter, protocol=req.protocol, vehicle=req.vehicle,
        dtcs=req.dtcs, live_data=req.live_data,
        warnings=["Данные импортированы вручную или из стороннего сканера."]
    )
    return finalize(result,"import",req.complaint)

@app.post("/api/ai/analyze")
def ai_endpoint(req: AIRequest):
    if not ai_enabled():
        raise HTTPException(400,"OPENAI_API_KEY не настроен")
    try:
        return {"ai":ai_analyze(req.scan,req.complaint)}
    except Exception as exc:
        raise HTTPException(502,f"Ошибка AI API: {exc}")
