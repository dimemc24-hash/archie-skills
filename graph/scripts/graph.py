#!/usr/bin/env python3
"""
Microsoft Graph (app-only / client-credentials) for Archie. Dependency-free (urllib).
Reads from the environment:
  GRAPH_CLIENT_ID, GRAPH_TENANT_ID, GRAPH_CLIENT_SECRET   (required)

App-only auth means every mailbox/calendar call targets a specific user by UPN
(e.g. Bot_Account@dimentfirm.com). The Azure app must have the matching APPLICATION
permissions with admin consent (Mail.Read, Mail.Send, Calendars.ReadWrite, Files.Read.All,
Sites.Read.All, etc.). A 403 means the permission is not granted — that is a diagnostic,
not a bug in this script.

Subcommands:
  token                                            acquire a token; print scope + seconds-to-expiry
  get   --path "/users/<upn>/messages?$top=5"      generic Graph GET (any v1.0 path) -> JSON
  post  --path "/users/<upn>/sendMail" --json '{}'  generic Graph POST -> status/JSON
  mail-list   --mailbox <upn> [--top N]
  mail-send   --from <upn> --to <addr> --subject "<s>" --body "<b>" [--html]
  events-list --mailbox <upn> [--top N]
  event-create --mailbox <upn> --subject "<s>" --start <ISO8601> --end <ISO8601> [--tz <IANA>] [--attendee <addr>]
"""
import argparse, json, os, sys, urllib.parse, urllib.request, urllib.error

GRAPH = "https://graph.microsoft.com/v1.0"

def _env():
    cid = os.environ.get("GRAPH_CLIENT_ID")
    tid = os.environ.get("GRAPH_TENANT_ID")
    sec = os.environ.get("GRAPH_CLIENT_SECRET")
    if not (cid and tid and sec):
        sys.exit("ERROR: GRAPH_CLIENT_ID / GRAPH_TENANT_ID / GRAPH_CLIENT_SECRET not all set")
    return cid, tid, sec

def get_token():
    cid, tid, sec = _env()
    url = f"https://login.microsoftonline.com/{tid}/oauth2/v2.0/token"
    body = urllib.parse.urlencode({
        "client_id": cid, "client_secret": sec,
        "scope": "https://graph.microsoft.com/.default",
        "grant_type": "client_credentials",
    }).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"ERROR: token request {e.code}: {e.read().decode(errors='replace')}")

def _graph(method, path, token, payload=None):
    url = GRAPH + path if path.startswith("/") else f"{GRAPH}/{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as e:
        sys.exit(f"ERROR: Graph {e.code} on {method} {path}: {e.read().decode(errors='replace')}")

def _tok():
    return get_token()["access_token"]

def cmd_token(a):
    t = get_token()
    print(json.dumps({"token_type": t.get("token_type"), "expires_in": t.get("expires_in"),
                      "scope": t.get("scope", "(.default)"), "ok": bool(t.get("access_token"))}, indent=2))

def cmd_get(a):
    _, body = _graph("GET", a.path, _tok())
    print(json.dumps(body, indent=2)[:6000])

def cmd_post(a):
    payload = json.loads(a.json) if a.json else None
    status, body = _graph("POST", a.path, _tok(), payload)
    print(json.dumps({"status": status, "body": body}, indent=2)[:4000])

def cmd_mail_list(a):
    _, body = _graph("GET", f"/users/{a.mailbox}/messages?$top={a.top}&$select=subject,from,receivedDateTime,bodyPreview", _tok())
    for m in body.get("value", []):
        frm = (m.get("from", {}).get("emailAddress", {}) or {}).get("address", "?")
        print(f"- {m.get('receivedDateTime','')}  {frm}  | {m.get('subject','(no subject)')}")
        if m.get("bodyPreview"):
            print(f"    {m['bodyPreview'][:140]}")

def cmd_mail_send(a):
    msg = {
        "message": {
            "subject": a.subject,
            "body": {"contentType": "HTML" if a.html else "Text", "content": a.body},
            "toRecipients": [{"emailAddress": {"address": addr.strip()}} for addr in a.to.split(",")],
        },
        "saveToSentItems": True,
    }
    status, _ = _graph("POST", f"/users/{a.frm}/sendMail", _tok(), msg)
    print(json.dumps({"sent": status in (200, 202), "status": status, "from": a.frm, "to": a.to}, indent=2))

def cmd_events_list(a):
    _, body = _graph("GET", f"/users/{a.mailbox}/events?$top={a.top}&$select=subject,start,end,location,organizer", _tok())
    for e in body.get("value", []):
        st = (e.get("start", {}) or {}).get("dateTime", "")
        print(f"- {st}  {e.get('subject','(no title)')}  @ {(e.get('location',{}) or {}).get('displayName','')}")

def cmd_event_create(a):
    ev = {
        "subject": a.subject,
        "start": {"dateTime": a.start, "timeZone": a.tz},
        "end": {"dateTime": a.end, "timeZone": a.tz},
    }
    if a.attendee:
        ev["attendees"] = [{"emailAddress": {"address": x.strip()}, "type": "required"} for x in a.attendee.split(",")]
    status, body = _graph("POST", f"/users/{a.mailbox}/events", _tok(), ev)
    print(json.dumps({"created": status in (200, 201), "status": status, "id": body.get("id")}, indent=2))

def main():
    ap = argparse.ArgumentParser(description="Microsoft Graph (app-only) for Archie")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("token")
    g = sub.add_parser("get");  g.add_argument("--path", required=True)
    p = sub.add_parser("post"); p.add_argument("--path", required=True); p.add_argument("--json", default="")
    ml = sub.add_parser("mail-list"); ml.add_argument("--mailbox", required=True); ml.add_argument("--top", type=int, default=10)
    ms = sub.add_parser("mail-send"); ms.add_argument("--from", dest="frm", required=True); ms.add_argument("--to", required=True); ms.add_argument("--subject", required=True); ms.add_argument("--body", required=True); ms.add_argument("--html", action="store_true")
    el = sub.add_parser("events-list"); el.add_argument("--mailbox", required=True); el.add_argument("--top", type=int, default=10)
    ec = sub.add_parser("event-create"); ec.add_argument("--mailbox", required=True); ec.add_argument("--subject", required=True); ec.add_argument("--start", required=True); ec.add_argument("--end", required=True); ec.add_argument("--tz", default="America/Chicago"); ec.add_argument("--attendee", default="")
    a = ap.parse_args()
    {"token": cmd_token, "get": cmd_get, "post": cmd_post, "mail-list": cmd_mail_list,
     "mail-send": cmd_mail_send, "events-list": cmd_events_list, "event-create": cmd_event_create}[a.cmd](a)

if __name__ == "__main__":
    main()
