---
name: archie-consult-council
description: Get a second opinion / extra inference on a hard or consequential decision. Escalation-aware -- HIGH-stakes (security, auth, access control, money, firm/client data, cross-tenant, hard-to-reverse) routes to the FULL Fusion council (opus synth); low-stakes returns the cheap-paid FAST council as INPUT (not verdict). Use when a call is hard, consequential, or you want to pressure-test your reasoning.
version: "1.0.0"
author: hermes-dev
created: "2026-06-29"
tags: [archie, council, reasoning, second-opinion, escalation]
---

# Archie consult_council -- escalation-aware advisory council

When weighing a hard/consequential decision and an extra injection of compute would help,
consult the council. It does NOT replace your judgment -- it is input you integrate.

## Why escalation-aware (empirically grounded)
council_eval smoke (2026-06-29): on the canonical hard case (firm_id / access-control) the
cheap FAST council was UNANIMOUSLY WRONG -- 6/6 advisors agreed on the wrong answer (the
false-consensus hazard). So the cheap panel is NOT trusted on high-stakes calls.

## Behavior
- HIGH-stakes (security / auth / access-control / money / firm-or-client-data / cross-tenant /
  hard-to-reverse) -> FULL FUSION (opus synth). The validated path.
- LOW-stakes -> FAST council (cheap-paid backbone), returned as INPUT, not verdict.
- Stakes are auto-classified; on classifier failure it FAILS SAFE to HIGH (escalate when unsure).
- Privacy: sensitivity="firm" keeps it on paid tiers only (free tiers train on inputs).

## Usage
  python3 scripts/consult.py "QUESTION" [--context "..."] [--sensitivity firm|personal] [--force high|low]

Returns JSON {stakes, mode, verdict|opinions, guidance}. ALWAYS treat the output as input to
YOUR decision -- a unanimous panel can be confidently wrong.
