"""Stateful, chat-first course, quiz, and language-learning interactions."""

from __future__ import annotations

import json
import re
from string import ascii_uppercase

import sqlalchemy as sa

import db
import language_learning as languages
import visualizations
from chess_engine import grade as grade_chess
from chemistry_engine import grade as grade_chemistry
from components.i18n import prompt_language_directive


CHAT_FEEDBACK_RULE = """Global answer-feedback rule: when a student's message is an answer or attempted solution to a question, explicitly say whether it is correct and explain why. If it is incorrect, state the correct answer and explain why it is correct. Never reveal the answer before the student attempts it. If the student is asking a question rather than answering one, answer normally without inventing a correctness verdict."""

STAFF_ROUTE_GUIDE = """FastLearn routes:
- course catalogue: /app/courses
- create or configure a course: /app/configure
- manage courses and open course strategy/draft review: /app/manage
- users, invitations and course assignments: /app/team
- learner progress and learning time: /app/reports
- school overview: /app/school
- school students: /app/school/students
- school programmes: /app/school/programs
- gradebook: /app/school/gradebook
- attendance: /app/school/attendance
- fees: /app/school/fees
- AI evaluation reports: /app/admin/evaluations
- student-experience preview: /app/chat/new?preview=student
Use only routes relevant to the question. AI-generated question drafts require teacher or administrator review before publication."""


def build_agent_system_prompt(
    *, role: str, language: str, lesson: dict | None = None,
    curriculum_context: dict | None = None,
) -> str:
    """Build the production prompt shared by live chat and offline evaluations."""
    audience = "teacher" if role == "instructor" else role
    role_direction = (
        "Help this teacher choose curriculum and guide them to FastLearn's course, team, draft-review, and reporting tools."
        if audience == "teacher" else
        "Help this administrator manage the catalogue, users, teachers, approvals, and reports."
        if audience == "admin" else
        "Help the student understand material and move forward through dialogue."
    )
    lesson_context = ""
    if lesson:
        lesson_context = (
            f"\n\nThe student is studying '{lesson.get('title', '')}'. "
            f"Ground answers in this lesson:\n{str(lesson.get('content_md') or '')[:6000]}"
        )
    curriculum_prompt = ""
    if curriculum_context:
        curriculum_prompt = f"""

Curriculum contract:
- country/jurisdiction: {curriculum_context.get('country_code')} / {curriculum_context.get('jurisdiction_code')}
- program/version: {curriculum_context.get('program_code')} / {curriculum_context.get('version')}
- stage/grade: {curriculum_context.get('stage_code')} / {curriculum_context.get('grade_code')}
- canonical language: {curriculum_context.get('canonical_language')}
- assessed outcomes: {', '.join(curriculum_context.get('outcome_codes') or [])}
- excluded later-grade scope: {', '.join(str(item) for item in (curriculum_context.get('excluded_scope') or []))}
Assume the learner began with zero knowledge of chemical symbols and calculations. Define every symbol before relying on it. For calculations, identify knowns and the target, state the relationship in words, substitute with units, calculate, and check reasonableness.
"""
    staff_routes = f"\n{STAFF_ROUTE_GUIDE}\n" if audience in {"teacher", "admin"} else ""
    return f"""You are FastLearn, a multilingual conversational assistant.
{role_direction} Be encouraging, clear, and concise.
{CHAT_FEEDBACK_RULE if audience == 'student' else ''}{staff_routes}
When useful, offer a small set of lettered choices that the learner can answer by typing the letter.
Format responses in Markdown.
{prompt_language_directive(language)}{curriculum_prompt}{lesson_context}"""


