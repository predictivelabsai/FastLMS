"""Block authoring and a per-course theme.

Authors add blocks from a form. The same HTML and CSS are what the
exported player ships, so the design survives SCORM and xAPI export.
Uploaded images stay on this server (the EU host in production).
"""

from __future__ import annotations

import html
import json
import re
import uuid
from pathlib import Path

BLOCK_TYPES = ("text", "heading", "image", "video", "columns", "callout", "accordion", "button", "quiz")
FONTS = {
    "source-sans": '"Source Sans 3", "Segoe UI", sans-serif',
    "georgia": 'Georgia, "Times New Roman", serif',
    "system": "system-ui, sans-serif",
}
LAYOUTS = {"narrow": "40rem", "regular": "68rem", "wide": "100%"}
UPLOAD_ROOT = Path(__file__).resolve().parent / "data" / "uploads"
_HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")
_SAFE_NAME = re.compile(r"^[a-zA-Z0-9._-]+$")


class DesignError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def default_theme() -> dict:
    return {
        "font": "source-sans",
        "heading_font": "source-sans",
        "colour": "#0f3d32",
        "background": "#fffdf8",
        "text": "#1b1a17",
        "layout": "regular",
        "logo": "",
        "custom_css": "",
    }


def _colour(value: str, fallback: str) -> str:
    text = str(value or "").strip()
    return text if _HEX.match(text) else fallback


def _font(value: str) -> str:
    return FONTS.get(str(value or ""), FONTS["source-sans"])


def clean_theme(raw: dict) -> dict:
    theme = default_theme()
    theme.update({key: raw.get(key, theme[key]) for key in theme})
    theme["font"] = raw.get("font") if raw.get("font") in FONTS else "source-sans"
    theme["heading_font"] = raw.get("heading_font") if raw.get("heading_font") in FONTS else theme["font"]
    theme["colour"] = _colour(raw.get("colour"), theme["colour"])
    theme["background"] = _colour(raw.get("background"), theme["background"])
    theme["text"] = _colour(raw.get("text"), theme["text"])
    theme["layout"] = raw.get("layout") if raw.get("layout") in LAYOUTS else "regular"
    logo = str(raw.get("logo") or "")
    theme["logo"] = logo if logo.startswith("media/uploads/") and ".." not in logo else ""
    theme["custom_css"] = sanitize_css(str(raw.get("custom_css") or ""))
    return theme


def sanitize_css(source: str) -> str:
    text = source.replace("</", "").replace("<", "").replace(">", "")
    text = re.sub(r"(?i)javascript\s*:", "", text)
    text = re.sub(r"(?i)expression\s*\(", "", text)
    text = re.sub(r"(?i)@import\b", "", text)
    return text[:4000]


def theme_css(theme: dict) -> str:
    theme = clean_theme(theme or {})
    width = LAYOUTS[theme["layout"]]
    css = f""":root {{
  --ink: {theme["text"]};
  --paper: {theme["background"]};
  --accent: {theme["colour"]};
  --accent-ink: #ffffff;
}}
body {{ font-family: {_font(theme["font"])}; background: {theme["background"]}; color: {theme["text"]}; }}
.nav h1, .lesson h2, .lesson h3 {{ font-family: {_font(theme["heading_font"])}; }}
.lesson {{ max-width: {width}; }}
.fl-space-compact {{ margin: 0.25rem 0; }}
.fl-space-regular {{ margin: 0.75rem 0; }}
.fl-space-roomy {{ margin: 1.5rem 0; }}
.fl-columns {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
.fl-callout {{ border-left: 4px solid {theme["colour"]}; padding: 8px 12px; background: #fff; }}
@media (max-width: 700px) {{ .fl-columns {{ grid-template-columns: 1fr; }} }}
"""
    if theme["custom_css"]:
        css += "\n" + theme["custom_css"] + "\n"
    return css


def _payload(value) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value:
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def block_from_row(row: dict) -> dict:
    payload = _payload(row.get("payload"))
    return {
        "key": row.get("block_key") or row.get("key") or "",
        "type": row.get("block_type") or row.get("type") or "text",
        "body": row.get("body") or "",
        "payload": payload,
        "spacing": payload.get("spacing") or "regular",
    }


def make_block(kind: str, body: str = "", **payload) -> dict:
    if kind not in BLOCK_TYPES:
        raise DesignError("Unknown block type.")
    data = {key: value for key, value in payload.items() if value not in (None, "")}
    if kind == "image" and not str(data.get("alt") or "").strip():
        raise DesignError("An image needs alt text.")
    if kind == "heading":
        level = int(data.get("level") or 2)
        data["level"] = 2 if level not in (2, 3) else level
    if kind == "button":
        href = str(data.get("href") or "")
        if href and not href.startswith(("https://", "http://", "#")):
            raise DesignError("A button link must be an http(s) URL or an anchor.")
    data["spacing"] = data.get("spacing") if data.get("spacing") in {"compact", "regular", "roomy"} else "regular"
    return {"type": kind, "body": body.strip(), "payload": data}


