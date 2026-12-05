"""The tutor and authoring client must stay on EU Mistral."""

import json
from pathlib import Path

import httpx
import pytest

import eu_llm
from byok import llm as llm_factory
from eu_llm import EuLlmError


def test_us_providers_are_refused_before_any_request(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    for provider in ("xai", "openai", "anthropic", "google"):
        monkeypatch.setenv("MODEL_PROVIDER", provider)
        with pytest.raises(EuLlmError):
            eu_llm.tutor_config()
        with pytest.raises(EuLlmError):
            llm_factory.build_chat_model(provider, "test-key")


def test_blocked_host_is_refused_even_if_named_mistral(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "mistral")
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    monkeypatch.setenv("MISTRAL_BASE_URL", "https://api.openai.com/v1")
    with pytest.raises(EuLlmError):
        eu_llm.tutor_config()
    with pytest.raises(EuLlmError):
        llm_factory.build_chat_model("mistral", "test-key")


def test_personal_data_is_removed_and_the_call_stays_on_mistral(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "mistral")
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    monkeypatch.setenv("MISTRAL_BASE_URL", "https://api.mistral.ai/v1")
    monkeypatch.delenv("MISTRAL_MODEL", raising=False)
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["host"] = request.url.host
        seen["body"] = json.loads(request.content.decode())
        assert request.headers["authorization"] == "Bearer test-key"
        body = 'data: {"choices":[{"delta":{"content":"Tere"}}]}\n\ndata: [DONE]\n\n'
        return httpx.Response(200, text=body)

    async def run():
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        tokens = []
        async for token in eu_llm.stream_chat(
            [
                {"role": "system", "content": "Tutor Ada Lovelace at ada@example.com"},
                {"role": "user", "content": "Email me at ada@example.com"},
            ],
            redact_names=("Ada Lovelace",),
            client=client,
        ):
            tokens.append(token)
        await client.aclose()
        return "".join(tokens)

    import asyncio
    assert asyncio.run(run()) == "Tere"
    assert seen["host"] == "api.mistral.ai"
    assert seen["url"].endswith("/chat/completions")
    encoded = json.dumps(seen["body"])
    assert "ada@example.com" not in encoded
    assert "Ada Lovelace" not in encoded
    assert "[email]" in encoded
    assert "[name]" in encoded


def test_runtime_sources_do_not_call_us_llm_hosts():
    for relative in ("main.py", "voice.py", "static/voice.js", "byok/llm.py"):
        source = Path(relative).read_text(encoding="utf-8")
        assert "https://api.x.ai" not in source
        assert "https://api.openai.com" not in source
        assert "https://api.anthropic.com" not in source


def test_assistant_env_switch_blocks_configuration(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "mistral")
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    monkeypatch.setenv("AI_ASSISTANT_ENABLED", "false")
    with pytest.raises(EuLlmError):
        eu_llm.tutor_config()
