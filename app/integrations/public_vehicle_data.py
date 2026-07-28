
from __future__ import annotations
import hashlib, json, os, time
from pathlib import Path
from typing import Any
from urllib.parse import quote
import httpx

BASE = Path(__file__).resolve().parents[2]
CACHE = BASE / "data/cache/public"
CACHE.mkdir(parents=True, exist_ok=True)
TIMEOUT = float(os.getenv("PUBLIC_DATA_TIMEOUT_SECONDS", "30"))
CACHE_TTL = int(os.getenv("PUBLIC_DATA_CACHE_TTL_SECONDS", "86400"))

class PublicDataError(RuntimeError): pass

def _cache_path(kind: str, key: str) -> Path:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return CACHE / f"{kind}_{digest}.json"

def _cached(kind: str, key: str):
    p = _cache_path(kind, key)
    if p.exists() and time.time() - p.stat().st_mtime <= CACHE_TTL:
        return json.loads(p.read_text(encoding="utf-8"))
    return None

def _save(kind: str, key: str, data: Any):
    _cache_path(kind, key).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def _get_json(url: str):
    with httpx.Client(timeout=TIMEOUT, headers={"User-Agent":"AutoMindOS/2026 public-data-client"}) as c:
        r = c.get(url)
        r.raise_for_status()
        return r.json()

def decode_vin(vin: str, model_year: int | None = None) -> dict:
    vin = vin.strip().upper()
    if len(vin) != 17:
        raise PublicDataError("VIN должен содержать 17 символов.")
    key = f"{vin}:{model_year or ''}"
    hit = _cached("vin", key)
    if hit: return hit
    url = f"https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValuesExtended/{quote(vin)}?format=json"
    if model_year:
        url += f"&modelyear={int(model_year)}"
    raw = _get_json(url)
    rows = raw.get("Results") or []
    row = rows[0] if rows else {}
    result = {
        "source":"NHTSA vPIC",
        "vin":vin,
        "make":row.get("Make") or "",
        "model":row.get("Model") or "",
        "model_year":row.get("ModelYear") or "",
        "manufacturer":row.get("Manufacturer") or "",
        "vehicle_type":row.get("VehicleType") or "",
        "body_class":row.get("BodyClass") or "",
        "engine_cylinders":row.get("EngineCylinders") or "",
        "displacement_l":row.get("DisplacementL") or "",
        "fuel_type":row.get("FuelTypePrimary") or "",
        "drive_type":row.get("DriveType") or "",
        "transmission":row.get("TransmissionStyle") or "",
        "plant_country":row.get("PlantCountry") or "",
        "error_code":row.get("ErrorCode") or "",
        "error_text":row.get("ErrorText") or "",
        "raw":row
    }
    _save("vin", key, result)
    return result

def recalls(make: str, model: str, year: int) -> dict:
    key=f"{make}|{model}|{year}".lower()
    hit=_cached("recalls",key)
    if hit:return hit
    url=f"https://api.nhtsa.gov/recalls/recallsByVehicle?make={quote(make)}&model={quote(model)}&modelYear={int(year)}"
    raw=_get_json(url)
    result={"source":"NHTSA Recalls","count":raw.get("Count",len(raw.get("results",[]))),"results":raw.get("results",[])}
    _save("recalls",key,result)
    return result

def complaints(make: str, model: str, year: int) -> dict:
    key=f"{make}|{model}|{year}".lower()
    hit=_cached("complaints",key)
    if hit:return hit
    url=f"https://api.nhtsa.gov/complaints/complaintsByVehicle?make={quote(make)}&model={quote(model)}&modelYear={int(year)}"
    raw=_get_json(url)
    result={"source":"NHTSA Complaints","count":raw.get("count",len(raw.get("results",[]))),"results":raw.get("results",[])}
    _save("complaints",key,result)
    return result

def vehicle_intelligence(vin: str = "", make: str = "", model: str = "", year: int | None = None) -> dict:
    output={"vin":None,"recalls":None,"complaints":None,"warnings":[]}
    if vin:
        try:
            output["vin"]=decode_vin(vin, year)
            make=make or output["vin"].get("make","")
            model=model or output["vin"].get("model","")
            if not year:
                try: year=int(output["vin"].get("model_year") or 0) or None
                except Exception: pass
        except Exception as exc:
            output["warnings"].append(f"VIN decode: {exc}")
    if make and model and year:
        try: output["recalls"]=recalls(make,model,year)
        except Exception as exc: output["warnings"].append(f"Recalls: {exc}")
        try: output["complaints"]=complaints(make,model,year)
        except Exception as exc: output["warnings"].append(f"Complaints: {exc}")
    else:
        output["warnings"].append("Для recalls/complaints нужны марка, модель и год.")
    return output

def external_links(make: str, model: str, year: int | None = None) -> dict:
    q = quote(f"{make} {model} {year or ''}".strip())
    return {
        "nhtsa_vehicle_search": f"https://www.nhtsa.gov/vehicle/{quote(str(year or ''))}/{quote(make)}/{quote(model)}",
        "nhtsa_tsb_search": f"https://www.google.com/search?q=site%3Astatic.nhtsa.gov%2Fodi%2Ftsbs+{q}",
        "eu_safety_gate_search": f"https://ec.europa.eu/safety-gate-alerts/screen/search?resetSearch=true",
        "uk_recall_checker": "https://www.check-vehicle-recalls.service.gov.uk/"
    }
