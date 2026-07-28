
import json,math
from pathlib import Path
from app.domain.entities import Hypothesis,Snapshot,Step,Session
KB=json.loads((Path(__file__).resolve().parents[2]/"data/knowledge/core.json").read_text(encoding="utf-8"))
def sigmoid(x): return 1/(1+math.exp(-x))
def analyze(s:Session)->Snapshot:
    mv={m.key:m.value for m in s.measurements}; codes=[d.code.upper() for d in s.dtcs]; out=[]
    for h in KB["hypotheses"]:
        base=h["base"]; score=math.log(base/(1-base)); ev=[]
        for sig in h["signals"]:
            typ=sig[0]; ok=False; observed=None
            if typ=="dtc": ok=sig[1].upper() in codes; observed=sig[1]
            elif typ=="prefix": ok=any(c.startswith(sig[1].upper()) for c in codes); observed=sig[1]
            elif typ=="text": ok=sig[1].lower() in s.complaint.text.lower(); observed=sig[1]
            elif typ in ("lt","gt"):
                observed=mv.get(sig[1])
                if isinstance(observed,(int,float)): ok=observed<sig[2] if typ=="lt" else observed>sig[2]
            if ok: score+=sig[-1]; ev.append(f"{typ}: {sig[1]} = {observed}")
        p=round(sigmoid(score),4)
        if p>=0.12 or ev:
            steps=[Step(id=x[0],instruction=x[1],expected_true=x[2],expected_false=x[3]) for x in h["steps"]]
            out.append(Hypothesis(id=h["id"],title=h["title"],probability=p,evidence=ev,steps=steps))
    out.sort(key=lambda x:x.probability,reverse=True)
    missing=[label for key,label in [("battery_v","напряжение"),("rpm","обороты"),("coolant_c","температура"),("stft_pct","STFT"),("ltft_pct","LTFT")] if key not in mv]
    return Snapshot(hypotheses=out[:8],missing=missing,confidence=out[0].probability if out else 0,
      safety_note="Это гипотезы. Деталь заменяется только после подтверждающего теста.")
