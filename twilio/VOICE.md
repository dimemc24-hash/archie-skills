# Archie voice — make & receive calls (foundation)

State 2026-06-27: **outbound spoken calls work today**; **inbound + interactive is scaffolded** and
ready to stand up. Nothing here is wired to the live number yet (deliberate — it affects telephony).

## Make calls (works now)
```bash
python3 scripts/twilio.py call --to "+1225XXXXXXX" --say "Your hearing is set for Tuesday at 9am."
```
One-way: Archie speaks (Polly voice), then hangs up. From `TWILIO_FROM_NUMBER` (the 888 line).

## Receive calls (scaffolded — `voice_webhook.py`)
A caller dials Archie's number → Twilio POSTs to a webhook → Archie greets, listens (speech-to-text
by Twilio), asks Archie for a 1–2 sentence reply, speaks it, loops. Request/response, one turn at a
time. To turn it on:

1. **Run the webhook on DO** (host, not sandbox — it shells out to `hermes`):
   ```bash
   nohup python3 ~/.hermes/skills/archie/twilio/scripts/voice_webhook.py --port 8088 >~/voice.log 2>&1 &
   curl -s localhost:8088/health    # -> ok
   ```
2. **Expose it over HTTPS** (Twilio requires HTTPS). Easiest = a tunnel, no port-opening/TLS to manage:
   ```bash
   # one-time: install cloudflared, then:
   cloudflared tunnel --url http://localhost:8088
   # prints a public https URL like https://xxxx.trycloudflare.com
   ```
   (Alternative: open a port in ufw + Caddy/Let's Encrypt for a stable domain. The tunnel is fine to start.)
3. **Point the number at it** — Twilio console → Phone Numbers → +1XXXXXXXXXX → Voice → "A call comes in":
   Webhook `https://<tunnel>/voice` (HTTP POST). Or via API with the firm's creds. **Heads-up:** the
   888 line currently has whatever Voice config it had; setting this repurposes it for Archie. Confirm
   that's the line you want Archie answering before flipping it.

That's it — call the 888 line and Archie answers.

## Known limitations (it's a foundation)
- **Reply path**: a **direct glm-5.2 call** (fast, fits Twilio's ~15s webhook budget). The trade-off:
  it answers WITHOUT Archie's tools/memory (the full sandboxed agent was too slow per turn). Wiring
  the full agent in at low latency is the Media Streams upgrade below.
- **No Twilio signature check** yet — add `X-Twilio-Signature` validation before production so only
  Twilio can drive the webhook (TODO noted in `voice_webhook.py`).
- **One turn at a time** via `<Gather>` — not true full-duplex.
- The reply LLM call draws on the DO OpenRouter key (the $25/day-capped one). Cheap (glm), but note it.

## The real-time upgrade path (when you want it snappy)
Replace `<Gather>` with **Twilio Media Streams**: Twilio opens a WebSocket and streams call audio
to your server; you run **streaming STT** (faster-whisper local, or ElevenLabs/Groq) → feed text to
Archie → **streaming TTS** (ElevenLabs — key already in `.env`) → stream audio back. Sub-second,
barge-in-capable, real conversation. That's a dedicated build; this scaffold is the on-ramp and
proves the number→Archie→voice loop end to end first.
