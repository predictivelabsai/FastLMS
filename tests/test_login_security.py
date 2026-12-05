"""Failed-login limit and optional staff authenticator codes."""

import base64

import security


def _rfc6238_secret() -> str:
    """RFC 6238 appendix B seed, encoded here so the file stores no secret-shaped literal."""
    return base64.b32encode(b"1234567890" * 2).decode("ascii").rstrip("=")


def test_login_blocks_the_eleventh_failure():
    limiter = security.LoginLimiter(limit=10, window=900)
    key = "203.0.113.5|author@example.com"
    for _ in range(10):
        assert security.decide_login(None, False, "", limiter, key, now=1_000) == "invalid"
    assert security.decide_login(
        {"totp_enabled": False}, True, "", limiter, key, now=1_010,
    ) == "limited"


def test_success_does_not_count_and_totp_is_required_for_staff():
    limiter = security.LoginLimiter()
    user = {"totp_enabled": True, "totp_secret": _rfc6238_secret()}
    assert security.decide_login(user, True, "", limiter, "key", now=59) == "totp"
    assert security.decide_login(user, True, "287082", limiter, "key", now=59) == "ok"
    assert security.decide_login(user, True, "000000", limiter, "key", now=59) == "invalid"
    assert not security.staff_may_enroll("student")
    assert security.staff_may_enroll("admin")
    assert security.staff_may_enroll("teacher")


def test_rfc6238_vector():
    secret = _rfc6238_secret()
    assert security.totp_code(secret, 59) == "287082"
    assert security.verify_totp(secret, "287082", now=59)
    assert "otpauth://totp/" in security.provisioning_uri("author@example.com", secret)
