"""Organisation tenancy and per-lesson co-editing.

A course belongs to one organisation. Authors in another organisation cannot
see it. Inside the organisation a course has roles owner, editor and reviewer.
Editing a lesson takes a lock. Comments attach to blocks. Every save writes a
version that can be restored.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import sqlalchemy as sa
from fasthtml.common import (
    A, Button, Div, Form, H1, H2, Input, Label, Li, Option, P, Select, Span, Textarea, Ul,
)
from starlette.responses import RedirectResponse

import db
from components.i18n import t
from components.layout import app_shell

LOCK_TTL = timedelta(minutes=30)
COURSE_ROLES = {"owner", "editor", "reviewer"}
EDIT_ROLES = {"owner", "editor"}


class CollaborationError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def platform_admin(user: dict | None) -> bool:
    if not user or user.get("role") != "admin":
        return False
    return (user.get("email") or "").strip().lower() == db.ADMIN_EMAIL


def same_tenant(user: dict | None, course: dict | None) -> bool:
    """True when both sides share an organisation, or the row predates tenancy."""
    if not user or not course:
        return False
    if platform_admin(user):
        return True
    user_org = user.get("organisation_id")
    course_org = course.get("organisation_id")
    if user_org is None or course_org is None:
        return True
    return user_org == course_org


def course_visible(user: dict | None, course: dict | None) -> bool:
    if not course:
        return False
    if course.get("is_default") and course.get("is_published"):
        return True
    if platform_admin(user or {}):
        return True
    user_org = (user or {}).get("organisation_id")
    course_org = course.get("organisation_id")
    if course_org is None:
        return True
    return user_org is not None and user_org == course_org


def restrict_catalogue(user: dict | None, courses: list[dict]) -> list[dict]:
    return [course for course in courses if course_visible(user, course)]


def course_role(conn, user_id: int | None, course_id: int) -> str | None:
    if not user_id:
        return None
    return conn.execute(sa.text(f"""
        SELECT role FROM {db.S}.course_roles
        WHERE course_id = :course AND user_id = :user
    """), {"course": course_id, "user": user_id}).scalar()


def can_comment(role: str | None) -> bool:
    return role in COURSE_ROLES


def can_edit(role: str | None) -> bool:
    return role in EDIT_ROLES


def split_blocks(content: str) -> list[dict]:
    parts = [part.strip() for part in (content or "").split("\n\n")]
    parts = [part for part in parts if part]
    if not parts:
        parts = [""]
    return [
        {"block_key": f"b{index + 1}", "position": index, "block_type": "text", "body": part}
        for index, part in enumerate(parts)
    ]


def _now(now: datetime | None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now


def ensure_organisation(conn, user: dict) -> int:
    if user.get("organisation_id"):
        return int(user["organisation_id"])
    slug = f"org-{user['id']}"
    name = (user.get("display_name") or user.get("email") or slug)[:80]
    org_id = conn.execute(sa.text(f"""
        INSERT INTO {db.S}.organisations (name, slug)
        VALUES (:name, :slug)
        ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
        RETURNING id
    """), {"name": name, "slug": slug}).scalar()
    conn.execute(sa.text(f"""
        UPDATE {db.S}.users SET organisation_id = :org WHERE id = :user
    """), {"org": org_id, "user": user["id"]})
    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.organisation_members (organisation_id, user_id, org_role)
        VALUES (:org, :user, 'admin')
        ON CONFLICT (organisation_id, user_id) DO NOTHING
    """), {"org": org_id, "user": user["id"]})
    user["organisation_id"] = org_id
    return int(org_id)


