"""LangChain chat-model factory for EU-hosted Mistral.

Authoring and evaluation calls go through Mistral La Plateforme, or through
``MISTRAL_BASE_URL`` when that host is an EU Mistral deployment. xAI, OpenAI,
Anthropic and Google are refused before a client is constructed.
"""
from __future__ import annotations

import os

from urllib.parse import urlparse

from eu_llm import BLOCKED_HOSTS, DEFAULT_BASE_URL, DEFAULT_MODEL, EuLlmError

# provider id -> display + defaults. Order defines the settings dropdown order.
PROVIDERS: dict[str, dict] = {
    "mistral": {
        "label": "Mistral (EU)",
        "env": "MISTRAL_API_KEY",
        "model": os.getenv("MISTRAL_MODEL", DEFAULT_MODEL),
        "base_url": os.getenv("MISTRAL_BASE_URL", DEFAULT_BASE_URL),
    },
}


def build_chat_model(provider: str, api_key: str, model: str | None = None,
                     temperature: float = 0.3, streaming: bool = True):
    """Return a LangChain chat model bound to EU Mistral."""
    provider = (provider or "mistral").lower()
    if provider not in PROVIDERS:
        raise EuLlmError(
            f"{provider} is disabled. FastLearn sends learner and course data only to "
            "EU-hosted Mistral. Set MODEL_PROVIDER=mistral and MISTRAL_API_KEY."
        )
    spec = PROVIDERS["mistral"]
    base_url = (os.getenv("MISTRAL_BASE_URL") or spec["base_url"] or DEFAULT_BASE_URL).strip().rstrip("/")
    host = (urlparse(base_url).hostname or "").lower()
    if host in BLOCKED_HOSTS or not host:
        raise EuLlmError(
            "MISTRAL_BASE_URL is not an allowed EU Mistral endpoint. "
            f"The default is {DEFAULT_BASE_URL}."
        )
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=model or os.getenv("MISTRAL_MODEL") or spec["model"],
        api_key=api_key,
        temperature=temperature,
        streaming=streaming,
        timeout=90,
        base_url=base_url,
    )


# --- deployment "house" key helpers ----------------------------------------

def house_provider() -> str:
    return (os.getenv("MODEL_PROVIDER") or os.getenv("LLM_PROVIDER") or "mistral").lower()


def house_key(provider: str | None = None) -> str:
    provider = provider or house_provider()
    if provider != "mistral":
        return ""
    return os.getenv("MISTRAL_API_KEY", "")


def house_model(provider: str | None = None) -> str:
    provider = provider or house_provider()
    if provider != "mistral":
        return ""
    return os.getenv("MISTRAL_MODEL") or os.getenv("MODEL_NAME") or DEFAULT_MODEL
