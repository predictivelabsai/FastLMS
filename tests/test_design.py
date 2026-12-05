"""Block authoring and course theme survive export."""

import io
import zipfile

import design
import package_export


def test_sample_blocks_cover_structure_media_and_questions():
    html = design.render_blocks(design.sample_blocks())
    for marker in ("<h2>", "<img ", "alt=\"A simple mark\"", "<video ", "fl-columns", "fl-callout", "<details>", "fl-button", "data-block=\"quiz\""):
        assert marker in html


def test_image_without_alt_is_refused():
    try:
        design.make_block("image", "Figure", src="media/uploads/1/a.png")
    except design.DesignError as exc:
        assert "alt" in exc.message
    else:
        raise AssertionError("expected alt text to be required")


def test_theme_css_is_kept_in_the_package():
    theme = design.clean_theme({
        "font": "georgia",
        "heading_font": "georgia",
        "colour": "#123456",
        "background": "#ffffff",
        "text": "#111111",
        "layout": "narrow",
        "custom_css": "javascript:alert(1); .brand { letter-spacing: 0.02em; }",
    })
    css = design.theme_css(theme)
    assert "#123456" in css
    assert "Georgia" in css
    assert "40rem" in css
    assert "javascript:" not in css
    assert "letter-spacing" in css
    course = {
        "id": 3,
        "slug": "themed",
        "title": "Themed",
        "description": "Design",
        "language": "en",
        "published": True,
        "mastery": 0,
        "activityId": "urn:fastlearn:course:themed",
        "lessons": [{"id": "1", "title": "One", "html": design.render_blocks(design.sample_blocks()), "questions": []}],
        "assets": {},
        "themeCss": css,
        "logo": "",
        "layout": "narrow",
    }
    package = package_export.build_scorm12_zip(course)
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        packed = archive.read("player.css").decode()
        script = archive.read("course.js").decode()
    assert "#123456" in packed
    assert "Georgia" in packed
    assert '"layout": "narrow"' in script or '"layout":"narrow"' in script.replace(" ", "")


def test_upload_stays_on_the_server_and_roundtrips():
    src = design.save_upload(9, "mark.png", b"png-bytes")
    assert src.startswith("media/uploads/9/")
    assert design.upload_bytes(src) == b"png-bytes"
    try:
        design.save_upload(9, "notes.exe", b"nope")
    except design.DesignError:
        pass
    else:
        raise AssertionError("expected a refused upload")