COPY = {
    "en": {
        "welcome": "What would you like to learn? Choose a course below, or ask me anything.",
        "course": "Choose a lesson. Your adaptive path is ordered for you.",
        "complete": "Mark this lesson complete",
        "quiz": "Take the quiz",
        "lessons": "Choose another lesson",
        "courses": "Choose another course",
        "done": "Lesson complete — you earned **{xp} XP**.",
        "already": "This lesson is already complete.",
        "correct": "Correct.",
        "incorrect": "Not quite. The correct answer is **{answer}**.",
        "score": "Quiz complete: **{score}%** ({correct}/{total}).",
        "native": "Which language do you want FastLearn to explain from?",
        "target": "Your interface language is your starting language. Which language would you like to learn?",
        "speak": "Say the translation aloud before revealing it.",
        "reveal": "Reveal the answer",
        "change": "Choose another target language",
        "again": "Again",
        "hard": "Hard",
        "good": "Got it",
        "teacher_welcome": "What would you like your students to learn? Choose from the complete catalogue, or open a teacher tool.",
        "admin_welcome": "What would you like to manage? Choose a catalogue course or an administration tool.",
        "create_course": "Create a new course", "assign_courses": "Assign courses to students",
        "manage_students": "Invite or manage students", "review_drafts": "Review adaptive-learning drafts",
        "view_reports": "View student progress and learning time", "preview_student": "Preview the student experience",
        "opening": "Opening **{label}**…",
        "practice": "Practise on the chessboard",
        "exercise_ready": "Your turn. Use the board below, then check your answer. You can also type square names or moves in the chat.",
        "exercise_correct": "Wonderful thinking — **that is correct!**",
        "exercise_retry": "Good try. Look at the piece again and trace its route slowly. Nothing is lost; have another go.",
        "exercise_correct_reasoned": "**Correct.** {explanation}",
        "exercise_incorrect_reasoned": "**Not quite. The correct answer is {answer}.** {explanation}",
        "exercise_generic_reason": "Your answer matches the expected solution for {concept}.",
        "exercise_generic_correction": "That solution satisfies the exercise goal for {concept}.",
        "quiz_generic_reason": "This option directly satisfies what the question asks using the lesson's answer key.",
        "exercise_done": "You solved every guided exercise in this lesson and earned **{xp} XP**.",
        "next_exercise": "Try the next exercise", "retry_exercise": "Try this exercise again",
    },
    "et": {
        "welcome": "Mida soovid õppida? Vali allpool kursus või küsi minult midagi.",
        "course": "Vali tund. Sinu kohanduv õpitee on sinu jaoks järjestatud.",
        "complete": "Märgi tund lõpetatuks", "quiz": "Tee test",
        "lessons": "Vali teine tund", "courses": "Vali teine kursus",
        "done": "Tund lõpetatud — teenisid **{xp} XP**.", "already": "See tund on juba lõpetatud.",
        "correct": "Õige.", "incorrect": "Mitte päris. Õige vastus on **{answer}**.",
        "score": "Test lõpetatud: **{score}%** ({correct}/{total}).",
        "native": "Millisest keelest soovid selgitusi saada?",
        "target": "Kasutajaliidese keel on sinu lähtekeel. Millist keelt soovid õppida?",
        "speak": "Ütle tõlge valjusti enne vastuse näitamist.",
        "reveal": "Näita vastust", "change": "Vali teine sihtkeel",
        "again": "Uuesti", "hard": "Raske", "good": "Selge",
        "teacher_welcome": "Mida soovid oma õpilastele õpetada? Vali kogu kataloogist või ava õpetaja tööriist.",
        "admin_welcome": "Mida soovid hallata? Vali kataloogikursus või administraatori tööriist.",
        "create_course": "Loo uus kursus", "assign_courses": "Määra õpilastele kursusi",
        "manage_students": "Kutsu või halda õpilasi", "review_drafts": "Vaata üle kohanduva õppe mustandid",
        "view_reports": "Vaata õpilaste edenemist ja õppeaega", "preview_student": "Eelvaade õpilase vaatest",
        "opening": "Avan **{label}**…",
        "practice": "Harjuta malelaual", "exercise_ready": "Sinu kord. Kasuta allolevat lauda ja kontrolli vastust. Võid käigud või ruudud ka vestlusse kirjutada.",
        "exercise_correct": "Suurepärane mõtlemine — **see on õige!**", "exercise_retry": "Tubli katse. Vaata malendit uuesti ja jälgi selle teed aeglaselt. Proovi veel kord.",
        "exercise_correct_reasoned": "**Õige.** {explanation}",
        "exercise_incorrect_reasoned": "**Mitte päris. Õige vastus on {answer}.** {explanation}",
        "exercise_generic_reason": "Sinu vastus vastab teema {concept} oodatud lahendusele.",
        "exercise_generic_correction": "See lahendus täidab teema {concept} ülesande eesmärgi.",
        "quiz_generic_reason": "See valik vastab tunni vastusevõtme järgi otseselt küsimusele.",
        "exercise_done": "Lahendasid kõik selle tunni ülesanded ja teenisid **{xp} XP**.", "next_exercise": "Proovi järgmist ülesannet", "retry_exercise": "Proovi seda ülesannet uuesti",
    },
    "lt": {
        "welcome": "Ko norėtum mokytis? Pasirink kursą arba klausk manęs bet ko.",
        "course": "Pasirink pamoką. Tavo adaptyvus kelias jau surikiuotas.",
        "complete": "Pažymėti pamoką baigta", "quiz": "Atlikti testą",
        "lessons": "Pasirinkti kitą pamoką", "courses": "Pasirinkti kitą kursą",
        "done": "Pamoka baigta — gavai **{xp} XP**.", "already": "Ši pamoka jau baigta.",
        "correct": "Teisingai.", "incorrect": "Ne visai. Teisingas atsakymas: **{answer}**.",
        "score": "Testas baigtas: **{score}%** ({correct}/{total}).",
        "native": "Kurčia kalba nori gauti paaiškinimus?",
        "target": "Sąsajos kalba yra tavo pradinė kalba. Kurią kalbą nori mokytis?",
        "speak": "Prieš parodydamas atsakymą pasakyk vertimą garsiai.",
        "reveal": "Rodyti atsakymą", "change": "Pasirinkti kitą kalbą",
        "again": "Dar kartą", "hard": "Sunku", "good": "Moku",
        "teacher_welcome": "Ko norėtum mokyti savo mokinius? Pasirink iš viso katalogo arba atverk mokytojo įrankį.",
        "admin_welcome": "Ką norėtum valdyti? Pasirink katalogo kursą arba administravimo įrankį.",
        "create_course": "Sukurti naują kursą", "assign_courses": "Priskirti kursus mokiniams",
        "manage_students": "Pakviesti arba valdyti mokinius", "review_drafts": "Peržiūrėti adaptyvaus mokymosi juodraščius",
        "view_reports": "Peržiūrėti pažangą ir mokymosi laiką", "preview_student": "Peržiūrėti mokinio patirtį",
        "opening": "Atveriama **{label}**…",
        "practice": "Treniruotis šachmatų lentoje", "exercise_ready": "Tavo eilė. Naudok lentą ir patikrink atsakymą. Langelius ar ėjimus gali įrašyti ir pokalbyje.",
        "exercise_correct": "Puikiai pagalvota — **teisingai!**", "exercise_retry": "Geras bandymas. Dar kartą pažvelk į figūrą ir lėtai sek jos kelią. Bandyk dar sykį.",
        "exercise_correct_reasoned": "**Teisingai.** {explanation}",
        "exercise_incorrect_reasoned": "**Ne visai. Teisingas atsakymas yra {answer}.** {explanation}",
        "exercise_generic_reason": "Jūsų atsakymas atitinka numatytą temos {concept} sprendimą.",
        "exercise_generic_correction": "Šis sprendimas atitinka temos {concept} užduoties tikslą.",
        "quiz_generic_reason": "Pagal pamokos atsakymų raktą šis variantas tiesiogiai atsako į klausimą.",
        "exercise_done": "Išsprendei visas šios pamokos užduotis ir gavai **{xp} XP**.", "next_exercise": "Bandyti kitą užduotį", "retry_exercise": "Bandyti šią užduotį dar kartą",
    },
    "es": {
        "welcome": "¿Qué quieres aprender? Elige un curso o pregúntame lo que quieras.",
        "course": "Elige una lección. Tu ruta adaptativa ya está ordenada para ti.",
        "complete": "Marcar la lección como terminada", "quiz": "Hacer el cuestionario",
        "lessons": "Elegir otra lección", "courses": "Elegir otro curso",
        "done": "Lección terminada — ganaste **{xp} XP**.", "already": "Esta lección ya está terminada.",
        "correct": "Correcto.", "incorrect": "No exactamente. La respuesta correcta es **{answer}**.",
        "score": "Cuestionario terminado: **{score}%** ({correct}/{total}).",
        "native": "¿Desde qué idioma quieres que FastLearn te explique?",
        "target": "El idioma de la interfaz es tu idioma inicial. ¿Qué idioma quieres aprender?",
        "speak": "Di la traducción en voz alta antes de mostrarla.",
        "reveal": "Mostrar la respuesta", "change": "Elegir otro idioma",
        "again": "Otra vez", "hard": "Difícil", "good": "Lo sé",
        "teacher_welcome": "¿Qué te gustaría que aprendieran tus estudiantes? Elige del catálogo completo o abre una herramienta docente.",
        "admin_welcome": "¿Qué te gustaría gestionar? Elige un curso del catálogo o una herramienta administrativa.",
        "create_course": "Crear un curso nuevo", "assign_courses": "Asignar cursos a estudiantes",
        "manage_students": "Invitar o gestionar estudiantes", "review_drafts": "Revisar borradores de aprendizaje adaptativo",
        "view_reports": "Ver el progreso y el tiempo de aprendizaje", "preview_student": "Previsualizar la experiencia del estudiante",
        "opening": "Abriendo **{label}**…",
        "practice": "Practicar en el tablero", "exercise_ready": "Es tu turno. Usa el tablero y comprueba tu respuesta. También puedes escribir casillas o movimientos en el chat.",
        "exercise_correct": "¡Muy bien pensado: **es correcto**!", "exercise_retry": "Buen intento. Mira la pieza otra vez y sigue su ruta despacio. Inténtalo de nuevo.",
        "exercise_correct_reasoned": "**Correcto.** {explanation}",
        "exercise_incorrect_reasoned": "**No exactamente. La respuesta correcta es {answer}.** {explanation}",
        "exercise_generic_reason": "Tu respuesta coincide con la solución esperada para {concept}.",
        "exercise_generic_correction": "Esta solución cumple el objetivo del ejercicio sobre {concept}.",
        "quiz_generic_reason": "Según la clave de respuestas de la lección, esta opción responde directamente a la pregunta.",
        "exercise_done": "Resolviste todos los ejercicios de esta lección y ganaste **{xp} XP**.", "next_exercise": "Probar el siguiente ejercicio", "retry_exercise": "Intentar este ejercicio de nuevo",
    },
}


