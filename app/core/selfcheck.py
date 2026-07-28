
from __future__ import annotations
import json, sqlite3, sys
from pathlib import Path
from app.core.safety import SafetyPolicy
from app.core.inference import KB

def run():
    base=Path(__file__).resolve().parents[2]
    SafetyPolicy.from_env().assert_safe()
    assert isinstance(KB.get("hypotheses"),list) and KB["hypotheses"]
    scenarios=json.loads((base/"data/knowledge/scenarios.json").read_text(encoding="utf-8"))
    assert scenarios["scenarios"]
    for s in scenarios["scenarios"]:
        assert s["vehicle"]["make"] and s["dtcs"] is not None
    print("[OK] Safety policy")
    print("[OK] Knowledge base:",len(KB["hypotheses"]),"hypotheses")
    print("[OK] Scenarios:",len(scenarios["scenarios"]))
    print("[OK] Production self-check passed")

if __name__=="__main__":
    run()
