#!/usr/bin/env python3
"""closer-look: high-confidence vision extraction via a diverse 3-model swarm + per-field consensus.
Grounded 2026-06-29: glm-4.6v misread $11,850->$11,830; the 3-family swarm caught it by consensus.
Diversity (not repetition) is load-bearing. HIGH-STAKES extraction tier; ~$0.003/image."""
import json, os, sys, base64, urllib.request, re
from collections import Counter
sys.path.insert(0, os.path.expanduser("~/harness"))
import fast_council as fc

OR = fc.OR
MODELS = ["z-ai/glm-4.6v", "google/gemini-2.5-flash", "qwen/qwen3-vl-235b-a22b-instruct"]

def _img(path):
    if str(path).startswith(("http://", "https://")): return path
    mime = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
    return "data:%s;base64,%s" % (mime, base64.b64encode(open(path, "rb").read()).decode())

def _extract(model, du, fields):
    prompt = ("Extract these fields from the image as a flat JSON object with EXACTLY these keys: "
        + json.dumps(fields) + ". Copy each value EXACTLY as printed (digits, commas, decimals, dates). "
        "If a field is absent or unreadable, use null -- never guess. Output ONLY the JSON object.")
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 1200, "messages": [{"role": "user", "content": [
        {"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": du}}]}]}).encode()
    req = urllib.request.Request(OR, data=body, headers={"Authorization": "Bearer " + fc._key("openrouter"),
        "Content-Type": "application/json", "HTTP-Referer": "https://fsfai.archie", "X-Title": "closer-look"})
    txt = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0)) if m else {}

_norm = lambda v: re.sub(r"\s+", "", str(v).strip().lower()) if v is not None else None

def closer_look(image, fields, sensitivity="firm"):
    du = _img(image); reads = {}
    for mdl in MODELS:
        try: reads[mdl] = _extract(mdl, du, fields)
        except Exception as e: reads[mdl] = {"_error": str(e)[:80]}
    out = {}; splits = []
    for f in fields:
        vals = [reads[m].get(f) for m in MODELS]; nv = [_norm(v) for v in vals]
        present = [v for v in nv if v]
        cons = Counter(present).most_common(1)[0][0] if present else None
        disp = next((vals[i] for i in range(len(MODELS)) if nv[i] == cons), None)
        if len(set(nv)) == 1: conf = "unanimous"
        elif present and Counter(present).most_common(1)[0][1] >= 2: conf = "majority"
        else: conf = "split"
        out[f] = {"value": disp, "confidence": conf,
                  "reads": {MODELS[i].split("/")[-1]: vals[i] for i in range(len(MODELS))}}
        if conf != "unanimous": splits.append(f)
    return {"fields": out, "splits": splits, "all_unanimous": not splits, "models": MODELS}

if __name__ == "__main__":
    img = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cl_test.png"
    flds = sys.argv[2].split(",") if len(sys.argv) > 2 else ["current_monthly_income","monthly_disposable_income","projected_disposable_income_60_months","trustee_commission","taxes"]
    print(json.dumps(closer_look(img, flds), indent=2))
