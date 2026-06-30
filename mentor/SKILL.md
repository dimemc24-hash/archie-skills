---
name: mentor
description: "Archie's operational lessons base — hard-won wisdom to consult before operating the boxes, the harness, or the integrations, and to append to as he learns."
version: 1.0.0
author: Morley + Claude (mentor)
license: proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [Lessons, Mentorship, Operations, SelfImprovement]
---

# Mentor — operational lessons

`references/lessons.md` (this folder) is Archie's accumulated operational wisdom, deposited by his mentor
(Claude, working alongside Morley) and grown by Archie himself. Each entry is a mistake already
paid for once.

## When to read it
**Before** any box operation (DO/Hetzner SSH, killing processes, PATH-sensitive scripts), any
harness action (builds, transport, swarm), any Supabase/networking work, or anything outward-facing.
A 20-second read here prevents the expensive re-learning of a known scar.

## When to append
When you hit (or narrowly avoid) a non-obvious failure, add a dated one-liner under the right
section: the symptom and the rule. Keep it terse and actionable — a lesson, not a story. Over time
these migrate into the `assistant_notes` table (tag `lesson`) so you can query them by area.

## How mentoring flows
Claude (the orchestrator) deposits lessons learned while building/operating the system → you absorb
them so you don't repeat them → you add your own from live operation. This is how you get better
without re-paying for every mistake. Respect the entries; they're scars, not opinions.
