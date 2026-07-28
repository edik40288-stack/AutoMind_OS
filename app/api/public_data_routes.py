
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path
import json
from app.integrations.public_vehicle_data import decode_vin, vehicle_intelligence, external_links
from app.core.audit import write

router=APIRouter(prefix="/api/public-data",tags=["Public vehicle data"])
BASE=Path(__file__).resolve().parents[2]

class IntelligenceRequest(BaseModel):
    vin:str=""
    make:str=""
    model:str=""
    year:int|None=None

@router.get("/sources")
def sources():
    return json.loads((BASE/"data/source_registry/sources.json").read_text(encoding="utf-8"))

@router.get("/obd2-reference")
def obd_reference():
    return json.loads((BASE/"data/knowledge/obd2_reference.json").read_text(encoding="utf-8"))

@router.get("/vin/{vin}")
def vin(vin:str, model_year:int|None=None):
    try:
        result=decode_vin(vin,model_year)
        write("public_vin_lookup",{"vin_suffix":vin[-6:]})
        return result
    except Exception as exc:
        raise HTTPException(502,str(exc))

@router.post("/vehicle-intelligence")
def intelligence(req:IntelligenceRequest):
    result=vehicle_intelligence(req.vin,req.make,req.model,req.year)
    result["links"]=external_links(req.make or (result.get("vin") or {}).get("make",""),
                                   req.model or (result.get("vin") or {}).get("model",""),
                                   req.year)
    write("public_vehicle_intelligence",{"make":req.make,"model":req.model,"year":req.year})
    return result
