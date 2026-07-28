
from __future__ import annotations
import json, os
from typing import Any, Dict, Optional
import httpx

SYSTEM = """Ты автомобильный диагностический ассистент.
Работай только как помощник квалифицированного мастера.
Не утверждай, что неисправность подтверждена без измерений.
Разделяй первопричины, следствия и случайные сохранённые ошибки.
Указывай вероятности, доказательства, недостающие данные и безопасный порядок проверок.
Не рекомендуй заменять дорогие детали без подтверждающего теста.
Не предлагай кодирование, прошивку или опасные активные тесты.
Отвечай на русском языке строго в JSON."""

SCHEMA_HINT = {
    "summary":"string",
    "confidence":0,
    "primary_causes":[{"title":"string","probability":0,"evidence":["string"],"checks":["string"]}],
    "secondary_findings":["string"],
    "missing_data":["string"],
    "stop_driving":False,
    "safety_note":"string"
}

def enabled() -> bool:
    return bool(os.getenv("OPENAI_API_KEY","").strip()) and os.getenv("AI_ENABLED","true").lower()=="true"

def analyze(payload: Dict[str, Any], complaint: str="") -> Optional[Dict[str, Any]]:
    key = os.getenv("OPENAI_API_KEY","").strip()
    if not key:
        return None

    base = os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL","gpt-5.6-luna")
    user = {
        "task":"Проведи диагностический анализ скана автомобиля.",
        "complaint":complaint,
        "scan":payload,
        "required_json_shape":SCHEMA_HINT
    }
    body = {
        "model": model,
        "input": [
            {"role":"system","content":[{"type":"input_text","text":SYSTEM}]},
            {"role":"user","content":[{"type":"input_text","text":json.dumps(user,ensure_ascii=False)}]}
        ],
        "text": {"format":{"type":"json_object"}},
        "temperature": 0.2
    }
    with httpx.Client(timeout=90.0) as client:
        r = client.post(
            f"{base}/responses",
            headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"},
            json=body
        )
        r.raise_for_status()
        data = r.json()

    text = data.get("output_text")
    if not text:
        for item in data.get("output",[]):
            for c in item.get("content",[]):
                if c.get("type") in ("output_text","text"):
                    text = c.get("text")
                    if text: break
    if not text:
        raise RuntimeError("OpenAI API не вернул текстовый результат")
    return json.loads(text)
