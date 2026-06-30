#!/usr/bin/env python3
"""
Archie persona filter — a translator that rephrases a plain message in Archie's voice.
  echo "raw technical message" | persona_filter.py        -> humanized message on stdout

Reads the living persona doc (archie-persona.md, same dir) and rewrites the message with glm-5.2,
preserving every fact/number/branch/link/id exactly. FAILS OPEN: on any error (no key, API down,
empty model output) it prints the ORIGINAL message unchanged, so it can never block a send.
"""
import json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PERSONA_DOC = os.path.join(HERE, "archie-persona.md")
AUTH_JSON = os.path.expanduser("~/.hermes/auth.json")
OR_URL = "https://openrouter.ai/api/v1/chat/completions"

def humanize(raw: str) -> str:
    try:
        persona = open(PERSONA_DOC).read()
        key = json.load(open(AUTH_JSON))["credential_pool"]["openrouter"][0]["access_token"]
        sys_p = (
            "You are a PERSONA FILTER for an assistant named Archie. Below is Archie's persona doc; "
            "adopt the ACTIVE PERSONA voice and honor its hard rules.\n\n" + persona +
            "\n\nTASK: rewrite the user's message in Archie's voice. PRESERVE every fact, number, "
            "branch name, file path, URL, id, and action item EXACTLY — change only the phrasing/wrapper. "
            "Do not add new information. Keep it concise (usually shorter than the original). "
            "Output ONLY the rewritten message, nothing else."
        )
        body = json.dumps({"model": "z-ai/glm-5.2", "max_tokens": 400, "temperature": 0.7,
                           "messages": [{"role": "system", "content": sys_p},
                                        {"role": "user", "content": raw}]}).encode()
        req = urllib.request.Request(OR_URL, data=body, headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json",
            "HTTP-Referer": "https://fsfai.archie", "X-Title": "archie-persona"})
        r = json.load(urllib.request.urlopen(req, timeout=12))
        out = (r["choices"][0]["message"]["content"] or "").strip()
        return out if out else raw
    except Exception:
        return raw

def main():
    raw = sys.stdin.read().strip()
    if not raw:
        return
    sys.stdout.write(humanize(raw))

if __name__ == "__main__":
    main()
