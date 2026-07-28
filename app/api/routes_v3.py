
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel
from app.domain.entities import *
from app.services import session_service
from app.repositories import session_repo
from app.adapters import openai_provider
r=APIRouter(prefix="/api/v3")
class Create(BaseModel): vehicle:Vehicle; complaint:Complaint=Complaint()
class Ingest(BaseModel): dtcs:list[DTC]=[];measurements:list[Measurement]=[];adapter:str="";protocol:str=""
class Verify(BaseModel): hypothesis_id:str;step_id:str;result:str
@r.post("/sessions")
def create(x:Create):return session_service.create(x.vehicle,x.complaint)
@r.get("/sessions")
def sessions():return {"items":session_repo.recent()}
@r.get("/sessions/{i}")
def get(i:str):
    s=session_repo.get(i)
    if not s:raise HTTPException(404,"Сессия не найдена")
    return s
@r.post("/sessions/{i}/ingest")
def ingest(i:str,x:Ingest):
    try:return session_service.ingest(i,x.dtcs,x.measurements,x.adapter,x.protocol)
    except KeyError:raise HTTPException(404,"Сессия не найдена")
@r.post("/sessions/{i}/verify")
def verify(i:str,x:Verify):
    try:return session_service.verify(i,x.hypothesis_id,x.step_id,x.result)
    except KeyError:raise HTTPException(404,"Сессия не найдена")
@r.post("/sessions/{i}/ai")
def ai(i:str):
    s=session_repo.get(i)
    if not s:raise HTTPException(404,"Сессия не найдена")
    if not openai_provider.enabled():raise HTTPException(400,"AI не настроен")
    return {"ai":openai_provider.analyze(s.model_dump())}