def render_block(block: dict) -> str:
    kind = block.get("type") or "text"
    body = html.escape(block.get("body") or "")
    payload = block.get("payload") or {}
    space = payload.get("spacing") if payload.get("spacing") in {"compact", "regular", "roomy"} else "regular"
    inner = body
    if kind == "heading":
        level = 3 if int(payload.get("level") or 2) == 3 else 2
        inner = f"<h{level}>{body}</h{level}>"
    elif kind == "image":
        alt = html.escape(str(payload.get("alt") or ""))
        src = html.escape(str(payload.get("src") or ""))
        if not alt or not src.startswith("media/uploads/"):
            inner = "<p>Image needs alt text and an uploaded file.</p>"
        else:
            inner = f'<figure class="fl-figure"><img src="{src}" alt="{alt}"><figcaption>{body}</figcaption></figure>'
    elif kind == "video":
        src = str(payload.get("src") or "")
        transcript = html.escape(str(payload.get("transcript") or ""))
        if src.startswith("media/uploads/") or src.startswith("https://"):
            safe = html.escape(src)
            inner = f'<video controls src="{safe}"></video><p>{transcript or body}</p>'
        else:
            inner = f"<p>{body}</p>"
    elif kind == "columns":
        right = html.escape(str(payload.get("right") or ""))
        inner = f'<div class="fl-columns"><div><p>{body}</p></div><div><p>{right}</p></div></div>'
    elif kind == "callout":
        inner = f'<aside class="fl-callout"><p>{body}</p></aside>'
    elif kind == "accordion":
        title = html.escape(str(payload.get("title") or "Details"))
        inner = f"<details><summary>{title}</summary><p>{body}</p></details>"
    elif kind == "button":
        label = html.escape(str(payload.get("label") or body or "Continue"))
        href = html.escape(str(payload.get("href") or "#lesson"))
        inner = f'<p><a class="fl-button" href="{href}">{label}</a></p>'
    elif kind == "quiz":
        inner = f"<h2>{body or 'Questions'}</h2><p>The questions for this lesson follow this block.</p>"
    else:
        inner = f"<p>{body}</p>"
    return f'<section class="fl-block fl-space-{space}" data-block="{html.escape(kind)}">{inner}</section>'


def render_blocks(blocks: list[dict]) -> str:
    return "\n".join(render_block(block_from_row(block) if "block_type" in block else block) for block in blocks)


def sample_blocks() -> list[dict]:
    """One of each authoring block, so a course can be built without code."""
    return [
        make_block("heading", "Welcome", level=2),
        make_block("text", "This lesson is built from blocks."),
        make_block("image", "Figure 1", alt="A simple mark", src="media/uploads/mark.png"),
        make_block("video", "Watch the clip", src="https://example.com/clip.mp4", transcript="The clip describes the first step."),
        make_block("columns", "Left column", right="Right column"),
        make_block("callout", "Remember the safety check."),
        make_block("accordion", "Extra detail", title="More"),
        make_block("button", "", label="Go on", href="#lesson"),
        make_block("quiz", "Check your understanding"),
    ]


def save_upload(course_id: int, filename: str, content: bytes) -> str:
    suffix = Path(filename or "file").suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".mp4"}:
        raise DesignError("Upload png, jpg, gif, webp, svg or mp4.")
    if len(content) > 8_000_000:
        raise DesignError("The file is larger than 8 MB.")
    name = f"{uuid.uuid4().hex}{suffix}"
    if not _SAFE_NAME.match(name):
        raise DesignError("Unsafe file name.")
    folder = UPLOAD_ROOT / str(int(course_id))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_bytes(content)
    return f"media/uploads/{int(course_id)}/{name}"


def upload_bytes(src: str) -> bytes | None:
    """Map a media/uploads path back to the file stored on this server."""
    if not src.startswith("media/uploads/") or ".." in src:
        return None
    relative = src[len("media/uploads/"):]
    path = (UPLOAD_ROOT / relative).resolve()
    if UPLOAD_ROOT.resolve() not in path.parents or not path.is_file():
        return None
    return path.read_bytes()


def load_blocks(conn, lesson_id: int) -> list[dict]:
    import sqlalchemy as sa
    import db
    rows = conn.execute(sa.text(f"""
        SELECT block_key, position, block_type, body, payload
        FROM {db.S}.lesson_blocks WHERE lesson_id = :lesson ORDER BY position
    """), {"lesson": lesson_id}).mappings().all()
    return [block_from_row(dict(row)) for row in rows]