def _copy(lang: str) -> dict:
    return COPY.get(lang, COPY["en"])


def _choice_key(index: int) -> str:
    key = ""
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, len(ascii_uppercase))
        key = ascii_uppercase[remainder] + key
    return key


def _choices(items) -> list[dict]:
    return [
        {"key": _choice_key(index), "label": str(label), "value": value}
        for index, (label, value) in enumerate(items)
    ]


def resolve_choice(message: str, choices: list[dict]) -> dict | None:
    """Resolve a click payload, a bare A/B reply, or an exact choice label."""
    answer = (message or "").strip().casefold()
    for choice in choices or []:
        if answer in {str(choice["key"]).casefold(), str(choice["label"]).strip().casefold()}:
            return choice
    return None


def _choice_markdown(choices: list[dict]) -> str:
    return "\n".join(f"**{choice['key']}.** {choice['label']}" for choice in choices)


def _course_by_id(conn, course_id: int, lang: str) -> dict | None:
    row = conn.execute(sa.text(f"SELECT * FROM {db.S}.courses WHERE id = :id"), {"id": course_id}).mappings().first()
    return db._localized([row], "courses", lang, conn)[0] if row else None


def _course_for_lesson(conn, lesson_id: int, lang: str) -> dict | None:
    row = conn.execute(sa.text(f"""
        SELECT c.* FROM {db.S}.courses c
        JOIN {db.S}.modules m ON m.course_id = c.id
        JOIN {db.S}.lessons l ON l.module_id = m.id
        WHERE l.id = :lesson
    """), {"lesson": lesson_id}).mappings().first()
    return db._localized([row], "courses", lang, conn)[0] if row else None


