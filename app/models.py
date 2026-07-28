from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Dict, List, Optional


class VehicleInfo(BaseModel):
    vin: str = ""
    make: str = ""
    model: str = ""
    year: Optional[int] = None
    engine: str = ""
    body: str = ""


class ScanRequest(BaseModel):
    mode: str = Field(default="simulator", pattern="^(simulator|elm327)$")
    port: Optional[str] = None
    baudrate: int = 38400
    vehicle: VehicleInfo = VehicleInfo()


class DTC(BaseModel):
    code: str
    description: str
    status: str = "active"
    system: str = "engine"


class LiveData(BaseModel):
    rpm: Optional[float] = None
    coolant_c: Optional[float] = None
    battery_v: Optional[float] = None
    fuel_trim_short_pct: Optional[float] = None
    fuel_trim_long_pct: Optional[float] = None
    intake_air_c: Optional[float] = None
    throttle_pct: Optional[float] = None
    speed_kmh: Optional[float] = None
    raw: Dict[str, str] = {}


class ScanResult(BaseModel):
    adapter: str
    protocol: str
    vehicle: VehicleInfo
    dtcs: List[DTC]
    live_data: LiveData
    warnings: List[str] = []


class DiagnosisItem(BaseModel):
    title: str
    probability: int
    explanation: str
    checks: List[str]


class DiagnosisResult(BaseModel):
    summary: str
    severity: str
    confidence: int
    likely_causes: List[DiagnosisItem]
    observations: List[str]
    safety_note: str


class ImportScanRequest(BaseModel):
    vehicle: VehicleInfo = VehicleInfo()
    complaint: str = ""
    dtcs: List[DTC] = []
    live_data: LiveData = LiveData()
    adapter: str = "Imported data"
    protocol: str = "Unknown"

class AIRequest(BaseModel):
    scan: Dict
    complaint: str = ""
