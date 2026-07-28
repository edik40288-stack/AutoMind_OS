
import os,json,httpx
def enabled(): return os.getenv("AI_ENABLED","false").lower()=="true" and bool(os.getenv("OPENAI_API_KEY",""))
def analyze(payload):
    body={"model":os.getenv("OPENAI_MODEL","gpt-5.6-terra"),"input":[
      {"role":"system","content":[{"type":"input_text","text":"Ты автомобильный диагност. Не советуй замену детали без подтверждающего теста. Верни JSON."}]},
      {"role":"user","content":[{"type":"input_text","text":json.dumps(payload,ensure_ascii=False)}]}],
      "text":{"format":{"type":"json_object"}}}
    with httpx.Client(timeout=90) as c:
        r=c.post(os.getenv("OPENAI_BASE_URL","https://api.openai.com/v1").rstrip("/")+"/responses",
          headers={"Authorization":"Bearer "+os.getenv("OPENAI_API_KEY",""),"Content-Type":"application/json"},json=body)
        r.raise_for_status();d=r.json()
    t=d.get("output_text","")
    if not t:
        for x in d.get("output",[]):
            for y in x.get("content",[]):
                if y.get("type")=="output_text": t=y.get("text","")
    return json.loads(t) if t else None
