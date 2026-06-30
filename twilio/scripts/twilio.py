#!/usr/bin/env python3
"""
Twilio SMS + voice for Archie. Dependency-free (urllib). Reads credentials from the environment:
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN   (required)
  TWILIO_FROM_NUMBER                       (optional; else the account's first SMS/voice-capable number)

Subcommands:
  numbers                                  list the account's phone numbers (and capabilities)
  sms   --to <E164> --body "<text>" [--from <E164>]
  call  --to <E164> --say  "<text>" [--from <E164>] [--voice Polly.Joanna]

Exit non-zero on any Twilio error and print the error body so the agent can react.
"""
import argparse, base64, json, os, sys, urllib.parse, urllib.request, urllib.error

API = "https://api.twilio.com/2010-04-01"

def _creds():
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    tok = os.environ.get("TWILIO_AUTH_TOKEN")
    if not sid or not tok:
        sys.exit("ERROR: TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN not set in environment")
    return sid, tok

def _req(method, path, sid, tok, form=None):
    url = f"{API}/Accounts/{sid}{path}"
    data = urllib.parse.urlencode(form).encode() if form else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{tok}".encode()).decode())
    if data:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        sys.exit(f"ERROR: Twilio {e.code} on {method} {path}: {body}")

def _numbers(sid, tok):
    d = _req("GET", "/IncomingPhoneNumbers.json", sid, tok)
    return d.get("incoming_phone_numbers", [])

def _pick_from(sid, tok, want):  # want: 'sms' | 'voice'
    env = os.environ.get("TWILIO_FROM_NUMBER")
    if env:
        return env
    for n in _numbers(sid, tok):
        cap = n.get("capabilities", {})
        if cap.get(want):
            return n.get("phone_number")
    sys.exit(f"ERROR: no {want}-capable number on the account; set TWILIO_FROM_NUMBER or buy a number")

def cmd_numbers(a):
    sid, tok = _creds()
    nums = _numbers(sid, tok)
    if not nums:
        print("(no phone numbers on this account)"); return
    for n in nums:
        cap = n.get("capabilities", {})
        flags = ",".join(k for k in ("sms", "mms", "voice") if cap.get(k))
        print(f"{n.get('phone_number')}  [{flags}]  {n.get('friendly_name','')}")

def cmd_sms(a):
    sid, tok = _creds()
    frm = a.frm or _pick_from(sid, tok, "sms")
    d = _req("POST", "/Messages.json", sid, tok, {"To": a.to, "From": frm, "Body": a.body})
    print(json.dumps({"sid": d.get("sid"), "status": d.get("status"), "to": d.get("to"), "from": d.get("from")}, indent=2))

def cmd_call(a):
    sid, tok = _creds()
    frm = a.frm or _pick_from(sid, tok, "voice")
    twiml = f'<Response><Say voice="{a.voice}">{a.say}</Say></Response>'
    d = _req("POST", "/Calls.json", sid, tok, {"To": a.to, "From": frm, "Twiml": twiml})
    print(json.dumps({"sid": d.get("sid"), "status": d.get("status"), "to": d.get("to"), "from": d.get("from")}, indent=2))

def main():
    ap = argparse.ArgumentParser(description="Twilio SMS + voice for Archie")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("numbers")
    s = sub.add_parser("sms");  s.add_argument("--to", required=True); s.add_argument("--body", required=True); s.add_argument("--from", dest="frm")
    c = sub.add_parser("call"); c.add_argument("--to", required=True); c.add_argument("--say", required=True);  c.add_argument("--from", dest="frm"); c.add_argument("--voice", default="Polly.Joanna")
    a = ap.parse_args()
    {"numbers": cmd_numbers, "sms": cmd_sms, "call": cmd_call}[a.cmd](a)

if __name__ == "__main__":
    main()