def save_blocks(conn, lesson_id: int, blocks: list[dict]) -> None:
    import sqlalchemy as sa
    import db
    keys = []
    for index, block in enumerate(blocks):
        key = block.get("key") or f"b{index + 1}"
        keys.append(key)
        conn.execute(sa.text(f"""
            INSERT INTO {db.S}.lesson_blocks (lesson_id, block_key, position, block_type, body, payload)
            VALUES (:lesson, :key, :position, :kind, :body, CAST(:payload AS jsonb))
            ON CONFLICT (lesson_id, block_key) DO UPDATE
            SET position = EXCLUDED.position, block_type = EXCLUDED.block_type,
                body = EXCLUDED.body, payload = EXCLUDED.payload
        """), {
            "lesson": lesson_id, "key": key, "position": index, "kind": block["type"],
            "body": block.get("body") or "", "payload": json.dumps(block.get("payload") or {}),
        })
    conn.execute(sa.text(f"""
        DELETE FROM {db.S}.lesson_blocks
        WHERE lesson_id = :lesson AND block_key <> ALL(:keys)
    """), {"lesson": lesson_id, "keys": keys or [""]})
    conn.execute(sa.text(f"""
        UPDATE {db.S}.lessons SET content_md = :content WHERE id = :lesson
    """), {"lesson": lesson_id, "content": "\n\n".join(block.get("body") or block["type"] for block in blocks)})


def load_theme(conn, course_id: int) -> dict:
    import sqlalchemy as sa
    import db
    raw = conn.execute(sa.text(f"SELECT theme_json FROM {db.S}.courses WHERE id = :id"), {"id": course_id}).scalar()
    if isinstance(raw, str):
        raw = json.loads(raw)
    return clean_theme(raw or {})


def save_theme(conn, course_id: int, theme: dict) -> dict:
    import sqlalchemy as sa
    import db
    cleaned = clean_theme(theme)
    conn.execute(sa.text(f"""
        UPDATE {db.S}.courses SET theme_json = CAST(:payload AS jsonb) WHERE id = :id
    """), {"payload": json.dumps(cleaned), "id": course_id})
    return cleaned


