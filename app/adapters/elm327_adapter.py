
from __future__ import annotations
from app.adapters.base import DiagnosticAdapter
from app.elm327 import ELM327

class ELM327Adapter(DiagnosticAdapter):
    name="ELM327"
    read_only=True
    def __init__(self,port:str,baudrate:int=38400):
        self.driver=ELM327(port,baudrate)
    def connect(self): self.driver.connect()
    def disconnect(self): self.driver.close()
    def identify(self):
        return {"adapter":self.driver.adapter_name(),"protocol":self.driver.protocol()}
    def read_dtcs(self):
        return [x.model_dump() for x in self.driver.read_dtcs()]
    def read_measurements(self):
        live=self.driver.read_live_data().model_dump()
        mapping={
          "battery_v":"V","rpm":"rpm","coolant_c":"°C","fuel_trim_short_pct":"%",
          "fuel_trim_long_pct":"%","intake_air_c":"°C","throttle_pct":"%","speed_kmh":"km/h"
        }
        aliases={"fuel_trim_short_pct":"stft_pct","fuel_trim_long_pct":"ltft_pct"}
        result=[]
        for k,v in live.items():
            if k=="raw" or v is None: continue
            result.append({"key":aliases.get(k,k),"value":v,"unit":mapping.get(k,""),"source":"ELM327"})
        return result
