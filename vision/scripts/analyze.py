"""
archie/vision — analyze(image, question=None, schema=None)

Sends an image to glm-4.6v via OpenRouter (OpenAI-compatible vision format)
and returns the analysis as plain text.

Model: z-ai/glm-4.6v  ($0.30/M tokens, prompt; see PRICE_TABLE note below)
Role: "vision" (for cost ledger)

Usage:
    import asyncio
    from pathlib import Path
    import sys; sys.path.insert(0, str(Path(__file__).parent))
    from analyze import analyze
    result = await analyze(image="/path/to/img.jpg", question="What does this say?")
    print(result)
"""

import asyncio
import base64
import json
import logging
import os
from pathlib import Path
from typing import Optional, Any

import httpx

logger = logging.getLogger(__name__)

# Model slug confirmed via OpenRouter /api/v1/models on 2026-06-29
# Price: $0.0000003/token (~$0.30/M tokens prompt+completion)
# PRICE_TABLE entry: role="vision", model=VISION_MODEL
VISION_MODEL = "z-ai/glm-4.6v"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
VISION_TEMPERATURE = 0.2
VISION_TIMEOUT_S = 120.0
VISION_MAX_RETRIES = 1  # 1 retry after initial failure = 2 total attempts

SYSTEM_PROMPT = (
    "You are a precise document and image analyst. "
    "If asked a specific question, answer it directly and completely. "
    "If no question is given, describe the image thoroughly: surface all visible text, "
    "numbers, names, dates, amounts, deadlines, errors, and any actionable items. "
    "NEVER invent or guess text that is not clearly legible — if something is unreadable "
    "or ambiguous, say so explicitly. Accuracy over completeness."
)


def _get_openrouter_key() -> str:
    """Retrieve the OpenRouter API key from auth.json credential pool or env."""
    # Try env first
    env_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if env_key:
        return env_key

    # Try auth.json credential pool (Hermes default credential store)
    auth_path = Path.home() / ".hermes" / "auth.json"
    if auth_path.exists():
        try:
            with open(auth_path) as f:
                data = json.load(f)
            pool = data.get("credential_pool", {}).get("openrouter")
            if isinstance(pool, list) and pool:
                token = pool[0].get("access_token")
                if token:
                    return token
            elif isinstance(pool, str) and pool:
                return pool
        except Exception as e:
            logger.warning("vision: could not read auth.json: %s", e)

    raise RuntimeError(
        "No OpenRouter API key found. Set OPENROUTER_API_KEY or configure "
        "the credential pool in ~/.hermes/auth.json."
    )


def _image_to_base64_data_url(path: Path) -> str:
    """Convert a local image file to a base64 data URL."""
    MIME_MAP = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    suffix = path.suffix.lower()
    mime = MIME_MAP.get(suffix, "image/jpeg")
    data = path.read_bytes()
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{encoded}"


async def analyze(
    image: str,
    question: Optional[str] = None,
    schema: Optional[Any] = None,
    *,
    api_key: Optional[str] = None,
) -> str:
    """
    Analyze an image using glm-4.6v via OpenRouter.

    Args:
        image:    Local file path OR http(s) URL of the image.
        question: Optional question to answer about the image.
                  If None, returns a thorough description surfacing all
                  actionable items (text, numbers, dates, errors).
        schema:   Reserved for v1.1 structured extraction (B hook).
                  Pass a JSON schema dict to force structured output.
                  v1: always None -> prose response.
        api_key:  Override OpenRouter API key (for testing).

    Returns:
        Plain text analysis string.

    Raises:
        RuntimeError: if the API call fails after retries.
        ValueError:   if the image path/URL is invalid or unreadable.
    """
    key = api_key or _get_openrouter_key()

    # Build the image content part
    image_str = str(image)
    if image_str.startswith(("http://", "https://")):
        image_part = {
            "type": "image_url",
            "image_url": {"url": image_str},
        }
    else:
        img_path = Path(image_str).expanduser().resolve()
        if not img_path.exists():
            raise ValueError(f"Image file not found: {img_path}")
        data_url = _image_to_base64_data_url(img_path)
        image_part = {
            "type": "image_url",
            "image_url": {"url": data_url},
        }

    # Build the text content part
    user_question = question or (
        "Please thoroughly describe this image. Surface all visible text, numbers, "
        "names, dates, amounts, deadlines, errors, and any actionable items. "
        "Flag any text that is unclear or unreadable rather than guessing."
    )

    # v1.1 hook: if schema provided, append a structured extraction instruction
    if schema is not None:
        schema_str = json.dumps(schema, indent=2)
        user_question = (
            f"{user_question}\n\n"
            f"Return your response as valid JSON matching this schema:\n{schema_str}"
        )

    user_content = [
        {"type": "text", "text": user_question},
        image_part,
    ]

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    payload = {
        "model": VISION_MODEL,
        "messages": messages,
        "temperature": VISION_TEMPERATURE,
        "max_tokens": 2048,
    }

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/NousResearch/hermes-agent",
        "X-Title": "Archie Vision",
    }

    last_error: Optional[Exception] = None
    max_attempts = VISION_MAX_RETRIES + 1
    for attempt in range(1, max_attempts + 1):
        try:
            async with httpx.AsyncClient(timeout=VISION_TIMEOUT_S) as client:
                response = await client.post(
                    f"{OPENROUTER_BASE_URL}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

            # Extract the text response
            choices = data.get("choices", [])
            if not choices:
                raise RuntimeError(f"No choices in API response: {data}")

            content = choices[0].get("message", {}).get("content", "")
            if not content:
                raise RuntimeError(f"Empty content in API response: {data}")

            # Log usage for cost awareness (role=vision)
            usage = data.get("usage", {})
            logger.info(
                "vision[%s] usage: prompt=%s completion=%s total=%s tokens",
                VISION_MODEL,
                usage.get("prompt_tokens", "?"),
                usage.get("completion_tokens", "?"),
                usage.get("total_tokens", "?"),
            )

            return content.strip()

        except (httpx.TimeoutException, httpx.NetworkError) as e:
            last_error = e
            if attempt < max_attempts:
                wait = 2 ** attempt
                logger.warning(
                    "vision: transient error (attempt %d/%d), retrying in %ds: %s",
                    attempt, max_attempts, wait, e,
                )
                await asyncio.sleep(wait)
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if 400 <= status < 500:
                raise RuntimeError(
                    f"vision: API error {status}: {e.response.text[:300]}"
                ) from e
            last_error = e
            if attempt < max_attempts:
                wait = 2 ** attempt
                logger.warning(
                    "vision: server error %d (attempt %d/%d), retrying in %ds",
                    status, attempt, max_attempts, wait,
                )
                await asyncio.sleep(wait)
        except Exception as e:
            raise RuntimeError(f"vision: unexpected error: {e}") from e

    raise RuntimeError(
        f"vision: failed after {max_attempts} attempt(s): {last_error}"
    )


if __name__ == "__main__":
    """Quick CLI test: python3 analyze.py <image_path_or_url> [question]"""
    import sys
    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) < 2:
        print("Usage: python3 analyze.py <image_path_or_url> [question]")
        sys.exit(1)

    img_arg = sys.argv[1]
    q_arg = sys.argv[2] if len(sys.argv) > 2 else None

    async def _main():
        result = await analyze(image=img_arg, question=q_arg)
        print("=== VISION ANALYSIS ===")
        print(result)
        print("=== END ===")

    asyncio.run(_main())
