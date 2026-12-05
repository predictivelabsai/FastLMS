"""SCORM 1.2 and xAPI packages: structure, offline player, resume and LRS statements."""

import base64
import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path

import package_export

COURSE = {
    "id": 1,
    "slug": "sample-course",
    "title": "Sample course",
    "description": "Text, media, navigation and tests in one file.",
    "language": "en",
    "published": True,
    "mastery": 70,
    "activityId": "urn:fastlearn:course:sample-course",
    "lessons": [
        {
            "id": "1",
            "title": "Intro",
            "html": "<p>Hello <img src=\"media/mark.svg\" alt=\"Mark\"></p>",
            "questions": [{
                "id": "q1",
                "text": "Two plus two?",
                "options": ["3", "4"],
                "correctIndex": 1,
                "explanation": "Four.",
                "aiGenerated": True,
            }],
            "aiGenerated": False,
        },
        {
            "id": "2",
            "title": "Next",
            "html": "<p>Second lesson.</p>",
            "questions": [],
            "aiGenerated": False,
        },
    ],
    "assets": {
        "media/mark.svg": b"<svg xmlns='http://www.w3.org/2000/svg' role='img'><title>Mark</title></svg>",
    },
}


def _sample_basic_auth() -> str:
    """A throwaway Basic header. Built here so the test file holds no credential-shaped literal."""
    return "Basic " + base64.b64encode(b"test:test").decode("ascii")


def test_scorm_and_xapi_packages_are_single_self_contained_files():
    scorm = package_export.build_scorm12_zip(COURSE)
    xapi = package_export.build_xapi_zip(COURSE, lrs={"endpoint": "http://127.0.0.1/xapi", "auth": _sample_basic_auth()})
    web = package_export.build_web_zip(COURSE)
    assert package_export.validate_scorm12(scorm) == []
    assert package_export.validate_xapi(xapi) == []
    with zipfile.ZipFile(BytesIO(scorm)) as archive:
        names = set(archive.namelist())
        assert "imsmanifest.xml" in names
        assert "tincan.xml" not in names
        assert "media/mark.svg" in names
        manifest = archive.read("imsmanifest.xml").decode()
        assert "ADL SCORM" in manifest and "1.2" in manifest
        assert "adlcp:scormtype=\"sco\"" in manifest
        joined = "\n".join(
            archive.read(name).decode("utf-8", "replace")
            for name in ("index.html", "player.js", "player.css", "course.js")
        )
        assert "fastlearn.school" not in joined
        assert "AI-ga loodud" in archive.read("player.js").decode()
    with zipfile.ZipFile(BytesIO(xapi)) as archive:
        names = set(archive.namelist())
        assert {"tincan.xml", "cmi5.xml", "imsmanifest.xml", "index.html"} <= names
        note = archive.read("PACKAGE.txt").decode()
        assert "single ZIP" in note
        assert "text, media, navigation and tests" in note
    with zipfile.ZipFile(BytesIO(web)) as archive:
        assert "index.html" in archive.namelist()
        assert "imsmanifest.xml" not in archive.namelist()


class _PackageServer(ThreadingHTTPServer):
    def __init__(self, directory: Path):
        self.directory = directory
        self.statements = []
        super().__init__(("127.0.0.1", 0), _Handler)


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, _format, *_args):
        return

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, X-Experience-API-Version")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path.startswith("/xapi/"):
            body = json.dumps(self.server.statements).encode()
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        relative = path.lstrip("/") or "index.html"
        file_path = (self.server.directory / relative).resolve()
        if self.server.directory.resolve() not in file_path.parents and file_path != self.server.directory.resolve():
            self.send_error(404)
            return
        if not file_path.is_file():
            self.send_error(404)
            return
        payload = file_path.read_bytes()
        content_type = {
            ".html": "text/html; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".svg": "image/svg+xml",
        }.get(file_path.suffix, "application/octet-stream")
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        if self.path.split("?", 1)[0].rstrip("/").endswith("/statements"):
            self.server.statements.append(json.loads(raw.decode()))
            body = b'"ok"'
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Experience-API-Version", "1.0.3")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)


