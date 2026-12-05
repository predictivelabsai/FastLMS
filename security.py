"""Login rate limit and optional authenticator codes for staff.

POST /auth/login counts failed attempts for an address and client.
Ten failures in fifteen minutes are refused. Admins, teachers and
instructors can turn on a time-based one-time code. Students cannot.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time

STAFF_ROLES = {"admin", "teacher", "instructor"}
LOGIN_LIMIT = 10
LOGIN_WINDOW = 900


class LoginLimiter:
    def __init__(self, limit: int = LOGIN_LIMIT, window: int = LOGIN_WINDOW):
        self.limit = limit
        self.window = window
        self._failures: dict[str, list[float]] = {}

    def too_many(self, key: str, now: float | None = None) -> bool:
        moment = time.time() if now is None else now
        recent = [stamp for stamp in self._failures.get(key, []) if stamp > moment - self.window]
        self._failures[key] = recent
        return len(recent) >= self.limit

    def record_failure(self, key: str, now: float | None = None) -> None:
        moment = time.time() if now is None else now
        recent = [stamp for stamp in self._failures.get(key, []) if stamp > moment - self.window]
        recent.append(moment)
        self._failures[key] = recent


login_limiter = LoginLimiter()


def decide_login(user: dict | None, password_ok: bool, code: str, limiter: LoginLimiter, key: str, now: float | None = None) -> str:
    """Return limited, invalid, totp or ok. Failures are recorded here."""
    if limiter.too_many(key, now):
        return "limited"
    if not user or not password_ok:
        limiter.record_failure(key, now)
        return "invalid"
    if user.get("totp_enabled"):
        if not str(code or "").strip():
            return "totp"
        if not verify_totp(str(user.get("totp_secret") or ""), str(code), now=now):
            limiter.record_failure(key, now)
            return "invalid"
    return "ok"


def new_secret() -> str:
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def _key(secret: str) -> bytes:
    padded = secret.strip().upper()
    padded += "=" * ((8 - len(padded) % 8) % 8)
    return base64.b32decode(padded, casefold=True)


def totp_code(secret: str, at: float, step: int = 30, digits: int = 6) -> str:
    counter = int(at // step)
    digest = hmac.new(_key(secret), counter.to_bytes(8, "big"), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = int.from_bytes(digest[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(binary % (10 ** digits)).zfill(digits)


def verify_totp(secret: str, code: str, now: float | None = None, window: int = 1) -> bool:
    cleaned = "".join(ch for ch in str(code or "") if ch.isdigit())
    if len(cleaned) != 6 or not secret:
        return False
    moment = time.time() if now is None else now
    for offset in range(-window, window + 1):
        expected = totp_code(secret, moment + offset * 30)
        if hmac.compare_digest(expected, cleaned):
            return True
    return False


def staff_may_enroll(role: str | None) -> bool:
    return role in STAFF_ROLES


def provisioning_uri(email: str, secret: str) -> str:
    from urllib.parse import quote
    label = quote(f"FastLearn:{email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer=FastLearn&algorithm=SHA1&digits=6&period=30"


def register(app, require_login):
    from fasthtml.common import A, Button, Code, Div, Form, H1, Input, Label, P
    from starlette.responses import RedirectResponse
    import sqlalchemy as sa
    import db
    from components.layout import app_shell

    @app.get("/auth/totp")
    def totp_page(req):
        if not req.session.get("pending_totp_user_id"):
            return RedirectResponse("/auth/login", status_code=303)
        error = req.query_params.get("error", "")
        return app_shell(
            Div(
                H1("Authenticator code"),
                (P(error, cls="form-error") if error else ""),
                P("Enter the 6-digit code from your authenticator app."),
                Form(
                    Label("Code", cls="form-label"),
                    Input(name="code", inputmode="numeric", autocomplete="one-time-code", required=True, cls="form-input"),
                    Button("Continue", type="submit", cls="btn btn-primary"),
                    method="post", action="/auth/totp", cls="strategy-form",
                ),
                cls="page-content",
            ),
            user=None, active=None, lang="en", current_path="/auth/totp",
        )

    @app.post("/auth/totp")
    async def totp_post(req):
        user_id = req.session.get("pending_totp_user_id")
        if not user_id:
            return RedirectResponse("/auth/login", status_code=303)
        form = await req.form()
        client = req.client.host if req.client else "local"
        key = f"{client}|totp|{user_id}"
        with db.begin() as conn:
            user = db.get_user(conn, int(user_id))
        if not user:
            return RedirectResponse("/auth/login", status_code=303)
        decision = decide_login(user, True, str(form.get("code") or ""), login_limiter, key)
        if decision == "limited":
            return RedirectResponse("/auth/login?error=Too+many+attempts.+Try+again+later.", status_code=303)
        if decision != "ok":
            return RedirectResponse("/auth/totp?error=That+code+is+not+valid.", status_code=303)
        req.session.pop("pending_totp_user_id", None)
        req.session["user_id"] = user["id"]
        return RedirectResponse("/app", status_code=303)

    @app.get("/app/profile/security")
    def security_page(req):
        user, redir = require_login(req)
        if redir:
            return redir
        if not staff_may_enroll(user.get("role")):
            return RedirectResponse("/app/profile", status_code=303)
        pending = req.session.get("pending_totp_secret") or ""
        content = Div(
            H1("Sign-in security"),
            P("Optional for admins and authors. Students cannot turn this on."),
            P("Authenticator is on." if user.get("totp_enabled") else "Authenticator is off."),
            (Div(
                P("Add this secret to your authenticator, then enter a code to confirm."),
                Code(pending),
                P(provisioning_uri(user["email"], pending)),
                Form(
                    Input(name="code", inputmode="numeric", required=True, cls="form-input"),
                    Button("Confirm authenticator", type="submit", cls="btn btn-primary"),
                    method="post", action="/app/profile/security/confirm", cls="strategy-form",
                ),
            ) if pending else Form(
                Button("Turn on authenticator", type="submit", cls="btn btn-primary"),
                method="post", action="/app/profile/security/start",
            )),
            (Form(
                Input(name="code", inputmode="numeric", required=True, cls="form-input"),
                Button("Turn off authenticator", type="submit", cls="btn btn-secondary"),
                method="post", action="/app/profile/security/disable", cls="strategy-form",
            ) if user.get("totp_enabled") else ""),
            A("Back to profile", href="/app/profile"),
            cls="page-content",
        )
        return app_shell(content, user=user, active=None, lang="en", current_path="/app/profile/security")

    @app.post("/app/profile/security/start")
    def security_start(req):
        user, redir = require_login(req)
        if redir:
            return redir
        if not staff_may_enroll(user.get("role")):
            return RedirectResponse("/app/profile", status_code=303)
        req.session["pending_totp_secret"] = new_secret()
        return RedirectResponse("/app/profile/security", status_code=303)

    @app.post("/app/profile/security/confirm")
    async def security_confirm(req):
        user, redir = require_login(req)
        if redir:
            return redir
        secret = req.session.get("pending_totp_secret") or ""
        form = await req.form()
        if not staff_may_enroll(user.get("role")) or not verify_totp(secret, str(form.get("code") or "")):
            return RedirectResponse("/app/profile/security?error=code", status_code=303)
        with db.begin() as conn:
            conn.execute(sa.text(f"""
                UPDATE {db.S}.users SET totp_secret = :secret, totp_enabled = true WHERE id = :id
            """), {"secret": secret, "id": user["id"]})
        req.session.pop("pending_totp_secret", None)
        return RedirectResponse("/app/profile/security", status_code=303)

    @app.post("/app/profile/security/disable")
    async def security_disable(req):
        user, redir = require_login(req)
        if redir:
            return redir
        form = await req.form()
        if not verify_totp(str(user.get("totp_secret") or ""), str(form.get("code") or "")):
            return RedirectResponse("/app/profile/security?error=code", status_code=303)
        with db.begin() as conn:
            conn.execute(sa.text(f"""
                UPDATE {db.S}.users SET totp_secret = NULL, totp_enabled = false WHERE id = :id
            """), {"id": user["id"]})
        return RedirectResponse("/app/profile/security", status_code=303)
