
from __future__ import annotations
import html, os
from datetime import datetime, timezone
from pathlib import Path
from app.domain.entities import Session
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/os.getenv("REPORT_DIR","data/reports")

def create_html(session:Session)->str:
    OUT.mkdir(parents=True,exist_ok=True)
    snap=session.snapshots[-1] if session.snapshots else None
    cards=""
    if snap:
        for h in snap.hypotheses:
            evidence="".join(f"<li>{html.escape(x)}</li>" for x in h.evidence)
            steps="".join(f"<li>{html.escape(s.instruction)}</li>" for s in h.steps)
            cards+=f"""<section><h3>{html.escape(h.title)} — {round(h.probability*100)}%</h3>
            <h4>Доказательства</h4><ul>{evidence}</ul><h4>Проверки</h4><ol>{steps}</ol></section>"""
    doc=f"""<!doctype html><html lang='ru'><head><meta charset='utf-8'><title>AutoMind Report</title>
    <style>body{{font-family:Arial;max-width:900px;margin:40px auto;color:#17202a}}section{{border:1px solid #ccd6e0;padding:18px;margin:14px 0;border-radius:10px}}small{{color:#657786}}</style></head>
    <body><h1>Диагностический отчёт AutoMind OS</h1>
    <p><strong>{html.escape(session.vehicle.make)} {html.escape(session.vehicle.model)}</strong> {session.vehicle.year or ""}</p>
    <p>VIN: {html.escape(session.vehicle.vin or "не указан")} · Двигатель: {html.escape(session.vehicle.engine)}</p>
    <p>Жалоба: {html.escape(session.complaint.text)}</p>{cards}
    <section><strong>Важно:</strong> {html.escape(snap.safety_note if snap else "Диагностические данные отсутствуют.")}</section>
    <small>Создано {datetime.now(timezone.utc).isoformat()} · Сессия {session.id}</small></body></html>"""
    path=OUT/f"report_{session.id}.html"
    path.write_text(doc,encoding="utf-8")
    return str(path)