def assign_owner(conn, course_id: int, user_id: int) -> None:
    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.course_roles (course_id, user_id, role, granted_by)
        VALUES (:course, :user, 'owner', :user)
        ON CONFLICT (course_id, user_id) DO UPDATE SET role = 'owner'
    """), {"course": course_id, "user": user_id})


def attach_course(conn, course_id: int, user: dict) -> int:
    org_id = ensure_organisation(conn, user)
    conn.execute(sa.text(f"""
        UPDATE {db.S}.courses SET organisation_id = :org WHERE id = :course
    """), {"org": org_id, "course": course_id})
    assign_owner(conn, course_id, user["id"])
    return org_id


def grant_role(conn, actor: dict, course_id: int, email: str, role: str) -> None:
    if role not in {"editor", "reviewer"}:
        raise CollaborationError("Choose editor or reviewer.")
    course = _course_row(conn, course_id)
    if not course or not course_visible(actor, course):
        raise CollaborationError("Course not found.")
    actor_role = course_role(conn, actor.get("id"), course_id)
    if actor_role != "owner" and not platform_admin(actor):
        raise CollaborationError("Only the owner can share this course.")
    target = conn.execute(sa.text(f"""
        SELECT id, email, display_name, role, organisation_id
        FROM {db.S}.users WHERE lower(email) = :email
    """), {"email": email.strip().lower()}).mappings().first()
    if not target:
        raise CollaborationError("That person does not have an account yet.")
    target = dict(target)
    if target["role"] not in {"teacher", "instructor", "admin"}:
        raise CollaborationError("Only an author in this organisation can be added.")
    if target.get("organisation_id") and course.get("organisation_id") and target["organisation_id"] != course["organisation_id"]:
        raise CollaborationError("Authors from another organisation cannot join this course.")
    if not target.get("organisation_id"):
        conn.execute(sa.text(f"""
            UPDATE {db.S}.users SET organisation_id = :org WHERE id = :user
        """), {"org": course["organisation_id"], "user": target["id"]})
        conn.execute(sa.text(f"""
            INSERT INTO {db.S}.organisation_members (organisation_id, user_id, org_role)
            VALUES (:org, :user, 'member')
            ON CONFLICT (organisation_id, user_id) DO NOTHING
        """), {"org": course["organisation_id"], "user": target["id"]})
    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.course_roles (course_id, user_id, role, granted_by)
        VALUES (:course, :user, :role, :actor)
        ON CONFLICT (course_id, user_id) DO UPDATE SET role = EXCLUDED.role, granted_by = EXCLUDED.granted_by
    """), {"course": course_id, "user": target["id"], "role": role, "actor": actor["id"]})
    db.audit(conn, actor_id=actor["id"], action="course.role_granted", target_type="course",
             target_id=course_id, details={"user_id": target["id"], "role": role})


def members(conn, course_id: int) -> list[dict]:
    rows = conn.execute(sa.text(f"""
        SELECT u.id, u.display_name, u.email, r.role
        FROM {db.S}.course_roles r
        JOIN {db.S}.users u ON u.id = r.user_id
        WHERE r.course_id = :course
        ORDER BY CASE r.role WHEN 'owner' THEN 0 WHEN 'editor' THEN 1 ELSE 2 END, u.display_name
    """), {"course": course_id}).mappings().all()
    return [dict(row) for row in rows]


def _course_row(conn, course_id: int) -> dict | None:
    row = conn.execute(sa.text(f"SELECT * FROM {db.S}.courses WHERE id = :id"), {"id": course_id}).mappings().first()
    return dict(row) if row else None


def _lesson_course(conn, lesson_id: int) -> dict | None:
    row = conn.execute(sa.text(f"""
        SELECT l.id AS lesson_id, l.title, l.content_md, l.module_id, c.id AS course_id,
               c.organisation_id, c.is_default, c.is_published, c.slug, c.title AS course_title
        FROM {db.S}.lessons l
        JOIN {db.S}.modules m ON m.id = l.module_id
        JOIN {db.S}.courses c ON c.id = m.course_id
        WHERE l.id = :lesson
    """), {"lesson": lesson_id}).mappings().first()
    return dict(row) if row else None


def access(conn, user: dict, lesson_id: int) -> dict | None:
    lesson = _lesson_course(conn, lesson_id)
    if not lesson:
        return None
    course = {
        "id": lesson["course_id"],
        "organisation_id": lesson["organisation_id"],
        "is_default": lesson["is_default"],
        "is_published": lesson["is_published"],
    }
    if not course_visible(user, course):
        return None
    role = course_role(conn, user.get("id"), lesson["course_id"])
    if role is None and not platform_admin(user):
        return None
    if platform_admin(user) and role is None:
        role = "owner"
    lesson["role"] = role
    return lesson


