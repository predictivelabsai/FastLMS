"""Optional live smoke for the EU Mistral tutor. Not part of the default suite.

Run it explicitly when a key is available:

    MISTRAL_API_KEY=... python3 -m pytest tests/llm_test.py -q -s
"""

from __future__ import annotations

import os

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from byok import llm as llm_factory
from eu_llm import EuLlmError


pytestmark = pytest.mark.skipif(
    not os.getenv("MISTRAL_API_KEY") or os.getenv("RUN_MISTRAL_SMOKE") != "1",
    reason="Set MISTRAL_API_KEY and RUN_MISTRAL_SMOKE=1 to call EU Mistral",
)


def test_mistral_eu_smoke():
    os.environ["MODEL_PROVIDER"] = "mistral"
    model = llm_factory.build_chat_model(
        "mistral", os.environ["MISTRAL_API_KEY"], llm_factory.house_model("mistral"),
        temperature=0, streaming=False,
    )
    response = model.invoke([
        SystemMessage(content="Follow the user's formatting instruction exactly."),
        HumanMessage(content="Reply with exactly FASTLEARN_MISTRAL_OK and nothing else."),
    ])
    content = str(response.content).strip()
    assert content == "FASTLEARN_MISTRAL_OK", content


def test_us_provider_is_not_used_for_the_smoke():
    with pytest.raises(EuLlmError):
        llm_factory.build_chat_model("openai", "sk-test")
    with pytest.raises(EuLlmError):
        llm_factory.build_chat_model("xai", "xai-test")
    with pytest.raises(EuLlmError):
        llm_factory.build_chat_model("anthropic", "sk-ant-test")
