"""Password minimum of 12 characters on signup, reset and change."""

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace

from fasthtml.common import to_xml

from components import account_auth


def test_policy_rejects_eleven_characters_and_accepts_twelve():
    assert account_auth.MIN_PASSWORD_LENGTH >= 12
    assert account_auth.password_policy_error("a" * 11)
    assert account_auth.password_policy_error("a" * 12) is None
    assert account_auth.password_policy_error("")


def test_account_store_register_and_reset_use_twelve_characters(tmp_path, monkeypatch):
    monkeypatch.setenv("FASTSME_AUTH_DB", str(tmp_path / "accounts.sqlite"))
    store = account_auth.AccountStore()
    monkeypatch.setattr(store, "_send_action", lambda *args: True)
    short_ok, short_message = store.register("person@example.com", "a" * 11, "Person", "student")
    assert not short_ok
    assert "12" in short_message
    ok, _message = store.register("person@example.com", "b" * 12, "Person", "student")
    assert ok
    assert store.reset("not-a-token", "short-pass") is False


def test_signup_and_invitation_forms_require_twelve_characters():
    os.environ.setdefault("FASTSME_AUTH_DB", str(Path(tempfile.mkdtemp()) / "accounts.sqlite"))
    import main

    request = SimpleNamespace(
        query_params={}, session={}, cookies={},
        headers={"host": "fastlearn.school", "accept-language": "en"},
    )
    signup = to_xml(main.register_page(request))
    assert 'minlength="12"' in signup
    assert "at least 12 characters" in signup
    source = Path("main.py").read_text(encoding="utf-8")
    change = source.split("async def change_password", 1)[1].split("async def save_ai_switch", 1)[0]
    invite = source.split("async def accept_invitation", 1)[1].split("@app.get", 1)[0]
    assert "password_policy_error" in change
    assert "password_policy_error" in invite
    assert "minlength=6" not in source
    assert "password+min+6" not in source
