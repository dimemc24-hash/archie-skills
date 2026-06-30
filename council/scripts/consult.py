#!/usr/bin/env python3
"""
consult.py - Archie's escalation-aware advisory council (consult_council).

Empirically grounded (council_eval smoke, 2026-06-29): on the canonical hard case
(firm_id/access-control) the cheap FAST council was UNANIMOUSLY WRONG (6/6) -- the
false-consensus hazard. Fix = STAKES-BASED escalation, NOT trusting the panel:
  HIGH-stakes -> FULL FUSION (opus synth).  LOW-stakes -> FAST council as INPUT.
"""
import os, sys, json, urllib.request
sys.path.insert(0, os.path.expanduser("~/harness"))
import fast_council as fc
import fusion as fz

STAKES_SYS = ("Classify whether a question is HIGH-STAKES for a software/legal-tech system. "
  "HIGH if it touches security, auth, access control, money, firm/client data exposure, "
  "cross-tenant isolation, or anything hard to reverse. Else LOW. Output ONLY one word: HIGH or LOW.")

def _stakes(question):
    body = json.dumps({"model": "z-ai/glm-5.2", "temperature": 0.0,
        "messages": [{"role": "system", "content": STAKES_SYS}, {"role": "user", "content": question}]}).encode()
    req = urllib.request.Request(fc.OR, data=body, headers={"Authorization": "Bearer " + fc._key("openrouter"),
        "Content-Type": "application/json", "HTTP-Referer": "https://fsfai.archie", "X-Title": "consult-council"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=60))
        return "HIGH" if "HIGH" in r["choices"][0]["message"]["content"].upper() else "LOW"
    except Exception:
        return "HIGH"  # fail safe: when unsure, escalate (under-review is the asymmetric risk)

def consult(question, context="", sensitivity="personal", force=None):
    level = force.upper() if force else _stakes(question)
    if level == "HIGH":
        res = fz.fusion(question, context, preset=None)
        return {"stakes": "HIGH", "mode": "full-fusion",
                "verdict": res.get("synthesis"),
                "contradictions": res.get("contradictions"),
                "blindspots": res.get("blindspots"),
                "guidance": "HIGH-STAKES: full-Fusion synthesis (opus). Strongly weighted, but still YOUR call."}
    res = fc.council(question, context=context, sensitivity=sensitivity)
    ops = [o for o in res.get("opinions", []) if o.get("ok")]
    return {"stakes": "LOW", "mode": "fast-council", "n": len(ops),
            "opinions": [{"provider": o["provider"], "opinion": o["opinion"]} for o in ops],
            "guidance": ("LOW-STAKES: treat these as INPUT, not verdict. A unanimous panel can be "
                         "confidently wrong (proven on hard cases). Weigh with your own judgment.")}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--context", default="")
    ap.add_argument("--sensitivity", default="personal")
    ap.add_argument("--force", default=None)
    a = ap.parse_args()
    print(json.dumps(consult(a.question, a.context, a.sensitivity, a.force), indent=2))
