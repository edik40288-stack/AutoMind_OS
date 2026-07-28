
from datetime import datetime,timezone
from enum import Enum
from typing import Any,Optional
from pydantic import BaseModel,Field
def now(): return datetime.now(timezone.utc).isoformat()
class Status(str,Enum):
    created="created"; analyzing="analyzing"; waiting_test="waiting_test"; completed="completed"
class Vehicle(BaseModel):
    vin:str=""; make:str=""; model:str=""; year:Optional[int]=None
    engine:str=""; transmission:str=""; mileage_km:Optional[int]=None
class Complaint(BaseModel):
    text:str=""; answers:dict[str,Any]={}
class DTC(BaseModel):
    code:str; description:str=""; ecu:str="PCM"; status:str="active"
class Measurement(BaseModel):
    key:str; value:Any; unit:str=""; source:str="scanner"; timestamp:str=Field(default_factory=now)
class Step(BaseModel):
    id:str; instruction:str; expected_true:str; expected_false:str
    completed:bool=False; result:Optional[str]=None
class Hypothesis(BaseModel):
    id:str; title:str; probability:float
    evidence:list[str]=[]; steps:list[Step]=[]
class Snapshot(BaseModel):
    created_at:str=Field(default_factory=now)
    hypotheses:list[Hypothesis]=[]; missing:list[str]=[]; confidence:float=0
    safety_note:str=""
class Session(BaseModel):
    id:str; created_at:str=Field(default_factory=now); updated_at:str=Field(default_factory=now)
    status:Status=Status.created; vehicle:Vehicle; complaint:Complaint=Complaint()
    adapter:str=""; protocol:str=""; dtcs:list[DTC]=[]; measurements:list[Measurement]=[]
    snapshots:list[Snapshot]=[]
