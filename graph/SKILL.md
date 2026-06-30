---
name: graph
description: "Read/send firm email, read/create calendar events, and reach SharePoint/OneDrive files via Microsoft Graph (app-only)."
version: 1.0.0
author: Morley (FSFAI)
license: proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [Email, Calendar, Files, Microsoft365, Graph, Assistant]
prerequisites:
  env: [GRAPH_CLIENT_ID, GRAPH_TENANT_ID, GRAPH_CLIENT_SECRET]
  commands: [python3]
---

# Microsoft Graph — firm email / calendar / files for Archie

App-only (client-credentials) access to the firm's Microsoft 365 tenant. Because auth is
app-only, every mailbox/calendar action targets a specific user by UPN (e.g.
`Bot_Account@dimentfirm.com`). Known firm mailboxes include those in `COMMS_MAILBOXES`
(Bot_Account, info, mcd, trs, ccd, amh, ctp, cap, klc, pss, mps @dimentfirm.com).

## Credentials
Reads from the environment (set in `~/.hermes/.env`):
`GRAPH_CLIENT_ID`, `GRAPH_TENANT_ID`, `GRAPH_CLIENT_SECRET`.

## Commands
```bash
# Verify auth works (no mailbox needed)
python3 scripts/graph.py token

# Recent mail in a mailbox
python3 scripts/graph.py mail-list --mailbox Bot_Account@dimentfirm.com --top 5

# Send mail AS a firm mailbox
python3 scripts/graph.py mail-send --from Bot_Account@dimentfirm.com --to someone@example.com \
    --subject "Document received" --body "Thanks, we got your paystubs."

# Calendar
python3 scripts/graph.py events-list  --mailbox mcd@dimentfirm.com --top 10
python3 scripts/graph.py event-create --mailbox mcd@dimentfirm.com --subject "Call w/ client" \
    --start 2026-07-01T15:00:00 --end 2026-07-01T15:30:00 --tz America/Chicago --attendee client@example.com

# Anything else (files/SharePoint/sites): generic Graph passthrough
python3 scripts/graph.py get  --path "/sites/root"
python3 scripts/graph.py get  --path "/users/Bot_Account@dimentfirm.com/drive/root/children"
python3 scripts/graph.py post --path "/users/<upn>/sendMail" --json '{...}'
```

## Permissions note (read before debugging)
A `403` from any command means the Azure app registration lacks the matching **application**
permission (with admin consent) — e.g. `Mail.Read`, `Mail.Send`, `Calendars.ReadWrite`,
`Files.Read.All`, `Sites.Read.All`. That is an Azure-side grant, not a script bug. `token`
succeeding but `mail-list` 403-ing pinpoints exactly which permission to add.

## Guardrails
- Confirm recipient + content with Morley before `mail-send` or `event-create` (outward-facing).
- Treat mailbox contents as confidential client data; summarize, don't dump, unless asked.
- This is the firm tenant — never send from a mailbox Morley didn't name.
