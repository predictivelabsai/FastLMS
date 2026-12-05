"""One-file SCORM 1.2, xAPI/cmi5 and offline web exports.

Each ZIP is self-contained: lesson text, bundled media, navigation and tests.
The player does not request fastlearn.school. SCORM 1.2 reports
``cmi.core.lesson_status`` and ``cmi.core.score.raw``. The xAPI ZIP also
carries ``tincan.xml`` and ``cmi5.xml`` and posts experienced, answered,
passed/failed and completed statements to the launch LRS.
"""

from __future__ import annotations

import html
import io
import json
import os
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import bleach
import markdown as markdown_lib

import activities
import db
import design

ROOT = Path(__file__).resolve().parent
PLAYER_DIR = ROOT / "static" / "package"
STATIC_ROOT = (ROOT / "static").resolve()

ALLOWED_TAGS = [
    "p", "br", "hr", "h1", "h2", "h3", "h4", "ul", "ol", "li", "strong", "em",
    "code", "pre", "blockquote", "a", "img", "video", "source", "table", "thead",
    "tbody", "tr", "th", "td", "figure", "figcaption",
]
ALLOWED_ATTRIBUTES = {
    "a": ["href", "title"],
    "img": ["src", "alt"],
    "video": ["src", "controls"],
    "source": ["src", "type"],
    "td": ["colspan", "rowspan"],
    "th": ["colspan", "rowspan"],
}

_STATIC_REF = re.compile(r"""(?P<attr>src|href)=(?P<q>["'])(?P<url>/static/[^"']+)(?P=q)""")
_FASTLEARN_URL = re.compile(r"https?://(?:www\.)?fastlearn\.school[^\"'\s)]*", re.I)
_IFRAME = re.compile(r"<iframe\b[^>]*>.*?</iframe>", re.I | re.S)


def render_markdown(source: str) -> str:
    rendered = markdown_lib.markdown(source or "", extensions=["extra", "sane_lists"])
    cleaned = bleach.clean(rendered, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES, strip=True)
    cleaned = _IFRAME.sub("", cleaned)
    return _FASTLEARN_URL.sub("", cleaned)


def _options(value) -> list[str]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return []
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _bundle_static(markup: str, assets: dict[str, bytes]) -> str:
    def replace(match):
        url = match.group("url")
        relative = url[len("/static/"):]
        if ".." in relative.split("/"):
            return f"{match.group('attr')}={match.group('q')}{match.group('q')}"
        path = (STATIC_ROOT / relative).resolve()
        if STATIC_ROOT not in path.parents or not path.is_file():
            return f"{match.group('attr')}={match.group('q')}{match.group('q')}"
        dest = f"media/{path.name}"
        assets[dest] = path.read_bytes()
        return f"{match.group('attr')}={match.group('q')}{dest}{match.group('q')}"

    return _STATIC_REF.sub(replace, markup)


def load_course_document(conn, course_id: int, lang: str = "en") -> dict | None:
    """Serialize one course, including answer keys, for an offline package."""
    import sqlalchemy as sa

    slug = conn.execute(
        sa.text(f"SELECT slug FROM {db.S}.courses WHERE id = :id"), {"id": course_id}
    ).scalar()
    if not slug:
        return None
    course = db.get_course(conn, slug, lang=lang)
    if not course:
        return None
    modules = db.get_modules(conn, course_id, lang=lang)
    lessons = []
    thresholds = []
    assets: dict[str, bytes] = {}
    for module in modules:
        for lesson in db.get_lessons(conn, module["id"], lang=lang):
            quiz = db.get_quiz_for_lesson(conn, lesson["id"], lang=lang)
            questions = []
            if quiz:
                thresholds.append(int(quiz.get("pass_threshold") or 70))
                for question in db.get_quiz_questions(conn, quiz["id"], lang=lang):
                    questions.append(activities.public_question(question))
            authored = design.load_blocks(conn, lesson["id"])
            if authored:
                body = design.render_blocks(authored)
                for block in authored:
                    src = (block.get("payload") or {}).get("src") or ""
                    blob = design.upload_bytes(src)
                    if blob:
                        assets[src] = blob
            else:
                body = render_markdown(lesson.get("content_md") or "")
            body = _bundle_static(body, assets)
            activity = lesson.get("activity_json")
            if isinstance(activity, str):
                activity = json.loads(activity)
            lessons.append({
                "id": str(lesson["id"]),
                "module": module.get("title") or "",
                "title": lesson.get("title") or "Lesson",
                "html": body,
                "questions": questions,
                "scenario": activity if isinstance(activity, dict) and activity.get("kind") == "scenario" else None,
                "aiGenerated": False,
            })
    safe_slug = re.sub(r"[^A-Za-z0-9_-]", "-", str(course.get("slug") or "course")).strip("-") or "course"
    theme = design.clean_theme(course.get("theme_json") or {})
    logo = theme.get("logo") or ""
    logo_bytes = design.upload_bytes(logo)
    if logo_bytes:
        assets[logo] = logo_bytes
    return {
        "id": int(course["id"]),
        "slug": safe_slug,
        "title": str(course.get("title") or "Course"),
        "description": str(course.get("description") or ""),
        "language": lang if lang.isalpha() else "en",
        "published": bool(course.get("is_published")),
        "mastery": max(thresholds) if thresholds else 0,
        "activityId": f"urn:fastlearn:course:{safe_slug}",
        "lessons": lessons,
        "assets": assets,
        "themeCss": design.theme_css(theme),
        "logo": logo,
        "layout": theme.get("layout") or "regular",
    }