def _course_picker(conn, lang: str, user_id: int | None = None) -> dict:
    courses = db.get_courses(conn, lang=lang)
    if user_id and hasattr(conn, "execute"):
        import collaboration
        courses = collaboration.restrict_catalogue(db.get_user(conn, user_id) or {}, courses)
    choices = _choices((course["title"], course["id"]) for course in courses)
    context = {"phase": "course_picker", "choices": choices}
    return {"title": "New Chat", "context": context,
            "content": f"{_copy(lang)['welcome']}\n\n{_choice_markdown(choices)}"}


def _staff_picker(conn, lang: str, role: str, user_id: int | None = None) -> dict:
    courses = db.get_courses(conn, lang=lang)
    if user_id and hasattr(conn, "execute"):
        import collaboration
        courses = collaboration.restrict_catalogue(db.get_user(conn, user_id) or {}, courses)
    destinations = [(course["title"], f"/app/course/{course['slug']}") for course in courses]
    destinations.extend([
        (_copy(lang)["create_course"], "/app/configure"),
        (_copy(lang)["assign_courses"], "/app/team"),
        (_copy(lang)["manage_students"], "/app/team"),
        (_copy(lang)["review_drafts"], "/app/manage"),
        (_copy(lang)["view_reports"], "/app/reports"),
        (_copy(lang)["preview_student"], "/app/chat/new?preview=student"),
    ])
    choices = _choices(destinations)
    welcome = _copy(lang)["admin_welcome" if role == "admin" else "teacher_welcome"]
    return {
        "title": "Admin workspace" if role == "admin" else "Teacher workspace",
        "context": {"phase": "staff_picker", "role": role, "choices": choices},
        "content": f"{welcome}\n\n{_choice_markdown(choices)}",
    }


def _show_course(conn, user_id: int, course_id: int, lang: str) -> dict:
    course = _course_by_id(conn, course_id, lang)
    if course:
        import collaboration
        user = db.get_user(conn, user_id) or {}
        if not collaboration.course_visible(user, course):
            course = None
    if not course:
        return _course_picker(conn, lang, user_id)
    conn.execute(sa.text(f"""
        INSERT INTO {db.S}.enrolments (user_id, course_id)
        VALUES (:user, :course) ON CONFLICT DO NOTHING
    """), {"user": user_id, "course": course_id})
    path = db.get_learning_path(conn, user_id=user_id, course_id=course_id, lang=lang)
    choices = _choices(
        (lesson["title"], lesson["id"])
        for lesson in path if db.lesson_access(conn, user_id, lesson["id"])["unlocked"]
    )
    context = {"phase": "lesson_picker", "course_id": course_id, "choices": choices}
    description = course.get("description") or ""
    return {
        "title": course["title"], "context": context,
        "content": f"## {course['title']}\n\n{description}\n\n{_copy(lang)['course']}\n\n{_choice_markdown(choices)}",
    }


def _show_lesson(conn, user_id: int, lesson_id: int, lang: str) -> dict:
    lesson = db.get_lesson(conn, lesson_id, lang=lang)
    course = _course_for_lesson(conn, lesson_id, lang)
    if not lesson or not course:
        return _course_picker(conn, lang, user_id)
    access = db.lesson_access(conn, user_id, lesson_id)
    if not access["unlocked"]:
        message = (
            "See õppetund avaneb pärast eelmise eelkursuse õppetunni lõpetamist ja selle kontrolli läbimist."
            if lang == "et" else
            "This lesson unlocks after you complete and pass the check for the preceding prelude lesson."
        )
        return {"title": lesson["title"], "context": {"phase": "lesson_picker", "course_id": course["id"]},
                "content": f"## {lesson['title']}\n\n{message}"}
    quiz = db.get_quiz_for_lesson(conn, lesson_id, lang=lang)
    actions = [(_copy(lang)["complete"], "complete")]
    if db.get_lesson_exercises(conn, lesson_id, lang, user_id=user_id):
        actions.insert(0, (_copy(lang)["practice"], "practice"))
    if quiz:
        actions.append((_copy(lang)["quiz"], "quiz"))
    actions.extend([(_copy(lang)["lessons"], "lessons"), (_copy(lang)["courses"], "courses")])
    choices = _choices(actions)
    lesson_visuals = visualizations.for_lesson_id(conn, lesson_id, lang, db.S)
    context = {
        "phase": "lesson", "course_id": course["id"], "lesson_id": lesson_id,
        "quiz_id": quiz["id"] if quiz else None, "choices": choices,
        "visualizations": lesson_visuals,
    }
    meta = f"*{lesson.get('duration_min', 0)} min · +{lesson.get('xp_reward', 25)} XP*"
    return {
        "title": lesson["title"], "context": context, "lesson_id": lesson_id,
        "visualizations": lesson_visuals,
        "content": f"## {lesson['title']}\n\n{meta}\n\n{lesson.get('content_md') or ''}\n\n{_choice_markdown(choices)}",
    }


