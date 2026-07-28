
from app.core.inference import analyze
from app.domain.entities import *
def test_lean_misfire():
 s=Session(id="x",vehicle=Vehicle(make="VW"),complaint=Complaint(text="троит"),dtcs=[DTC(code="P0171"),DTC(code="P0302")],measurements=[Measurement(key="stft_pct",value=18),Measurement(key="ltft_pct",value=12)])
 x=analyze(s);assert x.confidence>.5;assert x.hypotheses[0].id in ("intake_leak","ignition")
def test_voltage():
 s=Session(id="y",vehicle=Vehicle(make="BMW"),complaint=Complaint(text="не заводится"),dtcs=[DTC(code="P0562")],measurements=[Measurement(key="battery_v",value=10.8)])
 assert analyze(s).hypotheses[0].id=="low_voltage"
