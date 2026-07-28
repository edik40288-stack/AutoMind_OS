
from uuid import uuid4
from app.domain.entities import *
from app.core.inference import analyze
from app.repositories import session_repo
def create(vehicle,complaint):
    s=Session(id=str(uuid4()),vehicle=vehicle,complaint=complaint);session_repo.save(s);return s
def ingest(i,dtcs,measurements,adapter="",protocol=""):
    s=session_repo.get(i)
    if not s: raise KeyError(i)
    s.status=Status.analyzing;s.dtcs=dtcs;s.measurements.extend(measurements);s.adapter=adapter;s.protocol=protocol
    s.snapshots.append(analyze(s));s.status=Status.waiting_test;s.updated_at=now();session_repo.save(s);return s
def verify(i,hid,sid,result):
    s=session_repo.get(i)
    if not s: raise KeyError(i)
    snap=s.snapshots[-1]
    for h in snap.hypotheses:
        if h.id==hid:
            for st in h.steps:
                if st.id==sid:
                    st.completed=True;st.result=result
                    h.probability=round(min(.99,h.probability+.18) if result=="confirmed" else max(.01,h.probability-.22),4)
    snap.hypotheses.sort(key=lambda x:x.probability,reverse=True);snap.confidence=snap.hypotheses[0].probability
    s.updated_at=now();session_repo.save(s);return s