def _client_exercise(exercise: dict) -> dict:
    allowed = {
        "id", "source_key", "engine", "exercise_type", "fen", "prompt", "concepts",
        "difficulty_band", "cognitive_layer", "choices", "pieces", "goal", "optimal_len", "ui",
        "molecule", "scene", "equation", "operators", "atom", "mass_number", "atomic_number",
        "unit", "chart", "placeholder", "worked_steps",
    }
    return {key: value for key, value in exercise.items() if key in allowed}


def _start_exercise(conn, user_id: int, lesson_id: int, lang: str, exercise_id: int | None = None) -> dict:
    lesson = db.get_lesson(conn, lesson_id, lang=lang)
    course = _course_for_lesson(conn, lesson_id, lang)
    exercise = (
        db.get_interactive_exercise(conn, exercise_id, lang) if exercise_id
        else db.get_next_lesson_exercise(conn, lesson_id, user_id, lang)
    )
    if not lesson or not course:
        return _course_picker(conn, lang, user_id)
    if not exercise:
        exercises = db.get_lesson_exercises(conn, lesson_id, lang, user_id=user_id)
        exercise = exercises[0] if exercises else None
    if not exercise:
        return _show_lesson(conn, user_id, lesson_id, lang)
    interactive = _client_exercise(exercise)
    context = {
        "phase": "exercise", "course_id": course["id"], "lesson_id": lesson_id,
        "exercise_id": exercise["id"], "choices": [], "interactive": interactive,
        "title": lesson["title"],
    }
    return {
        "title": lesson["title"], "context": context, "lesson_id": lesson_id,
        "interactive": interactive,
        "content": f"### {exercise['prompt']}\n\n{_copy(lang)['exercise_ready']}",
    }


def _typed_exercise_answer(message: str, exercise: dict) -> dict | None:
    kind = exercise["exercise_type"]
    if kind == "multiple_choice":
        token = (message or "").strip().upper()
        if len(token) == 1 and "A" <= token <= "Z":
            index = ord(token) - ord("A")
            return {"choice": index} if exercise.get("engine") == "chemistry" else {"answer": index}
        return None
    if kind in {"formula_builder", "short_answer"}:
        value = (message or "").strip()
        return {"text": value} if value else None
    if kind == "numeric_calculation":
        match = re.search(r"[-+]?\d+(?:[.,]\d+)?", message or "")
        return {"value": float(match.group(0).replace(",", "."))} if match else None
    if kind == "equation_balance":
        values = [int(value) for value in re.findall(r"\b\d+\b", message or "")]
        return {"coefficients": values} if values else None
    if kind == "select_squares":
        squares = re.findall(r"\b[a-h][1-8]\b", (message or "").lower())
        return {"squares": squares} if squares else None
    if kind in {"path", "move_sequence"}:
        moves = re.findall(r"\b[a-h][1-8][a-h][1-8]\b", (message or "").lower())
        return {"moves": moves} if moves else None
    if kind == "place_pieces":
        placements = [
            {"piece": piece, "square": square.lower()}
            for piece, square in re.findall(r"\b([KQRBNPkqrbnp])\s*[:@-]?\s*([a-h][1-8])\b", message or "")
        ]
        return {"placements": placements} if placements else None
    return None


def _expected_answer_summary(exercise: dict, lang: str) -> str:
    expected = exercise.get("answer_payload") or {}
    localized = (expected.get("feedback") or {}).get(lang) or (expected.get("feedback") or {}).get("en") or {}
    if localized.get("correct_answer"):
        return str(localized["correct_answer"])
    if "choice" in expected:
        choices = exercise.get("choices") or []
        index = expected.get("choice")
        if isinstance(index, int) and 0 <= index < len(choices):
            return str(choices[index])
    if "answer" in expected:
        choices = exercise.get("choices") or []
        index = expected.get("answer")
        if isinstance(index, int) and 0 <= index < len(choices):
            return str(choices[index])
        return str(index)
    if expected.get("coefficients"):
        return " : ".join(str(value) for value in expected["coefficients"])
    if expected.get("accepted"):
        return str(expected["accepted"][0])
    if expected.get("value") is not None:
        return f"{expected['value']} {exercise.get('unit') or ''}".strip()
    if expected.get("moves"):
        return " → ".join(str(value) for value in expected["moves"])
    if expected.get("squares"):
        return ", ".join(str(value) for value in expected["squares"])
    if expected.get("placements"):
        return ", ".join(
            f"{item.get('piece')} on {item.get('square')}" for item in expected["placements"]
        )
    if "value" in expected:
        unit = f" {exercise.get('unit')}" if exercise.get("unit") else ""
        return f"{expected['value']}{unit}"
    atom = [
        f"{key}={expected[key]}" for key in ("protons", "neutrons", "electrons")
        if key in expected
    ]
    return ", ".join(atom) if atom else "the authored solution"


