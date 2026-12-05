"""Organisation isolation, lesson locks, comments and version restore."""

from datetime import datetime, timedelta, timezone
import os

import pytest
import sqlalchemy as sa

import collaboration


def test_another_organisation_cannot_see_a_customer_course():
    owner = {"id": 1, "role": "teacher", "organisation_id": 10, "email": "a@uni.test"}
    outsider = {"id": 2, "role": "teacher", "organisation_id": 11, "email": "b@other.test"}
    course = {"id": 5, "organisation_id": 10, "is_default": False, "is_published": True}
    assert collaboration.course_visible(owner, course)
    assert not collaboration.course_visible(outsider, course)
    assert not collaboration.same_tenant(outsider, course)
    published_default = {"id": 1, "organisation_id": 10, "is_default": True, "is_published": True}
    assert collaboration.course_visible(outsider, published_default)


def test_reviewer_can_comment_and_cannot_edit():
    assert collaboration.can_comment("reviewer")
    assert not collaboration.can_edit("reviewer")
    assert collaboration.can_edit("editor")
    assert collaboration.can_edit("owner")


def test_blocks_split_on_blank_lines():
    blocks = collaboration.split_blocks("First paragraph.\n\nSecond paragraph.")
    assert [block["block_key"] for block in blocks] == ["b1", "b2"]
    assert blocks[1]["body"] == "Second paragraph."


def test_catalogue_hides_other_organisations():
    user = {"id": 2, "organisation_id": 11, "role": "teacher"}
    courses = [
        {"id": 1, "organisation_id": 10, "is_default": False, "is_published": True},
        {"id": 2, "organisation_id": 11, "is_default": False, "is_published": False},
    ]
    assert [course["id"] for course in collaboration.restrict_catalogue(user, courses)] == [2]


class _Rollback(Exception):
    pass


def test_lock_expires_and_a_second_author_can_take_it():
    import db
    url = os.getenv("COLLAB_TEST_DB_URL")
    if not url:
        pytest.skip("COLLAB_TEST_DB_URL is not set")
    os.environ["DB_URL"] = url
    db.bootstrap_schema()
    start = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    try:
        with db.begin() as conn:
            owner = _user(conn, "owner@uni-a.test", "Owner A", "teacher")
            editor = _user(conn, "editor@uni-a.test", "Editor A", "teacher")
            outsider = _user(conn, "author@uni-b.test", "Author B", "teacher")
            collaboration.ensure_organisation(conn, owner)
            collaboration.ensure_organisation(conn, outsider)
            course_id = conn.execute(sa.text(f"""
                INSERT INTO {db.S}.courses (title, slug, instructor_id, is_published, organisation_id)
                VALUES ('Private', 'private-uni-a', :owner, false, :org) RETURNING id
            """), {"owner": owner["id"], "org": owner["organisation_id"]}).scalar()
            collaboration.assign_owner(conn, course_id, owner["id"])
            module_id = conn.execute(sa.text(f"""
                INSERT INTO {db.S}.modules (course_id, title) VALUES (:course, 'Module') RETURNING id
            """), {"course": course_id}).scalar()
            lesson_id = conn.execute(sa.text(f"""
                INSERT INTO {db.S}.lessons (module_id, title, content_md)
                VALUES (:module, 'Intro', 'Original text.') RETURNING id
            """), {"module": module_id}).scalar()
            course = {"id": course_id, "organisation_id": owner["organisation_id"], "is_default": False, "is_published": False}
            assert collaboration.course_visible(owner, course)
            assert not collaboration.course_visible(outsider, course)
            assert collaboration.access(conn, outsider, lesson_id) is None
            with pytest.raises(collaboration.CollaborationError):
                collaboration.grant_role(conn, owner, course_id, outsider["email"], "editor")

            collaboration.grant_role(conn, owner, course_id, editor["email"], "editor")
            editor["organisation_id"] = owner["organisation_id"]
            reviewer = _user(conn, "reviewer@uni-a.test", "Reviewer A", "teacher", owner["organisation_id"])
            collaboration.grant_role(conn, owner, course_id, reviewer["email"], "reviewer")

            first = collaboration.acquire_lock(conn, lesson_id, editor, now=start)
            assert first["ok"] is True
            blocked = collaboration.acquire_lock(conn, lesson_id, owner, now=start + timedelta(minutes=5))
            assert blocked["ok"] is False
            assert blocked["holder_name"] == "Editor A"
            later = collaboration.acquire_lock(conn, lesson_id, owner, now=start + timedelta(minutes=31))
            assert later["ok"] is True

            collaboration.save_lesson(conn, owner, lesson_id, "Intro", "Original text.\n\nSecond block.", now=start + timedelta(minutes=31))
            with pytest.raises(collaboration.CollaborationError):
                collaboration.save_lesson(conn, reviewer, lesson_id, "Intro", "Reviewer rewrite.", now=start + timedelta(minutes=32))
            blocks = collaboration.blocks_for(conn, lesson_id)
            comment_id = collaboration.add_comment(conn, reviewer, lesson_id, blocks[0]["id"], "Please cite a source.")
            assert comment_id
            notes = collaboration.comments_for(conn, lesson_id)
            assert notes[0]["body"] == "Please cite a source."
            assert collaboration.access(conn, outsider, lesson_id) is None
            with pytest.raises(collaboration.CollaborationError):
                collaboration.add_comment(conn, outsider, lesson_id, blocks[0]["id"], "hidden")

            collaboration.save_lesson(conn, owner, lesson_id, "Intro", "Rewritten text.", now=start + timedelta(minutes=32))
            history = collaboration.versions(conn, lesson_id)
            assert history[0]["display_name"] == "Owner A"
            original = next(item for item in history if item["title"] == "Intro" and item["id"] != history[0]["id"])
            # Restore the version whose body is still the two-block text.
            target = None
            for item in history:
                row = conn.execute(sa.text(f"""
                    SELECT content_md FROM {db.S}.lesson_versions WHERE id = :id
                """), {"id": item["id"]}).scalar()
                if row and "Second block." in row:
                    target = item["id"]
                    break
            assert target
            collaboration.restore_version(conn, owner, lesson_id, target, now=start + timedelta(minutes=33))
            restored = conn.execute(sa.text(f"SELECT content_md FROM {db.S}.lessons WHERE id = :id"), {"id": lesson_id}).scalar()
            assert "Second block." in restored
            assert collaboration.versions(conn, lesson_id)[0]["display_name"] == "Owner A"
            raise _Rollback()
    except _Rollback:
        return


def _user(conn, email, name, role, organisation_id=None):
    import db
    user_id = conn.execute(sa.text(f"""
        INSERT INTO {db.S}.users (email, password_hash, display_name, role, organisation_id)
        VALUES (:email, 'test-hash', :name, :role, :org) RETURNING id
    """), {"email": email, "name": name, "role": role, "org": organisation_id}).scalar()
    return {"id": user_id, "email": email, "display_name": name, "role": role, "organisation_id": organisation_id}
