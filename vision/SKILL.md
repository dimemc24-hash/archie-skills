---
name: archie-vision
description: Analyze images via z-ai/glm-4.6v (OpenRouter). Archie capability v1 -- analyze and answer. Telegram photos automatically route through vision_analyze_tool to glm-4.6v.
version: "1.0.0"
author: hermes-dev
created: "2026-06-29"
tags: [archie, vision, image-analysis, ocr, telegram]
---

# Archie Vision v1 -- analyze and answer

Generic image analysis. Send an image, get a thorough description or a direct
answer to a specific question. Domain-agnostic. Archie answers in his voice.

## Model (confirmed 2026-06-29)

- Slug: z-ai/glm-4.6v
- Price: $0.0000003/token (~$0.30/M tokens prompt+completion)
- ALL vision uses this paid model. No free tier.
- Cost role: vision

## Files in this skill

  scripts/analyze.py           -- core async analyze() function
  tests/test_analyze_unit.py   -- 8 unit tests (network-free)

## The analyze() function

  from scripts.analyze import analyze   # add scripts/ to sys.path first

  result = await analyze(
      image="/path/to/local.jpg",    # or "https://..."
      question="What does this say?",  # optional; None = full description
      schema=None,                      # v1.1 hook: pass JSON schema -> structured output
  )

- image: local file path or http(s) URL
- question: if None -> thorough description surfacing text, numbers, dates, items
- schema: v1.1 reserved -- forces JSON extraction matching the schema
- Returns: plain text string (or structured JSON string if schema given)
- Raises ValueError for bad paths, RuntimeError for API/network failures

## Gateway integration (how Telegram photos reach glm-4.6v)

config.yaml sets:
  auxiliary:
    vision:
      provider: openrouter
      model: z-ai/glm-4.6v

This causes _explicit_aux_vision_override() to return True in image_routing.py,
which forces the "text" routing mode. The flow:

  Telegram photo -> PTB getFile download -> cache_image_from_bytes ->
  MessageType.PHOTO + media_urls -> _decide_image_input_mode() = "text" ->
  _enrich_message_with_vision() -> vision_analyze_tool(glm-4.6v) ->
  analysis prepended to user message -> Archie (glm-5.2) answers in his voice

Text-only messages are completely unaffected (guarded by event.media_urls
check at gateway/run.py line 9167).

## Verified standalone test (2026-06-29)

  HERMES_HOME= ~/.hermes/hermes-agent/venv/bin/python \
      ~/.hermes/skills/archie/vision/scripts/analyze.py \
      /path/to/image.jpg "What do you see?"

Tested: fjord/mountain JPEG. Model confirmed z-ai/glm-4.6v.
Tokens: 365 prompt + 188 completion = 553 total (~$0.000166).
gateway vision_analyze_tool also tested directly: success.

## Unit tests

  HERMES_HOME= ~/.hermes/hermes-agent/venv/bin/python -m pytest \
      ~/.hermes/skills/archie/vision/tests/test_analyze_unit.py -v
  # 8 passed: request shape, model name, temperature, schema hook,
  #           missing-file error, system prompt, base64, default prompt

## Gateway config backup

  ~/.hermes/config.yaml.bak-vision-v1-YYYYMMDD-HHMMSS
  (created before the auxiliary.vision change)

## Error handling in analyze()

- Local file not found: ValueError immediately
- API 5xx / network timeout: retry once (2s backoff), then RuntimeError
- API 4xx: RuntimeError immediately (no retry)
- Blurry/unreadable text: model says so explicitly (system prompt enforces this)
- Empty API response: RuntimeError

## For Archie's gateway voice

The gateway prepends the vision analysis as a [system note] before Archie's
turn. Archie sees: "[The user sent an image. Here's what I can see: ...]"
and answers in his voice with memory and follow-up capability.

## Follow-ons (v1.1+)

- B (capture-to-system): schema= + domain writer -> structured extraction
  e.g. paystub figures -> income engine field
- PDF->image ingestion (also B's job, per spec)
- Cost ledger: wire role="vision" into the real ledger when it supports it
- Album handling: currently processes first image, notes the rest
