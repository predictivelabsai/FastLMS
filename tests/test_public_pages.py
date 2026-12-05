"""Public guides are reachable with no session."""

from starlette.testclient import TestClient

import main


def test_public_pages_need_no_login_and_cover_both_languages():
    client = TestClient(main.app)
    index = client.get("/p")
    assert index.status_code == 200
    assert "Kasutusjuhend" in index.text
    for lang, marker in (("en", "unlimited courses"), ("et", "piiramatu arvu kursusi")):
        pricing = client.get(f"/p/{lang}/pricing")
        assert pricing.status_code == 200
        assert marker in pricing.text
        assert "JULIAN" in pricing.text
        assert "ülimuslik" in pricing.text or "prevails" in pricing.text
    guide = client.get("/p/en/user-guide")
    assert "AI is an assistant only" in guide.text
    assert "HTTPS" in guide.text
    assert "Moodle" in guide.text
    assert "reviewer" in guide.text
    et = client.get("/p/et/admin-guide")
    assert "TLS 1.2" in et.text
    assert "30 minuti" in et.text
    privacy = client.get("/p/et/privacy")
    assert "TODO" in privacy.text
    access = client.get("/p/en/accessibility")
    assert "WCAG 2.2" in access.text
    assert "self-assessed" in access.text
    dpa = client.get("/p/en/dpa")
    assert "template" in dpa.text.lower()
    protocol = client.get("/p/en/scorm-xapi")
    assert "cmi.core.score.raw" in protocol.text
    assert client.get("/p/en/ai-assistant").status_code == 200
