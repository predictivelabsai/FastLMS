"""Voice tutor security, prompt grounding, and client wiring regressions."""

import os
import tempfile
from pathlib import Path

from fasthtml.common import to_xml

_AUTH_TEMP = tempfile.TemporaryDirectory(prefix="fastlearn-voice-tests-")
os.environ["FASTSME_AUTH_DB"] = str(Path(_AUTH_TEMP.name) / "accounts.sqlite")

import main
import voice
from components.layout import page_head


def test_voice_routes_and_client_are_loaded():
    paths = {route.path for route in main.app.routes}
    assert "/app/voice/session" in paths
    assert "/app/voice/transcript" in paths
    assert 'src="/static/voice.js"' in to_xml(page_head("Tutor"))


def test_voice_prompt_is_role_aware_language_aware_and_thread_grounded():
    prompt = voice._voice_instructions(
        {"role": "student"},
        {"context": {"role": "teacher"}},
        [
            {"role": "user", "content": "Help me teach fractions."},
            {"role": "assistant", "content": "Start with visual pieces."},
        ],
        "et",
    )
    assert "Help the teacher" in prompt
    assert "Help me teach fractions" in prompt
    assert "visual pieces" in prompt
    assert "Vasta eesti keeles" in prompt


def test_voice_session_route_does_not_call_a_us_provider():
    source = Path("voice.py").read_text(encoding="utf-8")
    assert "api.x.ai" not in source
    assert "XAI_API_KEY" not in source
    assert "non-EU provider" in source


def test_voice_browser_does_not_open_a_us_realtime_socket():
    source = Path("static/voice.js").read_text()
    assert "api.x.ai" not in source
    assert "xai-client-secret" not in source
    assert "XAI_API_KEY" not in source
    assert "voice-sonogram" not in source  # Web uses semantic voice-wave classes.