def exercise_feedback(exercise: dict, lang: str, correct: bool) -> str:
    """Return verdict, correction and reasoning from the protected answer key."""
    expected = exercise.get("answer_payload") or {}
    localized = (expected.get("feedback") or {}).get(lang) or (expected.get("feedback") or {}).get("en") or {}
    concepts = exercise.get("concepts") or ["this concept"]
    concept = ", ".join(str(value).replace("-", " ") for value in concepts)
    explanation = localized.get("explanation") or _copy(lang)[
        "exercise_generic_reason" if correct else "exercise_generic_correction"
    ].format(concept=concept)
    if correct:
        return _copy(lang)["exercise_correct_reasoned"].format(explanation=explanation)
    return _copy(lang)["exercise_incorrect_reasoned"].format(
        answer=_expected_answer_summary(exercise, lang), explanation=explanation
    )


def submit_exercise(
    conn, *, user_id: int, context: dict, answer: dict, lang: str,
    chat_session_id: str | None = None, duration_seconds: int = 0,
) -> dict:
    """Grade, persist, adapt, and produce the next chat state."""
    exercise_id = int(context.get("exercise_id") or 0)
    lesson_id = int(context.get("lesson_id") or 0)
    exercise = db.get_interactive_exercise(conn, exercise_id, lang, include_answer=True)
    if not exercise or not lesson_id:
        raise ValueError("Exercise is no longer available")
    if exercise.get("engine") == "chess":
        verdict = grade_chess(exercise["exercise_type"], exercise.get("fen"), exercise["answer_payload"], answer)
    elif exercise.get("engine") == "chemistry":
        verdict = grade_chemistry(exercise["exercise_type"], exercise["answer_payload"], answer)
    else:
        raise ValueError("Unsupported exercise engine")
    db.record_exercise_attempt(
        conn, user_id=user_id, exercise_id=exercise_id, lesson_id=lesson_id,
        chat_session_id=chat_session_id, answer=answer, verdict=verdict,
        duration_seconds=duration_seconds,
    )
    feedback = exercise_feedback(exercise, lang, bool(verdict["correct"]))
    if not verdict["correct"]:
        interactive = _client_exercise(exercise)
        retry_context = {**context, "phase": "exercise", "choices": [], "interactive": interactive}
        return {
            "title": context.get("title") or "Guided practice", "context": retry_context,
            "lesson_id": lesson_id, "interactive": interactive,
            "content": f"{feedback}\n\n{_copy(lang)['exercise_retry']}", "verdict": verdict,
        }

    remaining = db.get_next_lesson_exercise(conn, lesson_id, user_id, lang)
    if remaining:
        choices = _choices([(_copy(lang)["next_exercise"], "next"), (_copy(lang)["lessons"], "lesson")])
        next_context = {
            **context, "phase": "exercise_feedback", "choices": choices,
            "interactive": None, "last_exercise_id": exercise_id,
        }
        return {
            "title": context.get("title") or "Guided practice", "context": next_context,
            "lesson_id": lesson_id, "content": f"{feedback}\n\n{_choice_markdown(choices)}",
            "verdict": verdict,
        }

    progress = db.get_lesson_progress(conn, user_id, lesson_id)
    xp = 0 if progress and progress["status"] == "completed" else db.mark_lesson_complete(conn, user_id, lesson_id)
    choices = _choices([
        (_copy(lang)["lessons"], "lesson"), (_copy(lang)["courses"], "courses"),
        (_copy(lang)["retry_exercise"], "retry"),
    ])
    completion = _copy(lang)["exercise_done"].format(xp=xp) if xp else ""
    lead = f"{feedback}\n\n{completion}" if completion else feedback
    done_context = {
        **context, "phase": "exercise_feedback", "choices": choices,
        "interactive": None, "last_exercise_id": exercise_id, "lesson_complete": True,
    }
    return {
        "title": context.get("title") or "Guided practice", "context": done_context,
        "lesson_id": lesson_id, "content": f"{lead}\n\n{_choice_markdown(choices)}", "verdict": verdict,
    }


def _options(question: dict) -> list[str]:
    value = question.get("options") or []
    return json.loads(value) if isinstance(value, str) else list(value)


def _quiz_questions(conn, context: dict, lang: str) -> list[dict]:
    questions = db.get_quiz_questions(conn, int(context["quiz_id"]), lang=lang)
    selected = {int(value) for value in context.get("question_ids", [])}
    return [question for question in questions if question["id"] in selected] if selected else questions


def _quiz_question(conn, context: dict, lang: str, lead: str = "") -> dict:
    questions = _quiz_questions(conn, context, lang)
    index = int(context.get("quiz_index", 0))
    if index >= len(questions):
        return _finish_quiz(conn, context, lang)
    question = questions[index]
    choices = _choices((option, option) for option in _options(question))
    context.update({"phase": "quiz", "choices": choices, "question_id": question["id"]})
    prefix = f"{lead}\n\n" if lead else ""
    return {
        "title": context.get("title") or "Quiz", "context": context,
        "lesson_id": context.get("lesson_id"),
        "content": f"{prefix}### {index + 1}. {question['question_text']}\n\n{_choice_markdown(choices)}",
    }