def _json_script(payload: dict) -> str:
    encoded = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    return encoded


def _xml(text: str) -> str:
    return html.escape(text or "", quote=True)


def _identifier(slug: str) -> str:
    token = re.sub(r"[^A-Za-z0-9-]", "-", slug).strip("-") or "course"
    return token if token[0].isalpha() else f"c-{token}"


def _readme(fmt: str, document: dict) -> str:
    labels = {
        "scorm12": "SCORM 1.2",
        "xapi": "xAPI / cmi5 (Tin Can)",
        "web": "offline web",
    }
    return (
        f"FastLearn course package\n"
        f"Format: {labels.get(fmt, fmt)}\n"
        f"Course: {document['title']}\n\n"
        "This single ZIP contains the course text, media, navigation and tests.\n"
        "It does not call back to fastlearn.school. Open index.html inside an LMS,\n"
        "or directly for the offline web package.\n"
        "AI-generated questions are labelled AI-ga loodud. A human author reviews\n"
        "and approves all content before publication.\n"
    )


def _manifest(document: dict, files: list[str]) -> str:
    ident = _identifier(document["slug"])
    title = _xml(document["title"])
    file_nodes = "\n".join(f'      <file href="{_xml(name)}"/>' for name in files)
    mastery = int(document.get("mastery") or 0)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="com.fastlearn.{ident}" version="1.0"
          xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
          xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
          xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
          xsi:schemaLocation="http://www.imsproject.org/xsd/imscp_rootv1p1p2 imscp_rootv1p1p2.xsd http://www.adlnet.org/xsd/adlcp_rootv1p2 adlcp_rootv1p2.xsd">
  <metadata>
    <schema>ADL SCORM</schema>
    <schemaversion>1.2</schemaversion>
  </metadata>
  <organizations default="org-{ident}">
    <organization identifier="org-{ident}">
      <title>{title}</title>
      <item identifier="item-{ident}" identifierref="res-{ident}" isvisible="true">
        <title>{title}</title>
        <adlcp:masteryscore>{mastery}</adlcp:masteryscore>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="res-{ident}" type="webcontent" adlcp:scormtype="sco" href="index.html">
{file_nodes}
    </resource>
  </resources>
</manifest>
"""


def _tincan(document: dict) -> str:
    title = _xml(document["title"])
    description = _xml(document.get("description") or document["title"])
    lang = _xml(document.get("language") or "en")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<tincan xmlns="http://projecttincan.com/tincan.xsd">
  <activities>
    <activity id="{_xml(document['activityId'])}" type="http://adlnet.gov/expapi/activities/course">
      <name lang="{lang}">{title}</name>
      <description lang="{lang}">{description}</description>
      <launch lang="{lang}">index.html</launch>
    </activity>
  </activities>
</tincan>
"""