def acquire_lock(conn, lesson_id: int, user: dict, *, now: datetime | None = None) -> dict:
    moment = _now(now)
    row = conn.execute(sa.text(f"""
        SELECT l.user_id, l.expires_at, u.display_name
        FROM {db.S}.lesson_locks l
        JOIN {db.S}.users u ON u.id = l.user_id
        WHERE l.lesson_id = :lesson
    """), {"lesson": lesson_id}).mappings().first()
    expires = moment + LOCK_TTL
    held_by_other = False
    if row and row["expires_at"] > moment and row["user_id"] != user["id"]:
        held_by_other = True
    if held_by_other:
        return {
            "ok": False,
            "holder_id": row["user_id"],
            "holder_name": row["display_name"],
            "expires_at": row["expires_at"],
        }
    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.lesson_locks (lesson_id, user_id, acquired_at, expires_at)
        VALUES (:lesson, :user, :now, :expires)
        ON CONFLICT (lesson_id) DO UPDATE
        SET user_id = EXCLUDED.user_id, acquired_at = EXCLUDED.acquired_at, expires_at = EXCLUDED.expires_at
    """), {"lesson": lesson_id, "user": user["id"], "now": moment, "expires": expires})
    return {"ok": True, "holder_id": user["id"], "holder_name": user.get("display_name"), "expires_at": expires}


def lock_status(conn, lesson_id: int, *, now: datetime | None = None) -> dict | None:
    moment = _now(now)
    row = conn.execute(sa.text(f"""
        SELECT l.user_id, l.expires_at, u.display_name
        FROM {db.S}.lesson_locks l
        JOIN {db.S}.users u ON u.id = l.user_id
        WHERE l.lesson_id = :lesson AND l.expires_at > :now
    """), {"lesson": lesson_id, "now": moment}).mappings().first()
    return dict(row) if row else None


def sync_blocks(conn, lesson_id: int, content: str) -> list[dict]:
    desired = split_blocks(content)
    keys = [block["block_key"] for block in desired]
    for block in desired:
        conn.execute(sa.text(f"""
            INSERT INTO {db.S}.lesson_blocks (lesson_id, block_key, position, block_type, body)
            VALUES (:lesson, :key, :position, :kind, :body)
            ON CONFLICT (lesson_id, block_key) DO UPDATE
            SET position = EXCLUDED.position, block_type = EXCLUDED.block_type, body = EXCLUDED.body, payload = NULL
        """), {"lesson": lesson_id, "key": block["block_key"], "position": block["position"],
               "kind": block["block_type"], "body": block["body"]})
    conn.execute(sa.text(f"""
        DELETE FROM {db.S}.lesson_blocks
        WHERE lesson_id = :lesson AND block_key <> ALL(:keys)
    """), {"lesson": lesson_id, "keys": keys})
    return blocks_for(conn, lesson_id)


def blocks_for(conn, lesson_id: int) -> list[dict]:
    rows = conn.execute(sa.text(f"""
        SELECT * FROM {db.S}.lesson_blocks WHERE lesson_id = :lesson ORDER BY position
    """), {"lesson": lesson_id}).mappings().all()
    return [dict(row) for row in rows]


def comments_for(conn, lesson_id: int) -> list[dict]:
    rows = conn.execute(sa.text(f"""
        SELECT c.id, c.block_id, c.body, c.created_at, u.display_name, b.block_key
        FROM {db.S}.block_comments c
        JOIN {db.S}.users u ON u.id = c.user_id
        JOIN {db.S}.lesson_blocks b ON b.id = c.block_id
        WHERE b.lesson_id = :lesson
        ORDER BY c.created_at
    """), {"lesson": lesson_id}).mappings().all()
    return [dict(row) for row in rows]


def write_version(conn, lesson_id: int, author_id: int, title: str, content: str, blocks: list[dict]) -> int:
    import json
    return conn.execute(sa.text(f"""
        INSERT INTO {db.S}.lesson_versions (lesson_id, author_id, title, content_md, blocks)
        VALUES (:lesson, :author, :title, :content, CAST(:blocks AS jsonb))
        RETURNING id
    """), {
        "lesson": lesson_id, "author": author_id, "title": title, "content": content,
        "blocks": json.dumps([{"block_key": b["block_key"], "body": b["body"]} for b in blocks]),
    }).scalar()


def save_lesson(conn, user: dict, lesson_id: int, title: str, content: str, *, now: datetime | None = None) -> int:
    lesson = access(conn, user, lesson_id)
    if not lesson or not can_edit(lesson.get("role")):
        raise CollaborationError("You cannot edit this lesson.")
    moment = _now(now)
    lock = lock_status(conn, lesson_id, now=moment)
    if not lock or lock["user_id"] != user["id"]:
        holder = lock["display_name"] if lock else "nobody"
        raise CollaborationError(f"This lesson is locked by {holder}.")
    title = title.strip() or lesson["title"]
    conn.execute(sa.text(f"""
        UPDATE {db.S}.lessons SET title = :title, content_md = :content WHERE id = :lesson
    """), {"title": title, "content": content, "lesson": lesson_id})
    stored = sync_blocks(conn, lesson_id, content)
    version_id = write_version(conn, lesson_id, user["id"], title, content, stored)
    conn.execute(sa.text(f"""
        UPDATE {db.S}.lesson_locks SET expires_at = :expires WHERE lesson_id = :lesson AND user_id = :user
    """), {"expires": moment + LOCK_TTL, "lesson": lesson_id, "user": user["id"]})
    db.audit(conn, actor_id=user["id"], action="lesson.saved", target_type="lesson",
             target_id=lesson_id, details={"version_id": version_id})
    return int(version_id)


def add_comment(conn, user: dict, lesson_id: int, block_id: int, body: str) -> int:
    lesson = access(conn, user, lesson_id)
    if not lesson or not can_comment(lesson.get("role")):
        raise CollaborationError("You cannot comment on this lesson.")
    text = body.strip()
    if not text:
        raise CollaborationError("Write a comment first.")
    owned = conn.execute(sa.text(f"""
        SELECT id FROM {db.S}.lesson_blocks WHERE id = :block AND lesson_id = :lesson
    """), {"block": block_id, "lesson": lesson_id}).scalar()
    if not owned:
        raise CollaborationError("That block is not part of this lesson.")
    comment_id = conn.execute(sa.text(f"""
        INSERT INTO {db.S}.block_comments (block_id, user_id, body)
        VALUES (:block, :user, :body) RETURNING id
    """), {"block": block_id, "user": user["id"], "body": text}).scalar()
    db.audit(conn, actor_id=user["id"], action="lesson.commented", target_type="lesson",
             target_id=lesson_id, details={"comment_id": comment_id, "block_id": block_id})
    return int(comment_id)


def versions(conn, lesson_id: int) -> list[dict]:
    rows = conn.execute(sa.text(f"""
        SELECT v.id, v.title, v.created_at, v.author_id, u.display_name
        FROM {db.S}.lesson_versions v
        LEFT JOIN {db.S}.users u ON u.id = v.author_id
        WHERE v.lesson_id = :lesson
        ORDER BY v.created_at DESC, v.id DESC
    """), {"lesson": lesson_id}).mappings().all()
    return [dict(row) for row in rows]


def restore_version(conn, user: dict, lesson_id: int, version_id: int, *, now: datetime | None = None) -> int:
    lesson = access(conn, user, lesson_id)
    if not lesson or not can_edit(lesson.get("role")):
        raise CollaborationError("You cannot restore this lesson.")
    row = conn.execute(sa.text(f"""
        SELECT title, content_md FROM {db.S}.lesson_versions
        WHERE id = :version AND lesson_id = :lesson
    """), {"version": version_id, "lesson": lesson_id}).mappings().first()
    if not row:
        raise CollaborationError("That version is not part of this lesson.")
    acquire_lock(conn, lesson_id, user, now=now)
    return save_lesson(conn, user, lesson_id, row["title"], row["content_md"] or "", now=now)


def record_created(conn, user: dict, lesson_id: int, title: str, content: str) -> None:
    stored = sync_blocks(conn, lesson_id, content)
    write_version(conn, lesson_id, user["id"], title, content, stored)


def lessons_for_course(conn, course_id: int) -> list[dict]:
    rows = conn.execute(sa.text(f"""
        SELECT l.id, l.title, m.title AS module_title
        FROM {db.S}.lessons l
        JOIN {db.S}.modules m ON m.id = l.module_id
        WHERE m.course_id = :course
        ORDER BY m.order_idx, l.order_idx, l.id
    """), {"course": course_id}).mappings().all()
    return [dict(row) for row in rows]


def _redirect_error(path: str, message: str):
    from urllib.parse import quote
    return RedirectResponse(f"{path}?error={quote(message)}", status_code=303)


def register(app, require_login):
    @app.get("/app/collaborate/course/{course_id:int}")
    def collaborate_course(req, course_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        lang = req.cookies.get("lang", "en")
        with db.connect() as conn:
            course = _course_row(conn, course_id)
            if not course or not course_visible(user, course):
                return RedirectResponse("/app/manage", status_code=303)
            role = course_role(conn, user["id"], course_id)
            if role is None and not platform_admin(user):
                return RedirectResponse("/app/manage", status_code=303)
            people = members(conn, course_id)
            lesson_rows = lessons_for_course(conn, course_id)
            locks = {
                row["lesson_id"]: row for row in (
                    dict(item) for item in conn.execute(sa.text(f"""
                        SELECT l.lesson_id, u.display_name, l.expires_at
                        FROM {db.S}.lesson_locks l
                        JOIN {db.S}.users u ON u.id = l.user_id
                        JOIN {db.S}.lessons le ON le.id = l.lesson_id
                        JOIN {db.S}.modules m ON m.id = le.module_id
                        WHERE m.course_id = :course AND l.expires_at > now()
                    """), {"course": course_id}).mappings().all()
                )
            }
        error = req.query_params.get("error", "")
        content = Div(
            H1(course["title"], cls="page-title"),
            P(t("collab_help", lang), cls="page-subtitle"),
            A("Course theme", href=f"/app/author/theme/{course_id}"),
            (P(error, cls="form-error") if error else ""),
            H2(t("collab_roles", lang)),
            Ul(*[Li(f"{person['display_name']} ({person['email']}) — {person['role']}") for person in people]),
            (Form(
                Label(t("email", lang), cls="form-label"),
                Input(name="email", type="email", required=True, cls="form-input"),
                Label(t("collab_role", lang), cls="form-label"),
                Select(
                    Option(t("role_editor", lang), value="editor"),
                    Option(t("role_reviewer", lang), value="reviewer"),
                    name="role", cls="form-input",
                ),
                Button(t("collab_share", lang), type="submit", cls="btn btn-primary"),
                method="post", action=f"/app/collaborate/course/{course_id}", cls="strategy-form",
            ) if role == "owner" or platform_admin(user) else ""),
            H2(t("collab_lessons", lang)),
            Ul(*[
                Li(
                    A(lesson["title"], href=f"/app/collaborate/lesson/{lesson['id']}"),
                    Span(
                        f" — {t('collab_locked_by', lang)} {locks[lesson['id']]['display_name']}"
                        if lesson["id"] in locks else ""
                    ),
                )
                for lesson in lesson_rows
            ]),
            cls="page-content",
        )
        return app_shell(content, user=user, active="manage", lang=lang, current_path=f"/app/collaborate/course/{course_id}")

    @app.post("/app/collaborate/course/{course_id:int}")
    async def collaborate_grant(req, course_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        form = await req.form()
        try:
            with db.begin() as conn:
                grant_role(conn, user, course_id, str(form.get("email", "")), str(form.get("role", "")))
        except CollaborationError as exc:
            return _redirect_error(f"/app/collaborate/course/{course_id}", exc.message)
        return RedirectResponse(f"/app/collaborate/course/{course_id}", status_code=303)

    @app.get("/app/collaborate/lesson/{lesson_id:int}")
    def collaborate_lesson(req, lesson_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        lang = req.cookies.get("lang", "en")
        with db.begin() as conn:
            lesson = access(conn, user, lesson_id)
            if not lesson:
                return RedirectResponse("/app/manage", status_code=303)
            lock = {"ok": False, "holder_name": ""}
            if can_edit(lesson.get("role")):
                lock = acquire_lock(conn, lesson_id, user)
            elif lock_status(conn, lesson_id):
                current = lock_status(conn, lesson_id)
                lock = {"ok": False, "holder_name": current["display_name"] if current else ""}
            if not blocks_for(conn, lesson_id):
                sync_blocks(conn, lesson_id, lesson.get("content_md") or "")
            lesson_blocks = blocks_for(conn, lesson_id)
            notes = comments_for(conn, lesson_id)
            history = versions(conn, lesson_id)
        error = req.query_params.get("error", "")
        locked_out = can_edit(lesson.get("role")) and not lock.get("ok")
        content = Div(
            A(t("collab_back", lang), href=f"/app/collaborate/course/{lesson['course_id']}"),
            (A(" Scenario", href=f"/app/author/scenario/{lesson_id}") if can_edit(lesson.get("role")) else ""),
            (A(" Blocks", href=f"/app/author/blocks/{lesson_id}") if can_edit(lesson.get("role")) else ""),
            H1(lesson["title"], cls="page-title"),
            P(t("collab_role_line", lang) + " " + lesson.get("role", ""), cls="page-subtitle"),
            (P(f"{t('collab_locked_by', lang)} {lock.get('holder_name', '')}", cls="form-error") if locked_out else
             (P(t("collab_you_hold_lock", lang), cls="page-subtitle") if lock.get("ok") else "")),
            (P(error, cls="form-error") if error else ""),
            (Form(
                Label("Title", cls="form-label"),
                Input(name="title", value=lesson["title"], cls="form-input", required=True),
                Label(t("collab_content", lang), cls="form-label"),
                Textarea(lesson.get("content_md") or "", name="content_md", rows=14, cls="form-input"),
                Button(t("collab_save", lang), type="submit", cls="btn btn-primary"),
                method="post", action=f"/app/collaborate/lesson/{lesson_id}", cls="strategy-form",
            ) if can_edit(lesson.get("role")) and lock.get("ok") else
             P(lesson.get("content_md") or "", cls="page-subtitle")),
            H2(t("collab_comments", lang)),
            *[
                Div(
                    H2(block["block_key"], style="font-size:16px;"),
                    P(block["body"]),
                    Ul(*[Li(f"{note['display_name']}: {note['body']}") for note in notes if note["block_id"] == block["id"]]),
                    Form(
                        Input(name="block_id", type="hidden", value=str(block["id"])),
                        Textarea(name="body", rows=2, cls="form-input", required=True),
                        Button(t("collab_comment", lang), type="submit", cls="btn btn-secondary"),
                        method="post", action=f"/app/collaborate/lesson/{lesson_id}/comments", cls="strategy-form",
                    ),
                )
                for block in lesson_blocks
            ],
            H2(t("collab_history", lang)),
            Ul(*[
                Li(
                    f"{item.get('display_name') or '—'} — {item['created_at']} — {item['title']} ",
                    (Form(
                        Input(name="version_id", type="hidden", value=str(item["id"])),
                        Button(t("collab_restore", lang), type="submit", cls="btn btn-secondary"),
                        method="post", action=f"/app/collaborate/lesson/{lesson_id}/restore",
                    ) if can_edit(lesson.get("role")) else ""),
                )
                for item in history
            ]),
            cls="page-content",
        )
        return app_shell(content, user=user, active="manage", lang=lang, current_path=f"/app/collaborate/lesson/{lesson_id}")

    @app.post("/app/collaborate/lesson/{lesson_id:int}")
    async def collaborate_save(req, lesson_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        form = await req.form()
        try:
            with db.begin() as conn:
                save_lesson(conn, user, lesson_id, str(form.get("title", "")), str(form.get("content_md", "")))
        except CollaborationError as exc:
            return _redirect_error(f"/app/collaborate/lesson/{lesson_id}", exc.message)
        return RedirectResponse(f"/app/collaborate/lesson/{lesson_id}", status_code=303)

    @app.post("/app/collaborate/lesson/{lesson_id:int}/comments")
    async def collaborate_comment(req, lesson_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        form = await req.form()
        try:
            with db.begin() as conn:
                add_comment(conn, user, lesson_id, int(form.get("block_id") or 0), str(form.get("body", "")))
        except (CollaborationError, ValueError) as exc:
            message = exc.message if isinstance(exc, CollaborationError) else "Comment failed."
            return _redirect_error(f"/app/collaborate/lesson/{lesson_id}", message)
        return RedirectResponse(f"/app/collaborate/lesson/{lesson_id}", status_code=303)

    @app.post("/app/collaborate/lesson/{lesson_id:int}/restore")
    async def collaborate_restore(req, lesson_id: int):
        user, redir = require_login(req)
        if redir:
            return redir
        form = await req.form()
        try:
            with db.begin() as conn:
                restore_version(conn, user, lesson_id, int(form.get("version_id") or 0))
        except (CollaborationError, ValueError) as exc:
            message = exc.message if isinstance(exc, CollaborationError) else "Restore failed."
            return _redirect_error(f"/app/collaborate/lesson/{lesson_id}", message)
        return RedirectResponse(f"/app/collaborate/lesson/{lesson_id}", status_code=303)
