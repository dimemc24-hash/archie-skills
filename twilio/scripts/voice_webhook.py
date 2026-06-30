#!/usr/bin/env python3
"""
Archie inbound-voice webhook (FOUNDATION scaffold — dependency-free stdlib).

Twilio hits this when someone calls Archie's number. It answers, listens (speech), asks Archie
for a short reply, speaks it, and loops one turn at a time. This is the simple request/response
foundation; the low-latency real-time path (Twilio Media Streams ↔ STT/TTS) is documented in
VOICE.md and is the future upgrade.

Run on the DO host (NOT in the sandbox — it shells out to `hermes`):
  python3 voice_webhook.py --port 8088
Then expose it over HTTPS (Twilio requires HTTPS) and point the number's Voice webhook at it —
see VOICE.md (cloudflared tunnel is the easy path). Nothing here opens a port or touches Twilio
config; standing it up is a deliberate step.

Endpoints:
  GET  /health        -> "ok"
  POST /voice         -> initial TwiML (greet + <Gather> speech)
  POST /gather        -> read SpeechResult, ask Archie, speak reply, <Gather> again

SECURITY TODO before production: validate the X-Twilio-Signature header (HMAC of the URL+params
with the Twilio auth token) so only Twilio can drive this endpoint. Left out of the scaffold.
"""
import argparse, json, os, sys, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from xml.sax.saxutils import escape

AUTH_JSON = os.path.expanduser("~/.hermes/auth.json")
OR_URL = "https://openrouter.ai/api/v1/chat/completions"

def _or_key():
    return json.load(open(AUTH_JSON))["credential_pool"]["openrouter"][0]["access_token"]

def archie_reply(caller_said: str) -> str:
    """One short spoken reply. Direct glm-5.2 call for low latency — the full sandboxed agent is too
    slow for Twilio's ~15s webhook budget. (Tools/memory + sub-second = Media Streams; see VOICE.md.)"""
    sys_p = ("You are Archie answering a phone call for Morley's law firm (Diment & Associates, a "
             "Baton Rouge bankruptcy firm). Reply in ONE or TWO short, plain spoken sentences — no markdown, no lists.")
    try:
        body = json.dumps({"model": "z-ai/glm-5.2", "max_tokens": 120, "temperature": 0.4,
                           "messages": [{"role": "system", "content": sys_p},
                                        {"role": "user", "content": caller_said}]}).encode()
        req = urllib.request.Request(OR_URL, data=body, headers={
            "Authorization": "Bearer " + _or_key(), "Content-Type": "application/json",
            "HTTP-Referer": "https://fsfai.archie", "X-Title": "archie-voice"})
        r = json.load(urllib.request.urlopen(req, timeout=10))
        txt = (r["choices"][0]["message"]["content"] or "").strip()
        return txt[:500] if txt else "Sorry, I didn't catch that — could you say that again?"
    except Exception:
        return "Sorry, I'm having a little trouble right now. Please try again in a moment."

def twiml(body: str) -> bytes:
    return (f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}</Response>').encode()

GATHER = ('<Gather input="speech" action="/gather" method="POST" speechTimeout="auto" '
          'language="en-US">{say}</Gather>')

class H(BaseHTTPRequestHandler):
    def _send(self, data, ctype="text/xml"):
        self.send_response(200); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/health"): self._send(b"ok", "text/plain")
        else: self.send_error(404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        form = parse_qs(self.rfile.read(n).decode("utf-8", "replace")) if n else {}
        if self.path.startswith("/voice"):
            greet = '<Say voice="Polly.Joanna">Hi, you have reached Archie, the assistant for Diment and Associates. How can I help you today?</Say>'
            self._send(twiml(GATHER.format(say=greet) + '<Say voice="Polly.Joanna">Sorry, I did not catch that. Goodbye.</Say><Hangup/>'))
        elif self.path.startswith("/gather"):
            said = (form.get("SpeechResult", [""])[0]).strip()
            if not said:
                self._send(twiml('<Say voice="Polly.Joanna">Sorry, I did not catch that. Goodbye.</Say><Hangup/>')); return
            reply = escape(archie_reply(said))
            cont = '<Say voice="Polly.Joanna">Anything else?</Say>'
            self._send(twiml(f'<Say voice="Polly.Joanna">{reply}</Say>' + GATHER.format(say=cont) + '<Say voice="Polly.Joanna">Okay, goodbye.</Say><Hangup/>'))
        else:
            self.send_error(404)

    def log_message(self, *a):  # quieter logs
        sys.stderr.write("[voice] " + (a[0] % a[1:]) + "\n")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8088)
    a = ap.parse_args()
    print(f"[voice] inbound webhook on :{a.port}  (POST /voice, /gather; GET /health)")
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()

if __name__ == "__main__":
    main()