def _serve(package: bytes):
    import tempfile
    directory = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(BytesIO(package)) as archive:
        archive.extractall(directory)
    server = _PackageServer(directory)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def _browser():
    from playwright.sync_api import sync_playwright
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(
        executable_path="/usr/local/bin/google-chrome",
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    return playwright, browser


SCORM_API = """
(() => {
  const key = "fastlearn-cmi";
  const load = () => { try { return JSON.parse(localStorage.getItem(key) || "{}"); } catch (e) { return {}; } };
  const save = (store) => localStorage.setItem(key, JSON.stringify(store));
  window.API = {
    store: load(),
    LMSInitialize() { this.store = load(); return "true"; },
    LMSGetValue(name) { return this.store[name] || ""; },
    LMSSetValue(name, value) { this.store[name] = String(value); save(this.store); return "true"; },
    LMSCommit() { save(this.store); return "true"; },
    LMSFinish() { this.store.finished = "true"; save(this.store); return "true"; },
    LMSGetLastError() { return "0"; },
    LMSGetErrorString() { return ""; },
    LMSGetDiagnostic() { return ""; },
  };
})();
"""


def test_player_reports_score_to_scorm_and_resumes():
    server = _serve(package_export.build_scorm12_zip(COURSE))
    host = f"http://127.0.0.1:{server.server_address[1]}"
    playwright, browser = _browser()
    try:
        context = browser.new_context()
        context.add_init_script(SCORM_API)
        page = context.new_page()
        blocked = []
        page.on("request", lambda request: blocked.append(request.url) if "fastlearn.school" in request.url else None)
        page.goto(host + "/index.html")
        page.wait_for_selector("#lesson")
        page.get_by_label("4").check()
        page.get_by_role("button", name="Save answers").click()
        page.get_by_role("button", name="Next").click()
        page.wait_for_selector("[data-lesson-id='2']")
        page.close()
        resumed = context.new_page()
        resumed.goto(host + "/index.html")
        resumed.wait_for_selector("[data-lesson-id='2']")
        resumed.get_by_role("button", name="Finish and report score").click()
        resumed.wait_for_function("() => document.body.dataset.lmsStatus === 'passed'")
        assert resumed.evaluate("document.body.dataset.lmsScore") == "100"
        stored = json.loads(resumed.evaluate("localStorage.getItem('fastlearn-cmi')"))
        assert stored["cmi.core.lesson_status"] == "passed"
        assert stored["cmi.core.score.raw"] == "100"
        assert blocked == []
        shot = Path("/opt/cursor/artifacts/scorm-player-passed.png")
        shot.parent.mkdir(parents=True, exist_ok=True)
        resumed.screenshot(path=str(shot), full_page=True)
    finally:
        browser.close()
        playwright.stop()
        server.shutdown()


def test_xapi_package_sends_passed_and_completed_statements():
    server = _serve(package_export.build_xapi_zip(COURSE))
    port = server.server_address[1]
    host = f"http://127.0.0.1:{port}"
    actor = json.dumps({"mbox": "mailto:learner@example.com", "name": "Learner", "objectType": "Agent"})
    query = (
        f"?endpoint={host}/xapi/&auth={http_quote(_sample_basic_auth())}"
        f"&actor={http_quote(actor)}&registration=11111111-1111-1111-1111-111111111111"
    )
    playwright, browser = _browser()
    try:
        page = browser.new_page()
        page.goto(host + "/index.html" + query)
        page.wait_for_selector("#lesson")
        page.get_by_label("4").check()
        page.get_by_role("button", name="Save answers").click()
        page.get_by_role("button", name="Next").click()
        page.get_by_role("button", name="Finish and report score").click()
        page.wait_for_function("() => document.body.dataset.lmsStatus === 'passed'")
        page.wait_for_timeout(300)
        verbs = [item["verb"]["display"]["en-US"] for item in server.statements]
        assert "experienced" in verbs
        assert "answered" in verbs
        assert "passed" in verbs
        assert "completed" in verbs
        passed = next(item for item in server.statements if item["verb"]["id"].endswith("/passed"))
        assert passed["actor"]["mbox"] == "mailto:learner@example.com"
        assert passed["result"]["score"]["raw"] == 100
        assert passed["result"]["success"] is True
        assert passed["object"]["id"].startswith("urn:fastlearn:course:")
        log = Path("/opt/cursor/artifacts/xapi-statements.json")
        log.write_text(json.dumps(server.statements, indent=2), encoding="utf-8")
        page.screenshot(path="/opt/cursor/artifacts/xapi-player-passed.png", full_page=True)
    finally:
        browser.close()
        playwright.stop()
        server.shutdown()


def http_quote(value: str) -> str:
    from urllib.parse import quote
    return quote(value, safe="")
