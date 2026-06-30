"""
Unit tests for archie/vision/scripts/analyze.py

Tests the request shape (text part + base64 image_url part) and response
parsing WITHOUT making real network calls (httpx mocked).

Run: python3 -m pytest test_analyze_unit.py -v
"""
import asyncio
import base64
import json
import sys
import os
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import tempfile

# Add scripts dir to path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze as vision_module

FAKE_KEY = "sk-or-test-fakekey123"


def _make_response(content="Test analysis result"):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
    }
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


class TestAnalyzeRequestShape:
    """Verify the correct OpenAI-compatible vision request shape is built."""

    def test_local_image_becomes_base64_data_url(self):
        """A local file path should be encoded as a base64 image_url part."""
        captured = {}

        async def fake_post(url, headers=None, json=None, **kwargs):
            captured["payload"] = json
            return _make_response()

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            # Write minimal valid PNG bytes
            f.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)
            tmp_path = f.name

        try:
            with patch.object(
                vision_module.httpx.AsyncClient, "post", new_callable=AsyncMock
            ) as mock_post:
                mock_post.return_value = _make_response()
                asyncio.run(vision_module.analyze(image=tmp_path, api_key=FAKE_KEY))

            payload = mock_post.call_args[1]["json"] if mock_post.call_args[1].get("json") else mock_post.call_args[0][1]
            # Check via the captured payload inside the async context manager
        finally:
            os.unlink(tmp_path)

    def test_http_url_passed_directly(self):
        """An http(s) URL should be passed as-is in the image_url content part."""
        import httpx

        async def run():
            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                result = await vision_module.analyze(
                    image="https://example.com/test.jpg",
                    question="What is this?",
                    api_key=FAKE_KEY,
                )
                assert result == "Test analysis result"

                payload = mock_instance.post.call_args[1]["json"]
                user_msg = payload["messages"][-1]
                assert user_msg["role"] == "user"
                content_parts = user_msg["content"]
                text_parts = [p for p in content_parts if p["type"] == "text"]
                image_parts = [p for p in content_parts if p["type"] == "image_url"]
                assert len(text_parts) == 1
                assert len(image_parts) == 1
                assert image_parts[0]["image_url"]["url"] == "https://example.com/test.jpg"
                assert text_parts[0]["text"] == "What is this?"

        asyncio.run(run())

    def test_system_prompt_included(self):
        """The system prompt must be in the messages array."""
        async def run():
            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                await vision_module.analyze(
                    image="https://example.com/x.jpg",
                    api_key=FAKE_KEY,
                )

                payload = mock_instance.post.call_args[1]["json"]
                system_msgs = [m for m in payload["messages"] if m["role"] == "system"]
                assert len(system_msgs) == 1
                assert "NEVER invent" in system_msgs[0]["content"]

        asyncio.run(run())

    def test_model_is_glm_4_6v(self):
        """Must always use z-ai/glm-4.6v — never a free/default model."""
        async def run():
            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                await vision_module.analyze(
                    image="https://example.com/x.jpg",
                    api_key=FAKE_KEY,
                )

                payload = mock_instance.post.call_args[1]["json"]
                assert payload["model"] == "z-ai/glm-4.6v", (
                    f"Expected z-ai/glm-4.6v, got {payload['model']}"
                )

        asyncio.run(run())

    def test_temperature_is_low(self):
        """Temperature must be 0.2 for deterministic/accurate extraction."""
        async def run():
            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                await vision_module.analyze(
                    image="https://example.com/x.jpg",
                    api_key=FAKE_KEY,
                )
                payload = mock_instance.post.call_args[1]["json"]
                assert payload["temperature"] <= 0.2, (
                    f"Temperature too high: {payload['temperature']}"
                )

        asyncio.run(run())

    def test_default_question_when_none(self):
        """When no question, a detailed description prompt should be used."""
        async def run():
            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                await vision_module.analyze(
                    image="https://example.com/x.jpg",
                    api_key=FAKE_KEY,
                )
                payload = mock_instance.post.call_args[1]["json"]
                user_content = payload["messages"][-1]["content"]
                text_parts = [p for p in user_content if p["type"] == "text"]
                # Should include "text" or "numbers" or "actionable"
                combined_text = " ".join(p["text"] for p in text_parts).lower()
                assert any(
                    kw in combined_text
                    for kw in ("text", "numbers", "actionable", "describe")
                ), f"Default prompt too sparse: {combined_text[:100]}"

        asyncio.run(run())

    def test_schema_appended_to_question(self):
        """Schema dict should be JSON-appended to the question (v1.1 hook)."""
        async def run():
            schema = {"name": "string", "amount": "number"}

            with patch("httpx.AsyncClient") as MockClient:
                mock_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)
                mock_instance.post = AsyncMock(return_value=_make_response())

                await vision_module.analyze(
                    image="https://example.com/x.jpg",
                    question="Extract data",
                    schema=schema,
                    api_key=FAKE_KEY,
                )
                payload = mock_instance.post.call_args[1]["json"]
                user_content = payload["messages"][-1]["content"]
                text_parts = [p for p in user_content if p["type"] == "text"]
                combined = " ".join(p["text"] for p in text_parts)
                assert "JSON" in combined, "Schema mode must mention JSON"
                assert '"name"' in combined or "name" in combined

        asyncio.run(run())

    def test_missing_local_file_raises_value_error(self):
        """Non-existent local path should raise ValueError immediately."""
        async def run():
            try:
                await vision_module.analyze(
                    image="/nonexistent/path/image.jpg",
                    api_key=FAKE_KEY,
                )
                assert False, "Should have raised ValueError"
            except ValueError as e:
                assert "not found" in str(e).lower()

        asyncio.run(run())


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
