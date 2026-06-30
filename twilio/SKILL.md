---
name: twilio
description: "Send SMS, place spoken voice calls, and (scaffolded) receive calls as Archie on the firm's Twilio number, on Morley's behalf."
version: 1.0.0
author: Morley (FSFAI)
license: proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [SMS, Voice, Twilio, Communication, Assistant]
prerequisites:
  env: [TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN]
  commands: [python3]
---

# Twilio — SMS & voice for Archie

Lets Archie text or call on the firm's Twilio number. Use ONLY when Morley asks you to send a
message or place a call. Confirm the destination number and the message wording back to Morley
before sending anything outward — texts and calls cost money and reach real people.

## Credentials
Reads from the environment (already set in `~/.hermes/.env`):
`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`. Optionally `TWILIO_FROM_NUMBER` to pin the sender;
otherwise the script auto-selects the account's first capable number.

## Commands
```bash
# List the firm's Twilio numbers and capabilities (do this first if unsure of the From number)
python3 scripts/twilio.py numbers

# Send an SMS
python3 scripts/twilio.py sms  --to "+1XXXXXXXXXX" --body "Reminder: 341 meeting tomorrow 9am."

# Place a call that speaks a message, then hangs up
python3 scripts/twilio.py call --to "+1XXXXXXXXXX" --say "Hi, this is an automated reminder from Diment and Associates."
```
- Numbers must be E.164 (`+1` + 10 digits for US).
- `call` uses inline TwiML `<Say>` (Amazon Polly voice, default `Polly.Joanna`). It is one-way
  (speaks, then ends) — it is NOT an interactive phone tree.
- Any Twilio error prints the API error body and exits non-zero; relay the reason to Morley.

## Voice — receiving calls (foundation; see VOICE.md)
Inbound + interactive voice is scaffolded in `scripts/voice_webhook.py` — Archie answers, listens
(Twilio speech-to-text), replies in 1–2 spoken sentences, loops one turn at a time. It is NOT wired
to the live number yet. To stand it up: run the webhook on the DO host, expose it over HTTPS (a
cloudflared tunnel is easiest), and point the 888 number's Voice webhook at it. Full runbook + the
real-time (Twilio Media Streams ↔ STT/TTS) upgrade path are in `VOICE.md`. Outbound (`call`) works today.

## Guardrails
- Outbound only. Do not mass-text. One recipient per call unless Morley lists several explicitly.
- **Confirmation rule:** Morley's explicit instruction ("text it to +122…") IS the confirmation —
  you do not need a separate "should I send this?" round-trip. But DO read back the exact message
  content and destination in your reply *after* sending (the SMS body is the proof of what went out).
  Only ask before sending when the message was your own composition, not a direct relay of data
  Morley asked you to send (e.g. an SSH key, a one-time code, a status update he requested).
- Inbound SMS/voice (the firm reception flow) is a SEPARATE system (Twilio TaskRouter) — not this skill.
