---
name: archie-closer-look
description: High-confidence vision EXTRACTION via a diverse 3-model swarm (glm-4.6v + gemini-2.5-flash + qwen3-vl) with per-field consensus and split-flagging. Use for HIGH-STAKES extraction where a wrong digit matters (numbers feeding a filing or the income/means engine); casual image Q&A stays single-model (the vision skill). ~$0.003/image.
version: "1.0.0"
author: hermes-dev
created: "2026-06-29"
tags: [archie, vision, extraction, ocr, consensus, closer-look]
---
# Archie closer-look -- diverse-swarm vision extraction

For when reading a number wrong is costly (a paystub feeding the income engine, a claim/
check amount onto a filing). Three DIFFERENT vision architectures extract the same fields
independently; closer_look reconciles per field and FLAGS any disagreement for human review.

## Why diverse, not repeated (empirically grounded 2026-06-29)
On a numbers-heavy doc, glm-4.6v misread $11,850 -> $11,830. The 3-family swarm caught it by
consensus and flagged the line. Repeating ONE model (temp 0) just repeats its error (false
consensus). Different architectures fail differently -- that is the value.

## Behavior
closer_look(image, fields) -> per-field {value, confidence: unanimous|majority|split, reads
(each model)} + a `splits` list of fields to human-verify + `all_unanimous`. Models are told
to return null for unreadable fields (never guess). All three are PAID (firm-safe).

## Stakes gating (the vision twin of consult_council)
Casual "what is in this photo" -> the vision skill (single glm-4.6v). closer-look is the
HIGH-STAKES extraction tier.

## Cost
~$0.003 / image (3 cheap vision calls; reconcile is programmatic/free). Scales with image
resolution. Negligible vs catching a wrong figure on a filing.

## Usage
  import sys; sys.path.insert(0, "scripts")
  from closer_look import closer_look
  r = closer_look("/path/img.png", ["gross_pay","net_pay","pay_period","employer"])