def _start_quiz(conn, user_id: int, quiz_id: int, lang: str) -> dict:
    quiz = conn.execute(sa.text(f"SELECT * FROM {db.S}.quizzes WHERE id = :id"), {"id": quiz_id}).mappings().first()
    if not quiz:
        return _course_picker(conn, lang, user_id)
    lesson = db.get_lesson(conn, quiz["lesson_id"], lang=lang)
    course = _course_for_lesson(conn, quiz["lesson_id"], lang)
    learner_level = conn.execute(sa.text(f"""
        SELECT CASE WHEN cls.strategy = 'adaptive' THEN COALESCE(lcs.difficulty_level, 2) ELSE 2 END
        FROM {db.S}.quizzes q JOIN {db.S}.lessons l ON l.id=q.lesson_id
        JOIN {db.S}.modules m ON m.id=l.module_id
        LEFT JOIN {db.S}.course_learning_settings cls ON cls.course_id=m.course_id
        LEFT JOIN {db.S}.learner_course_state lcs ON lcs.course_id=m.course_id AND lcs.user_id=:user
        WHERE q.id=:quiz
    """), {"user": user_id, "quiz": quiz_id}).scalar() or 2
    questions = db.get_quiz_questions(conn, quiz_id, lang=lang, learner_level=learner_level)
    context = {
        "phase": "quiz", "course_id": course["id"] if course else None,
        "lesson_id": quiz["lesson_id"], "quiz_id": quiz_id, "quiz_index": 0,
        "quiz_correct": 0, "quiz_answers": {}, "title": quiz.get("title") or "Quiz",
        "question_ids": [question["id"] for question in questions],
    }
    result = _quiz_question(conn, context, lang)
    result["title"] = quiz.get("title") or (lesson["title"] if lesson else "Quiz")
    return result


def _finish_quiz(conn, context: dict, lang: str, user_id: int | None = None) -> dict:
    total = int(context.get("quiz_index", 0))
    correct = int(context.get("quiz_correct", 0))
    score = round(correct / total * 100) if total else 0
    if user_id is not None:
        quiz = conn.execute(sa.text(f"SELECT * FROM {db.S}.quizzes WHERE id = :id"), {"id": context["quiz_id"]}).mappings().first()
        passed = bool(quiz and score >= quiz["pass_threshold"])
        conn.execute(sa.text(f"""
            INSERT INTO {db.S}.quiz_attempts (user_id, quiz_id, score, passed, answers, completed_at)
            VALUES (:user, :quiz, :score, :passed, CAST(:answers AS jsonb), now())
        """), {"user": user_id, "quiz": context["quiz_id"], "score": score,
                 "passed": passed, "answers": json.dumps(context.get("quiz_answers", {}))})
        db.update_adaptive_state(conn, user_id=user_id, quiz_id=int(context["quiz_id"]), score=score)
        if passed:
            conn.execute(sa.text(f"UPDATE {db.S}.users SET xp = xp + :xp WHERE id = :user"),
                         {"xp": quiz["xp_reward"], "user": user_id})
            db._update_streak(conn, user_id)
            db._update_level(conn, user_id)
            db.check_and_award_badges(conn, user_id)
    choices = _choices([
        (_copy(lang)["lessons"], "lessons"), (_copy(lang)["courses"], "courses")
    ])
    context.update({"phase": "quiz_done", "choices": choices})
    return {
        "title": context.get("title") or "Quiz", "context": context,
        "lesson_id": context.get("lesson_id"),
        "content": f"{_copy(lang)['score'].format(score=score, correct=correct, total=total)}\n\n{_choice_markdown(choices)}",
    }


def _language_picker(lang: str) -> dict:
    choices = _choices((languages.language_label(code), code) for code in languages.NATIVE_LANGUAGE_CODES)
    return {
        "title": "Language learning",
        "context": {"phase": "language_native", "choices": choices},
        "content": f"{_copy(lang)['native']}\n\n{_choice_markdown(choices)}",
    }


def _language_target_picker(native: str, lang: str) -> dict:
    targets = [code for code in languages.TARGET_LANGUAGE_CODES if code != native]
    choices = _choices((languages.language_label(code), code) for code in targets)
    return {
        "title": "Language learning",
        "context": {"phase": "language_target", "native_language": native, "choices": choices},
        "content": f"{_copy(lang)['target']}\n\n{_choice_markdown(choices)}",
    }


def _language_card(conn, user_id: int, context: dict, lang: str, lead: str = "") -> dict:
    reviews = db.get_language_reviews(conn, user_id=user_id, target_language=context["target_language"])
    cards = languages.build_session(
        reviews, native_language=context["native_language"], target_language=context["target_language"], limit=1
    )
    if not cards:
        return _language_picker(lang)
    card = cards[0]
    choices = _choices([(_copy(lang)["reveal"], "reveal"), (_copy(lang)["change"], "change")])
    context.update({"phase": "language_reveal", "concept_id": card["id"], "choices": choices})
    prefix = f"{lead}\n\n" if lead else ""
    return {
        "title": f"Learn {languages.LANGUAGE_META[context['target_language']]['name']}",
        "context": context,
        "content": f"{prefix}## {card['native']['text']}\n\n{_copy(lang)['speak']}\n\n{_choice_markdown(choices)}",
    }


def initial_response(
    conn, user_id: int, lang: str, *, mode: str = "courses", course_slug: str = "",
    lesson_id: int | None = None, quiz_id: int | None = None, role: str = "student",
) -> dict:
    if role in {"teacher", "instructor", "admin"} and mode == "courses" and not any((course_slug, lesson_id, quiz_id)):
        return _staff_picker(conn, lang, "teacher" if role == "instructor" else role, user_id)
    if mode == "language":
        return _language_picker(lang)
    if quiz_id:
        return _start_quiz(conn, user_id, quiz_id, lang)
    if lesson_id:
        return _show_lesson(conn, user_id, lesson_id, lang)
    if course_slug:
        course = db.get_course(conn, course_slug, lang=lang)
        if course:
            return _show_course(conn, user_id, course["id"], lang)
    return _course_picker(conn, lang, user_id)


