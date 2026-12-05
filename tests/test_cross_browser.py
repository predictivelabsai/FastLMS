"""Player and authoring screenshots in Chromium, Firefox and WebKit.

Chromium is the system Chrome build. Firefox and WebKit are the
Playwright browsers. The test skips when those browsers are not installed.
"""

import io
import os
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

os.environ.setdefault("APP_ENV", "test")

import package_export
import main

SHOTS = Path(__file__).resolve().parents[1] / "docs" / "cross_browser"
ARTIFACTS = Path("/opt/cursor/artifacts")
VIEWPORTS = {"desktop": {"width": 1280, "height": 800}, "mobile": {"width": 390, "height": 844}}

COURSE = {
    "id": 1,
    "slug": "responsive-course",
    "title": "Responsive course",
    "description": "Player check.",
    "language": "en",
    "published": True,
    "mastery": 0,
    "activityId": "urn:fastlearn:course:responsive-course",
    "lessons": [{
        "id": "1",
        "title": "Intro",
        "html": "<h2>Welcome</h2><p>A short lesson for the browser check.</p>",
        "questions": [{"id": "q1", "text": "Ready?", "options": ["No", "Yes"], "correctIndex": 1, "explanation": "Yes."}],
    }],
    "assets": {},
}


class _Handler(BaseHTTPRequestHandler):
    directory: Path

    def do_GET(self):
        path = self.directory / self.path.split("?", 1)[0].lstrip("/")
        if not path.is_file():
            self.send_error(404)
            return
        kind = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}.get(path.suffix, "application/octet-stream")
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


def _player_server():
    directory = Path("/tmp/cross-browser-player")
    directory.mkdir(exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(package_export.build_web_zip(COURSE))) as archive:
        archive.extractall(directory)
    _Handler.directory = directory
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _app_server():
    import socket
    import time
    import uvicorn
    config = uvicorn.Config(main.app, host="127.0.0.1", port=8771, log_level="error")
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", 8771), timeout=0.2):
                return server
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("authoring server did not start")


def _browser(playwright, name):
    if name == "chromium":
        return playwright.chromium.launch(
            executable_path="/usr/local/bin/google-chrome",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
    return getattr(playwright, name).launch()


@pytest.fixture(scope="module")
def origins():
    player = _player_server()
    _app_server()
    yield {
        "player": f"http://127.0.0.1:{player.server_address[1]}/index.html",
        "authoring": "http://127.0.0.1:8771/p/en/authoring-sample",
    }
    player.shutdown()


def test_player_and_authoring_in_three_browsers(origins):
    from playwright.sync_api import sync_playwright
    SHOTS.mkdir(parents=True, exist_ok=True)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    playwright = sync_playwright().start()
    try:
        for name in ("chromium", "firefox", "webkit"):
            try:
                browser = _browser(playwright, name)
            except Exception as exc:
                pytest.skip(f"{name} is not installed: {exc}")
            for surface, url in origins.items():
                for viewport, size in VIEWPORTS.items():
                    page = browser.new_page(viewport=size)
                    page.goto(url)
                    page.wait_for_selector("h1, h2")
                    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
                    assert overflow <= 1, f"{name} {surface} {viewport} overflows by {overflow}px"
                    shot = SHOTS / f"{name}-{surface}-{viewport}.png"
                    page.screenshot(path=str(shot), full_page=True)
                    if ARTIFACTS.exists():
                        page.screenshot(path=str(ARTIFACTS / shot.name), full_page=True)
                    page.close()
            browser.close()
    finally:
        playwright.stop()