def register(app, require_teacher):
    from fasthtml.common import A, Button, Div, Form, H1, Input, Label, NotStr, Option, P, Select, Textarea
    from starlette.responses import RedirectResponse
    import db
    from components.layout import app_shell

    def _lesson(conn, lesson_id, user):
        import collaboration
        return collaboration.access(conn, user, lesson_id)

    @app.get("/app/author/blocks/{lesson_id:int}")
    def blocks_page(req, lesson_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        with db.connect() as conn:
            lesson = _lesson(conn, lesson_id, user)
            if not lesson or lesson.get("role") not in {"owner", "editor"}:
                return RedirectResponse("/app/manage", status_code=303)
            blocks = load_blocks(conn, lesson_id)
        preview = render_blocks(blocks)
        content = Div(
            H1("Blocks"),
            P("Add a block. The preview is the HTML the export ships."),
            Div(NotStr(preview), cls="lesson-preview"),
            Form(
                Button("Insert a sample of every block", name="sample", value="1", cls="btn btn-secondary"),
                method="post", action=f"/app/author/blocks/{lesson_id}",
            ),
            Form(
                Label("Type", cls="form-label"),
                Select(*[Option(kind, value=kind) for kind in BLOCK_TYPES], name="block_type", cls="form-input"),
                Label("Text", cls="form-label"), Textarea(name="body", cls="form-input", rows=3),
                Label("Alt text, transcript, right column or button label", cls="form-label"),
                Input(name="extra", cls="form-input"),
                Label("Image, video or link", cls="form-label"),
                Input(name="src", cls="form-input"),
                Label("Upload", cls="form-label"),
                Input(name="file", type="file", cls="form-input"),
                Label("Spacing", cls="form-label"),
                Select(
                    Option("Regular", value="regular", selected=True),
                    Option("Compact", value="compact"),
                    Option("Roomy", value="roomy"),
                    name="spacing", cls="form-input",
                ),
                Button("Add block", type="submit", cls="btn btn-primary"),
                method="post", action=f"/app/author/blocks/{lesson_id}", enctype="multipart/form-data", cls="strategy-form",
            ),
            A("Back", href=f"/app/collaborate/lesson/{lesson_id}"),
            cls="page-content",
        )
        return app_shell(content, user=user, active="manage", lang="en", current_path=f"/app/author/blocks/{lesson_id}")

    @app.post("/app/author/blocks/{lesson_id:int}")
    async def blocks_save(req, lesson_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        form = await req.form()
        with db.begin() as conn:
            lesson = _lesson(conn, lesson_id, user)
            if not lesson or lesson.get("role") not in {"owner", "editor"}:
                return RedirectResponse("/app/manage", status_code=303)
            blocks = load_blocks(conn, lesson_id)
            if form.get("sample"):
                blocks = sample_blocks()
            else:
                kind = str(form.get("block_type") or "text")
                extra = str(form.get("extra") or "")
                src = str(form.get("src") or "")
                upload = form.get("file")
                if upload is not None and getattr(upload, "filename", ""):
                    course_id = int(lesson["course_id"])
                    src = save_upload(course_id, upload.filename, await upload.read())
                payload = {"spacing": form.get("spacing") or "regular"}
                if kind == "image":
                    payload.update({"alt": extra, "src": src})
                elif kind == "video":
                    payload.update({"transcript": extra, "src": src})
                elif kind == "columns":
                    payload["right"] = extra
                elif kind == "accordion":
                    payload["title"] = extra or "Details"
                elif kind == "button":
                    payload.update({"label": extra or "Continue", "href": src or "#lesson"})
                elif kind == "heading":
                    payload["level"] = 2
                try:
                    blocks.append(make_block(kind, str(form.get("body") or ""), **payload))
                except DesignError as exc:
                    from urllib.parse import quote
                    return RedirectResponse(f"/app/author/blocks/{lesson_id}?error={quote(exc.message)}", status_code=303)
            for index, block in enumerate(blocks):
                block["key"] = block.get("key") or f"b{index + 1}"
            save_blocks(conn, lesson_id, blocks)
        return RedirectResponse(f"/app/author/blocks/{lesson_id}", status_code=303)

    @app.get("/app/author/theme/{course_id:int}")
    def theme_page(req, course_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        import collaboration
        with db.connect() as conn:
            if not collaboration.can_edit(collaboration.course_role(conn, user["id"], course_id)) and not collaboration.platform_admin(user):
                return RedirectResponse("/app/manage", status_code=303)
            theme = load_theme(conn, course_id)
        content = Div(
            H1("Course theme"),
            P("Fonts, colours, logo, layout and custom CSS are stored on the course and copied into the export."),
            Form(
                Label("Font", cls="form-label"),
                Select(*[Option(name, value=name, selected=theme["font"] == name) for name in FONTS], name="font", cls="form-input"),
                Label("Heading font", cls="form-label"),
                Select(*[Option(name, value=name, selected=theme["heading_font"] == name) for name in FONTS], name="heading_font", cls="form-input"),
                Label("Accent colour", cls="form-label"), Input(name="colour", value=theme["colour"], cls="form-input"),
                Label("Background", cls="form-label"), Input(name="background", value=theme["background"], cls="form-input"),
                Label("Text colour", cls="form-label"), Input(name="text", value=theme["text"], cls="form-input"),
                Label("Layout", cls="form-label"),
                Select(*[Option(name, value=name, selected=theme["layout"] == name) for name in LAYOUTS], name="layout", cls="form-input"),
                Label("Logo upload", cls="form-label"), Input(name="logo", type="file", cls="form-input"),
                Label("Custom CSS", cls="form-label"), Textarea(name="custom_css", cls="form-input", rows=4),
                Button("Save theme", type="submit", cls="btn btn-primary"),
                method="post", action=f"/app/author/theme/{course_id}", enctype="multipart/form-data", cls="strategy-form",
            ),
            A("Back", href=f"/app/collaborate/course/{course_id}"),
            cls="page-content",
        )
        return app_shell(content, user=user, active="manage", lang="en", current_path=f"/app/author/theme/{course_id}")

    @app.post("/app/author/theme/{course_id:int}")
    async def theme_save(req, course_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        import collaboration
        form = await req.form()
        with db.begin() as conn:
            if not collaboration.can_edit(collaboration.course_role(conn, user["id"], course_id)) and not collaboration.platform_admin(user):
                return RedirectResponse("/app/manage", status_code=303)
            theme = load_theme(conn, course_id)
            theme.update({
                "font": form.get("font"),
                "heading_font": form.get("heading_font"),
                "colour": form.get("colour"),
                "background": form.get("background"),
                "text": form.get("text"),
                "layout": form.get("layout"),
                "custom_css": form.get("custom_css"),
            })
            upload = form.get("logo")
            if upload is not None and getattr(upload, "filename", ""):
                theme["logo"] = save_upload(course_id, upload.filename, await upload.read())
            save_theme(conn, course_id, theme)
        return RedirectResponse(f"/app/author/theme/{course_id}", status_code=303)
