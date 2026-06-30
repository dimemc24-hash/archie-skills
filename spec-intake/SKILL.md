---
name: spec-intake
description: "From a phone chat, capture a feature idea and queue it as a Stage-1 spec request — a host dev worker then authors + pushes the harness/spec bundle. Works on the casual (sandboxed) profile."
version: 1.0.0
author: Morley (FSFAI)
license: proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [Harness, Stage1, Intake, Phone]
prerequisites:
  env: [ARCHIE_SUPABASE_URL, ARCHIE_SUPABASE_SERVICE_KEY]
  commands: [python3]
---

# Spec intake — queue a build from chat (phone-drivable Stage 1)

This is how Morley starts a build from his phone WITHOUT the dev profile. You (the casual, sandboxed
`default` Archie) just talk it through and drop a request in the queue; a host-side worker
(`spec_worker.py`) with full access then authors the real bundle with Opus and pushes
`harness/spec/<id>`, and pings Morley. You never need GitHub or `/dev` for this.

## When to use
Morley says something like "let's build X", "queue a spec for Y", "I want a feature that…" — on the
casual profile (you can't reach `/dev` from chat; that's the whole point of this bridge).

## Flow
1. **Talk it through** until you can state, in Morley's words: the **feature** (what to build), the
   **area** (files/route it touches, if known), the **acceptance** (done-when), and any **notes**
   (design forks, "schema-free please", constraints). Keep it short — the worker's Opus pass does the
   heavy authoring; you're capturing intent, not writing the spec.
2. **Queue it:**
   ```bash
   python3 ~/.hermes/skills/archie/spec-intake/scripts/queue_spec.py \
     --feature "<what to build>" --area "<files/route>" --acceptance "<done when>" --notes "<forks/constraints>"
   ```
3. **Tell Morley** it's queued and that the dev worker will author + push it and message him when the
   `harness/spec/<id>` is ready (then he can kick the build with `stage2_build.py --run-id <id>`).

## What you do NOT do here
Don't try to author the build-spec/build-prompt/manifest yourself, and don't try to push — you're
sandboxed and that's the worker's job (Opus authoring + GitHub push on the host). Just capture clean
intent and queue it.
