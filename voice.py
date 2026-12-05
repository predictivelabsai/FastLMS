"""Voice session route. Realtime voice to non-EU providers is disabled."""

from __future__ import annotations

from collections.abc import Callable

from starlette.responses import JSONResponse

import db
from components.i18n import prompt_language_directive
from learning_chat import CHAT_FEEDBACK_RULE


SUPPORTED_LANGUAGES = {"en", "et", "lt", "es"}


def _voice_instructions(user: dict, chat_session: dict, history: list[dict], lang: str,
                        curriculum: dict | None = None) -> str:
    """Build a short, spoken-friendly prompt grounded in the active tutor thread."""
    context = chat_session.get("context") or {}
    role = context.get("role") or user.get("role") or "student"
    role_direction = {
        "teacher": "Help the teacher plan curriculum and support their students.",
        "instructor": "Help the teacher plan curriculum and support their students.",
        "admin": "Help the administrator manage learning programmes and support their school.",
    }.get(role, "Tutor the learner with clear explanations and useful follow-up questions.")
    recent = []
    for message in history[-8:]:
        if message.get("role") not in {"user", "assistant"}:
            continue
        speaker = "Learner" if message["role"] == "user" else "Tutor"
        text = " ".join(str(message.get("content") or "").split())[:500]
        if text:
            recent.append(f"{speaker}: {text}")
    thread_context = "\n".join(recent)
    curriculum_direction = ""
    if curriculum:
        curriculum_direction = (
            f" Teach only within {curriculum.get('country_name') or curriculum.get('country_code')} "
            f"{curriculum.get('grade_label') or curriculum.get('grade_code')} using curriculum "
            f"{curriculum.get('program_code')} version {curriculum.get('version')}. "
            "Treat chemical symbols and calculations as new unless the learner has demonstrated them. "
            "Use the curriculum's canonical language by default and do not drift into later-grade scope."
        )
    return (
        "You are FastLearn's conversational voice tutor. "
        f"{role_direction} Keep each spoken response concise, encouraging, and easy to follow. "
        f"{CHAT_FEEDBACK_RULE if role == 'student' else ''} {curriculum_direction} "
        "Use examples when helpful. Never claim that progress, quiz results, or account data changed "
        "unless the learner completes that action in FastLearn."
        f"{prompt_language_directive(lang)}"
        + (f"\n\nRecent tutor conversation:\n{thread_context}" if thread_context else "")
    )


def register_voice_routes(app, get_session_user: Callable):
    """Register session-authenticated voice setup and transcript persistence routes."""

    @app.post("/app/voice/session")
    async def create_voice_session(req):
        user = get_session_user(req)
        if not user:
            return JSONResponse({"error": "Sign in before using voice."}, status_code=401)
        try:
            payload = await req.json()
        except Exception:
            return JSONResponse({"error": "Invalid voice request."}, status_code=400)
        chat_id = str(payload.get("chat") or "").strip()
        lang = str(payload.get("lang") or "en").lower()
        if lang not in SUPPORTED_LANGUAGES:
            lang = "en"
        with db.connect() as conn:
            chat_session = db.get_chat_session(conn, user["id"], chat_id)
        if not chat_session:
            return JSONResponse({"error": "Chat not found."}, status_code=404)
        response = JSONResponse({
            "error": (
                "Voice tutoring is disabled because it would send conversation and course "
                "data to a non-EU provider. Use the text tutor, which calls EU-hosted Mistral."
            ),
        }, status_code=410)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/app/voice/transcript")
    async def save_voice_transcript(req):
        user = get_session_user(req)
        if not user:
            return JSONResponse({"error": "Sign in before using voice."}, status_code=401)
        try:
            payload = await req.json()
        except Exception:
            return JSONResponse({"error": "Invalid transcript."}, status_code=400)
        chat_id = str(payload.get("chat") or "").strip()
        role = str(payload.get("role") or "").strip()
        content = str(payload.get("content") or "").strip()
        if role not in {"user", "assistant"} or not content or len(content) > 20_000:
            return JSONResponse({"error": "Invalid transcript."}, status_code=422)
        with db.begin() as conn:
            chat_session = db.get_chat_session(conn, user["id"], chat_id)
            if not chat_session:
                return JSONResponse({"error": "Chat not found."}, status_code=404)
            db.add_chat_message(
                conn,
                user_id=user["id"],
                session_id=chat_id,
                role=role,
                content=content,
                lesson_id=(chat_session.get("context") or {}).get("lesson_id"),
            )
        response = JSONResponse({"ok": True})
        response.headers["Cache-Control"] = "no-store"
        return response