def _cmi5(document: dict) -> str:
    title = _xml(document["title"])
    lang = _xml(document.get("language") or "en")
    mastery = max(0, min(100, int(document.get("mastery") or 0))) / 100
    return f"""<?xml version="1.0" encoding="utf-8"?>
<courseStructure xmlns="https://w3id.org/xapi/profiles/cmi5/v1/CourseStructure.xsd">
  <course id="{_xml(document['activityId'])}">
    <title><langstring lang="{lang}">{title}</langstring></title>
    <description><langstring lang="{lang}">{_xml(document.get('description') or title)}</langstring></description>
  </course>
  <au id="{_xml(document['activityId'])}/au" launchMethod="OwnWindow" moveOn="Passed" masteryScore="{mastery:.2f}">
    <title><langstring lang="{lang}">{title}</langstring></title>
    <description><langstring lang="{lang}">{_xml(document.get('description') or title)}</langstring></description>
    <url>index.html</url>
  </au>
</courseStructure>
"""


def _index(document: dict) -> str:
    title = html.escape(document["title"])
    lang = html.escape(document.get("language") or "en")
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="player.css">
</head>
<body>
  <div id="app"></div>
  <script src="course.js"></script>
  <script src="player.js"></script>
</body>
</html>
"""


def _course_js(document: dict, fmt: str, lrs: dict | None) -> str:
    public = {
        "title": document["title"],
        "description": document.get("description") or "",
        "language": document.get("language") or "en",
        "mastery": int(document.get("mastery") or 0),
        "activityId": document["activityId"],
        "format": fmt,
        "lessons": document["lessons"],
        "logo": document.get("logo") or "",
        "layout": document.get("layout") or "regular",
    }
    lrs_js = "null"
    if fmt == "xapi" and lrs and lrs.get("endpoint"):
        lrs_js = _json_script({
            "endpoint": lrs["endpoint"],
            "auth": lrs.get("auth") or "",
            "actor": lrs.get("actor") or "",
            "registration": lrs.get("registration") or "",
        })
    return (
        "window.FASTLEARN_COURSE = " + _json_script(public) + ";\n"
        "window.FASTLEARN_LRS = " + lrs_js + ";\n"
    )


def lrs_from_env() -> dict | None:
    endpoint = os.getenv("XAPI_LRS_ENDPOINT", "").strip()
    if not endpoint:
        return None
    import base64
    key = os.getenv("XAPI_LRS_KEY", "")
    secret = os.getenv("XAPI_LRS_SECRET", "")
    token = base64.b64encode(f"{key}:{secret}".encode()).decode()
    return {"endpoint": endpoint, "auth": f"Basic {token}"}


def build_package(document: dict, fmt: str, *, lrs: dict | None = None, extra_assets: dict[str, bytes] | None = None) -> bytes:
    if fmt not in {"scorm12", "xapi", "web"}:
        raise ValueError(f"Unknown package format: {fmt}")
    player = (PLAYER_DIR / "player.js").read_text(encoding="utf-8")
    css = (PLAYER_DIR / "player.css").read_text(encoding="utf-8")
    if document.get("themeCss"):
        css += "\n" + str(document["themeCss"])
    assets = dict(document.get("assets") or {})
    assets.update(extra_assets or {})
    files = {
        "index.html": _index(document).encode("utf-8"),
        "player.js": player.encode("utf-8"),
        "player.css": css.encode("utf-8"),
        "course.js": _course_js(document, fmt, lrs).encode("utf-8"),
        "PACKAGE.txt": _readme(fmt, document).encode("utf-8"),
    }
    files.update(assets)
    names = sorted(files)
    if fmt in {"scorm12", "xapi"}:
        files["imsmanifest.xml"] = _manifest(document, [name for name in names if name != "PACKAGE.txt"]).encode("utf-8")
    if fmt == "xapi":
        files["tincan.xml"] = _tincan(document).encode("utf-8")
        files["cmi5.xml"] = _cmi5(document).encode("utf-8")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in sorted(files.items()):
            if name.startswith("/") or ".." in name.split("/"):
                raise ValueError(f"Unsafe package path: {name}")
            archive.writestr(name, payload)
    return buffer.getvalue()


def build_scorm12_zip(document: dict) -> bytes:
    return build_package(document, "scorm12")


def build_xapi_zip(document: dict, *, lrs: dict | None = None) -> bytes:
    return build_package(document, "xapi", lrs=lrs if lrs is not None else lrs_from_env())


def build_web_zip(document: dict) -> bytes:
    return build_package(document, "web")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def validate_scorm12(package: bytes) -> list[str]:
    """Return SCORM 1.2 packaging errors. An empty list is a pass."""
    errors: list[str] = []
    try:
        archive = zipfile.ZipFile(io.BytesIO(package))
    except zipfile.BadZipFile:
        return ["package is not a zip file"]
    names = set(archive.namelist())
    if "imsmanifest.xml" not in names:
        return ["imsmanifest.xml is missing"]
    if any(name.startswith("/") or ".." in name.split("/") for name in names):
        errors.append("zip contains an unsafe path")
    try:
        root = ET.fromstring(archive.read("imsmanifest.xml"))
    except ET.ParseError as exc:
        return [f"imsmanifest.xml is not well-formed XML: {exc}"]
    if _local(root.tag) != "manifest":
        errors.append("root element is not manifest")
    meta = { _local(node.tag): (node.text or "").strip() for node in root.iter() }
    if meta.get("schema") != "ADL SCORM":
        errors.append("metadata schema is not ADL SCORM")
    if meta.get("schemaversion") != "1.2":
        errors.append("metadata schemaversion is not 1.2")
    organizations = [node for node in root.iter() if _local(node.tag) == "organization"]
    if not organizations:
        errors.append("organizations are missing")
    resources = [node for node in root.iter() if _local(node.tag) == "resource"]
    scos = []
    for resource in resources:
        scormtype = ""
        for key, value in resource.attrib.items():
            if _local(key) == "scormtype":
                scormtype = value
        if scormtype.lower() == "sco":
            scos.append(resource)
    if not scos:
        errors.append("no resource is marked adlcp:scormtype=sco")
    hrefs = []
    for resource in scos:
        href = resource.attrib.get("href", "")
        hrefs.append(href)
        if not href or href not in names:
            errors.append(f"SCO href {href!r} is not in the package")
        if href.startswith(("http://", "https://", "//")):
            errors.append("SCO href must be a file inside the package")
        for child in resource:
            if _local(child.tag) != "file":
                continue
            file_href = child.attrib.get("href", "")
            if file_href not in names:
                errors.append(f"manifest file {file_href!r} is missing from the zip")
    mastery = [node.text for node in root.iter() if _local(node.tag) == "masteryscore"]
    if not mastery or not str(mastery[0]).strip().isdigit():
        errors.append("adlcp:masteryscore must be an integer")
    for name in ("index.html", "player.js", "player.css", "course.js"):
        if name not in names:
            errors.append(f"{name} is missing")
    script = archive.read("player.js").decode("utf-8", "replace") if "player.js" in names else ""
    for required in ("LMSInitialize", "LMSSetValue", "LMSCommit", "LMSFinish", "cmi.core.lesson_status", "cmi.core.score.raw"):
        if required not in script:
            errors.append(f"player is missing {required}")
    if "fastlearn.school" in script or "fastlearn.school" in archive.read("player.css").decode("utf-8", "replace"):
        errors.append("player calls fastlearn.school")
    return errors


def validate_xapi(package: bytes) -> list[str]:
    errors = validate_scorm12(package)
    try:
        archive = zipfile.ZipFile(io.BytesIO(package))
    except zipfile.BadZipFile:
        return errors
    names = set(archive.namelist())
    if "tincan.xml" not in names and "cmi5.xml" not in names:
        errors.append("xAPI package needs tincan.xml or cmi5.xml")
    if "tincan.xml" in names:
        try:
            root = ET.fromstring(archive.read("tincan.xml"))
        except ET.ParseError as exc:
            errors.append(f"tincan.xml is not well-formed: {exc}")
        else:
            launches = [node.text for node in root.iter() if _local(node.tag) == "launch"]
            if not launches or (launches[0] or "").strip() not in names:
                errors.append("tincan.xml launch file is missing from the package")
            activities = [node for node in root.iter() if _local(node.tag) == "activity"]
            if not activities or not activities[0].attrib.get("id", "").startswith(("http://", "https://", "urn:")):
                errors.append("tincan.xml activity id must be an IRI")
    script = archive.read("player.js").decode("utf-8", "replace") if "player.js" in names else ""
    for verb in ("experienced", "answered", "passed", "failed", "completed"):
        if verb not in script:
            errors.append(f"player is missing the {verb} statement")
    return errors