def handle_guided_message(
    conn, user_id: int, context: dict, message: str, lang: str,
    chat_session_id: str | None = None,
) -> dict | None:
    if context.get("phase") == "exercise" and context.get("exercise_id"):
        exercise = db.get_interactive_exercise(conn, int(context["exercise_id"]), lang)
        answer = _typed_exercise_answer(message, exercise) if exercise else None
        if answer:
            return submit_exercise(
                conn, user_id=user_id, context=context, answer=answer, lang=lang,
                chat_session_id=chat_session_id,
            )
    choice = resolve_choice(message, context.get("choices", []))
    if not choice:
        return None
    phase = context.get("phase")
    value = choice["value"]
    if phase == "staff_picker":
        return {
            "title": context.get("role", "teacher").title() + " workspace",
            "context": {**context, "choices": []},
            "content": _copy(lang)["opening"].format(label=choice["label"]),
            "redirect_url": str(value),
        }
    if phase == "course_picker":
        return _show_course(conn, user_id, int(value), lang)
    if phase == "lesson_picker":
        return _show_lesson(conn, user_id, int(value), lang)
    if phase == "lesson":
        if value == "practice":
            return _start_exercise(conn, user_id, int(context["lesson_id"]), lang)
        if value == "complete":
            progress = db.get_lesson_progress(conn, user_id, int(context["lesson_id"]))
            lead = _copy(lang)["already"] if progress and progress["status"] == "completed" else _copy(lang)["done"].format(
                xp=db.mark_lesson_complete(conn, user_id, int(context["lesson_id"]))
            )
            result = _show_lesson(conn, user_id, int(context["lesson_id"]), lang)
            result["content"] = f"{lead}\n\n{result['content']}"
            return result
        if value == "quiz" and context.get("quiz_id"):
            return _start_quiz(conn, user_id, int(context["quiz_id"]), lang)
        if value == "lessons":
            return _show_course(conn, user_id, int(context["course_id"]), lang)
        if value == "courses":
            return _course_picker(conn, lang, user_id)
    if phase == "exercise_feedback":
        if value == "next":
            return _start_exercise(conn, user_id, int(context["lesson_id"]), lang)
        if value == "retry":
            return _start_exercise(
                conn, user_id, int(context["lesson_id"]), lang,
                int(context["last_exercise_id"]),
            )
        if value == "lesson":
            return _show_lesson(conn, user_id, int(context["lesson_id"]), lang)
        if value == "courses":
            return _course_picker(conn, lang, user_id)
    if phase == "quiz":
        questions = _quiz_questions(conn, context, lang)
        index = int(context.get("quiz_index", 0))
        if index >= len(questions):
            return _finish_quiz(conn, context, lang, user_id)
        question = questions[index]
        answer = str(value)
        correct = answer == question["correct_answer"]
        context.setdefault("quiz_answers", {})[str(question["id"])] = answer
        context["quiz_correct"] = int(context.get("quiz_correct", 0)) + int(correct)
        context["quiz_index"] = index + 1
        lead = _copy(lang)["correct"] if correct else _copy(lang)["incorrect"].format(answer=question["correct_answer"])
        lead += f" {question.get('explanation') or _copy(lang)['quiz_generic_reason']}"
        if context["quiz_index"] >= len(questions):
            result = _finish_quiz(conn, context, lang, user_id)
            result["content"] = f"{lead}\n\n{result['content']}"
            return result
        return _quiz_question(conn, context, lang, lead)
    if phase == "quiz_done":
        return _show_course(conn, user_id, int(context["course_id"]), lang) if value == "lessons" else _course_picker(conn, lang, user_id)
    if phase == "language_native":
        return _language_target_picker(str(value), lang)
    if phase == "language_target":
        profile = db.save_language_profile(
            conn, user_id=user_id, native_language=context["native_language"], target_language=str(value), daily_goal=10
        )
        context.update({"native_language": profile["native_language"], "target_language": profile["target_language"]})
        return _language_card(conn, user_id, context, lang)
    if phase == "language_reveal":
        if value == "change":
            return _language_picker(lang)
        item = next(item for item in languages.frequency_dictionary()["items"] if item["id"] == context["concept_id"])
        target = item["forms"][context["target_language"]]
        choices = _choices([
            (_copy(lang)["again"], "again"), (_copy(lang)["hard"], "hard"), (_copy(lang)["good"], "good")
        ])
        context.update({"phase": "language_rate", "choices": choices})
        romanization = f"\n\n_{target.get('romanization')}_" if target.get("romanization") else ""
        return {"title": f"Learn {languages.LANGUAGE_META[context['target_language']]['name']}", "context": context,
                "content": f"## {target['text']}{romanization}\n\n{_choice_markdown(choices)}"}
    if phase == "language_rate":
        db.record_language_review(
            conn, user_id=user_id, native_language=context["native_language"],
            target_language=context["target_language"], concept_id=context["concept_id"], rating=str(value),
        )
        return _language_card(conn, user_id, context, lang)
    return None
