"""EU-hosted Mistral client for the tutor and authoring assistant.

Learner and course text is sent only to Mistral La Plateforme (EU) or to a
Mistral-compatible base URL that is not a known US LLM host. US providers
are refused before any network call.
"""

from __future__ import annotations

import json
import os
import re
from urllib.parse import urlparse

import httpx

EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
EU_PROVIDER = "mistral"
DEFAULT_BASE_URL = "https://api.mistral.ai/v1"
DEFAULT_MODEL = "mistral-small-latest"
BLOCKED_PROVIDERS = {"xai", "openai", "anthropic", "google"}
BLOCKED_HOSTS = {
    "api.openai.com",
    "api.x.ai",
    "api.anthropic.com",
    "generativelanguage.googleapis.com",
    "api.groq.com",
    "api.together.xyz",
    "api.fireworks.ai",
    "openrouter.ai",
    "api.deepseek.com",
}
DISABLED_VALUES = {"0", "false", "no", "off"}


class EuLlmError(RuntimeError):
    """Raised when a tutor call must not leave the EU Mistral path."""


def redact_personal_data(text: str, names: tuple[str, ...] | list[str] = ()) -> str:
    """Remove email addresses and the current user's name before a prompt is sent."""
    cleaned = EMAIL_RE.sub("[email]", text or "")
    for name in names:
        token = " ".join(str(name or "").split())
        if len(token) < 3:
            continue
        cleaned = re.sub(re.escape(token), "[name]", cleaned, flags=re.I)
    return cleaned


def env_assistant_enabled() -> bool:
    return os.getenv("AI_ASSISTANT_ENABLED", "true").strip().lower() not in DISABLED_VALUES


def assistant_enabled(conn=None) -> bool:
    """Env kill-switch and the single-organisation database switch must both allow AI."""
    if not env_assistant_enabled():
        return False
    if conn is None:
        return True
    import sqlalchemy as sa

    import db

    try:
        nested = conn.begin_nested()
        value = conn.execute(sa.text(
            f"SELECT enabled FROM {db.S}.ai_assistant_settings WHERE id = 1"
        )).scalar()
        nested.commit()
    except Exception:
        return True
    return True if value is None else bool(value)


def set_assistant_enabled(conn, enabled: bool) -> None:
    import sqlalchemy as sa

    import db

    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.ai_assistant_settings (id, enabled, updated_at)
        VALUES (1, :enabled, now())
        ON CONFLICT (id) DO UPDATE SET enabled = EXCLUDED.enabled, updated_at = now()
    """), {"enabled": bool(enabled)})


def _model_name() -> str:
    explicit = (os.getenv("MISTRAL_MODEL") or "").strip()
    if explicit:
        return explicit
    legacy = (os.getenv("DEFAULT_MODEL") or "").strip()
    if legacy and not legacy.startswith(("grok", "gpt-", "claude", "gemini")):
        return legacy
    return DEFAULT_MODEL


def tutor_config() -> dict:
    """Return the EU Mistral settings, or refuse before any socket is opened."""
    provider = (os.getenv("MODEL_PROVIDER") or os.getenv("LLM_PROVIDER") or EU_PROVIDER).strip().lower()
    if provider in BLOCKED_PROVIDERS or provider != EU_PROVIDER:
        raise EuLlmError(
            "This assistant only calls EU-hosted Mistral. "
            f"Set MODEL_PROVIDER=mistral. {provider} is disabled so learner and course data "
            "is not sent to a non-EU API."
        )
    if not env_assistant_enabled():
        raise EuLlmError("The AI assistant is turned off for this organisation.")
    base_url = (os.getenv("MISTRAL_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
    host = (urlparse(base_url).hostname or "").lower()
    if host in BLOCKED_HOSTS or not host:
        raise EuLlmError(
            "MISTRAL_BASE_URL is not an allowed EU Mistral endpoint. "
            f"The default is {DEFAULT_BASE_URL}."
        )
    api_key = os.getenv("MISTRAL_API_KEY", "").strip()
    if not api_key:
        raise EuLlmError(
            "MISTRAL_API_KEY is not set. On Coolify, set MISTRAL_API_KEY and "
            "MODEL_PROVIDER=mistral. The EU endpoint is https://api.mistral.ai/v1."
        )
    return {
        "provider": EU_PROVIDER,
        "model": _model_name(),
        "base_url": base_url,
        "api_key": api_key,
    }


def _token_from_line(line: str) -> str:
    if not line.startswith("data: ") or line == "data: [DONE]":
        return ""
    try:
        payload = json.loads(line[6:])
    except json.JSONDecodeError:
        return ""
    choices = payload.get("choices") or [{}]
    delta = choices[0].get("delta") or {}
    return str(delta.get("content") or "")


async def stream_chat(messages: list[dict], *, redact_names: tuple[str, ...] | list[str] = (), client=None):
    """Stream assistant tokens from EU Mistral. Yields text fragments only."""
    config = tutor_config()
    safe_messages = [
        {
            "role": item.get("role"),
            "content": redact_personal_data(str(item.get("content") or ""), redact_names),
        }
        for item in messages
        if item.get("role") in {"system", "user", "assistant"}
    ]
    owns_client = client is None
    client = client or httpx.AsyncClient(timeout=60)
    try:
        response = await client.post(
            config["base_url"] + "/chat/completions",
            headers={
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json",
            },
            json={"model": config["model"], "messages": safe_messages, "stream": True},
            follow_redirects=False,
        )
        response.raise_for_status()
        async for line in response.aiter_lines():
            token = _token_from_line(line)
            if token:
                yield token
    finally:
        if owns_client:
            await client.aclose()
