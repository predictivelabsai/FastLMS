"""No-code scenarios, hotspot simulations and extra question types.

An author builds a scenario from nodes. A choice node has two or more
branches, each with feedback and a score. A hotspot node is a three-step
click sequence. Score and flags travel with the learner. The same document
is what the exported player runs.
"""

from __future__ import annotations

import json
import re

QUESTION_TYPES = {"multiple_choice", "fill_in", "drag_drop", "hotspot"}


class ActivityError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def empty_scenario() -> dict:
    return {"kind": "scenario", "start": "", "nodes": []}


def _node(activity: dict, node_id: str) -> dict | None:
    return next((node for node in activity.get("nodes") or [] if node.get("id") == node_id), None)


def add_node(activity: dict, node: dict) -> dict:
    node_id = re.sub(r"[^a-z0-9_-]", "", str(node.get("id") or "").lower())
    if not node_id:
        raise ActivityError("Give the node an id such as n1.")
    kind = node.get("type")
    if kind not in {"content", "choice", "hotspot", "end"}:
        raise ActivityError("Node type must be content, choice, hotspot or end.")
    stored = {"id": node_id, "type": kind, "text": str(node.get("text") or "").strip()}
    if kind == "content":
        stored["next"] = str(node.get("next") or "").strip()
    elif kind == "choice":
        choices = []
        for choice in node.get("choices") or []:
            label = str(choice.get("label") or "").strip()
            if not label:
                continue
            choices.append({
                "label": label,
                "next": str(choice.get("next") or "").strip(),
                "feedback": str(choice.get("feedback") or "").strip(),
                "score": int(choice.get("score") or 0),
                "flag": str(choice.get("flag") or "").strip(),
            })
        if len(choices) < 2:
            raise ActivityError("A choice node needs at least two branches.")
        stored["choices"] = choices
    elif kind == "hotspot":
        steps = []
        for step in node.get("steps") or []:
            label = str(step.get("label") or "").strip()
            if not label:
                continue
            steps.append({
                "label": label,
                "feedback": str(step.get("feedback") or "Correct.").strip(),
            })
        if len(steps) < 3:
            raise ActivityError("A hotspot simulation needs 3 steps.")
        stored["steps"] = steps[:3]
        stored["next"] = str(node.get("next") or "").strip()
    activity = {"kind": "scenario", "start": activity.get("start") or node_id, "nodes": list(activity.get("nodes") or [])}
    activity["nodes"] = [item for item in activity["nodes"] if item.get("id") != node_id]
    activity["nodes"].append(stored)
    if not activity["start"]:
        activity["start"] = node_id
    return activity


def roleplay_template() -> dict:
    """Six nodes and two branches, ready for an author to rewrite the text."""
    activity = empty_scenario()
    activity = add_node(activity, {"id": "n1", "type": "content", "text": "A colleague asks for help with a task.", "next": "n2"})
    activity = add_node(activity, {"id": "n2", "type": "choice", "text": "What do you do?", "choices": [
        {"label": "Offer to walk through it", "next": "n3", "feedback": "They look relieved.", "score": 1, "flag": "helped"},
        {"label": "Say you are too busy", "next": "n4", "feedback": "The task stalls.", "score": 0, "flag": "declined"},
    ]})
    activity = add_node(activity, {"id": "n3", "type": "content", "text": "You explain the first step and check they understood.", "next": "n5"})
    activity = add_node(activity, {"id": "n4", "type": "content", "text": "You leave. Later the same question comes back.", "next": "n5"})
    activity = add_node(activity, {"id": "n5", "type": "choice", "text": "How do you close the conversation?", "choices": [
        {"label": "Agree a next check-in", "next": "n6", "feedback": "You both know what happens next.", "score": 1, "flag": "followup"},
        {"label": "End without a plan", "next": "n6", "feedback": "Nothing is scheduled.", "score": 0},
    ]})
    activity = add_node(activity, {"id": "n6", "type": "end", "text": "The conversation is over."})
    return activity


def hotspot_template() -> dict:
    activity = empty_scenario()
    activity = add_node(activity, {"id": "h1", "type": "content", "text": "Start the bench simulation.", "next": "h2"})
    activity = add_node(activity, {
        "id": "h2", "type": "hotspot", "text": "Perform the three steps in order.",
        "steps": [
            {"label": "Put on gloves", "feedback": "Gloves are on."},
            {"label": "Open the valve", "feedback": "The valve is open."},
            {"label": "Read the gauge", "feedback": "The gauge is in range."},
        ],
        "next": "h3",
    })
    activity = add_node(activity, {"id": "h3", "type": "end", "text": "Simulation complete."})
    return activity


def scenario_points(activity: dict, path: list[dict]) -> dict:
    """Score a finished path. path items are {node, choice} or {node, step}."""
    maximum = 0
    earned = 0
    flags = []
    for node in activity.get("nodes") or []:
        if node.get("type") == "choice":
            maximum += max((int(choice.get("score") or 0) for choice in node.get("choices") or []), default=0)
        elif node.get("type") == "hotspot":
            maximum += len(node.get("steps") or [])
    for event in path:
        node = _node(activity, event.get("node"))
        if not node:
            continue
        if node.get("type") == "choice":
            choice = next((item for item in node.get("choices") or [] if item.get("label") == event.get("choice")), None)
            if choice:
                earned += int(choice.get("score") or 0)
                if choice.get("flag"):
                    flags.append(choice["flag"])
        elif node.get("type") == "hotspot" and event.get("step"):
            earned += 1
    ratio = 1.0 if maximum == 0 else earned / maximum
    return {"earned": earned, "maximum": maximum, "ratio": ratio, "flags": flags}


def question_correct(question: dict, answer) -> bool:
    kind = question.get("type") or question.get("question_type") or "multiple_choice"
    if kind == "fill_in":
        expected = str(question.get("answer") or question.get("correct_answer") or "").strip().lower()
        return str(answer or "").strip().lower() == expected
    if kind == "drag_drop":
        order = question.get("correctOrder")
        if order is None:
            order = [part.strip() for part in str(question.get("correct_answer") or "").split("|") if part.strip()]
        given = answer if isinstance(answer, list) else [part.strip() for part in str(answer or "").split("|") if part.strip()]
        return [str(item) for item in given] == [str(item) for item in order]
    if kind == "hotspot":
        expected = str(question.get("correctRegion") or question.get("correct_answer") or "")
        return str(answer or "") == expected
    options = question.get("options") or []
    if isinstance(answer, int) or (isinstance(answer, str) and str(answer).isdigit() and "correctIndex" in question):
        return int(answer) == int(question.get("correctIndex") or 0)
    return str(answer or "") == str(question.get("correct_answer") or (options[int(question.get("correctIndex") or 0)] if options else ""))


def load_activity(raw) -> dict:
    if not raw:
        return empty_scenario()
    if isinstance(raw, str):
        raw = json.loads(raw)
    if not isinstance(raw, dict):
        return empty_scenario()
    return {"kind": "scenario", "start": raw.get("start") or "", "nodes": list(raw.get("nodes") or [])}


def save_activity(conn, lesson_id: int, activity: dict) -> None:
    import sqlalchemy as sa
    import db
    conn.execute(sa.text(f"""
        UPDATE {db.S}.lessons SET activity_json = CAST(:payload AS jsonb) WHERE id = :lesson
    """), {"payload": json.dumps(activity), "lesson": lesson_id})


def register(app, require_teacher):
    from fasthtml.common import A, Button, Div, Form, H1, Input, Label, Li, Option, P, Select, Textarea, Ul
    from starlette.responses import RedirectResponse
    import sqlalchemy as sa
    import db
    from components.layout import app_shell

    def _lesson(conn, lesson_id, user):
        import collaboration
        return collaboration.access(conn, user, lesson_id)

    @app.get("/app/author/scenario/{lesson_id:int}")
    def scenario_page(req, lesson_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        with db.connect() as conn:
            lesson = _lesson(conn, lesson_id, user)
            if not lesson or lesson.get("role") not in {"owner", "editor"}:
                return RedirectResponse("/app/manage", status_code=303)
            raw = conn.execute(sa.text(f"SELECT activity_json FROM {db.S}.lessons WHERE id = :id"), {"id": lesson_id}).scalar()
            activity = load_activity(raw)
        nodes = Ul(*[Li(f"{node['id']} · {node['type']} · {node.get('text', '')[:80]}") for node in activity["nodes"]])
        content = Div(
            H1("Scenario"),
            P("Add nodes without code. A choice has two branches. A hotspot simulation has three steps."),
            nodes,
            Form(
                Button("Insert role-play example", name="template", value="roleplay", cls="btn btn-secondary"),
                Button("Insert 3-step hotspot example", name="template", value="hotspot", cls="btn btn-secondary"),
                method="post", action=f"/app/author/scenario/{lesson_id}",
            ),
            Form(
                Label("Node id", cls="form-label"), Input(name="node_id", cls="form-input", required=True),
                Label("Type", cls="form-label"), Select(
                    Option("Content", value="content"), Option("Choice", value="choice"),
                    Option("Hotspot", value="hotspot"), Option("End", value="end"),
                    name="node_type", cls="form-input"),
                Label("Text", cls="form-label"), Textarea(name="text", cls="form-input", rows=3),
                Label("Next node", cls="form-label"), Input(name="next", cls="form-input"),
                Label("Choice A", cls="form-label"), Input(name="c1_label", cls="form-input"),
                Input(name="c1_next", cls="form-input", placeholder="next"),
                Input(name="c1_feedback", cls="form-input", placeholder="feedback"),
                Input(name="c1_score", cls="form-input", placeholder="score", value="1"),
                Input(name="c1_flag", cls="form-input", placeholder="flag"),
                Label("Choice B", cls="form-label"), Input(name="c2_label", cls="form-input"),
                Input(name="c2_next", cls="form-input", placeholder="next"),
                Input(name="c2_feedback", cls="form-input", placeholder="feedback"),
                Input(name="c2_score", cls="form-input", placeholder="score", value="0"),
                Label("Hotspot steps", cls="form-label"),
                Input(name="s1", cls="form-input", placeholder="Step 1"),
                Input(name="s2", cls="form-input", placeholder="Step 2"),
                Input(name="s3", cls="form-input", placeholder="Step 3"),
                Button("Add node", type="submit", cls="btn btn-primary"),
                method="post", action=f"/app/author/scenario/{lesson_id}", cls="strategy-form",
            ),
            A("Back", href=f"/app/collaborate/lesson/{lesson_id}"),
            cls="page-content",
        )
        return app_shell(content, user=user, active="manage", lang="en", current_path=f"/app/author/scenario/{lesson_id}")

    @app.post("/app/author/scenario/{lesson_id:int}")
    async def scenario_save(req, lesson_id: int):
        user, redir = require_teacher(req)
        if redir:
            return redir
        form = await req.form()
        with db.begin() as conn:
            lesson = _lesson(conn, lesson_id, user)
            if not lesson or lesson.get("role") not in {"owner", "editor"}:
                return RedirectResponse("/app/manage", status_code=303)
            raw = conn.execute(sa.text(f"SELECT activity_json FROM {db.S}.lessons WHERE id = :id"), {"id": lesson_id}).scalar()
            template = str(form.get("template") or "")
            if template == "roleplay":
                activity = roleplay_template()
            elif template == "hotspot":
                activity = hotspot_template()
            else:
                activity = load_activity(raw)
                node = {
                    "id": form.get("node_id"),
                    "type": form.get("node_type"),
                    "text": form.get("text"),
                    "next": form.get("next"),
                    "choices": [
                        {"label": form.get("c1_label"), "next": form.get("c1_next"), "feedback": form.get("c1_feedback"), "score": form.get("c1_score") or 0, "flag": form.get("c1_flag")},
                        {"label": form.get("c2_label"), "next": form.get("c2_next"), "feedback": form.get("c2_feedback"), "score": form.get("c2_score") or 0, "flag": ""},
                    ],
                    "steps": [{"label": form.get("s1"), "feedback": "Done."}, {"label": form.get("s2"), "feedback": "Done."}, {"label": form.get("s3"), "feedback": "Done."}],
                }
                try:
                    activity = add_node(activity, node)
                except ActivityError as exc:
                    from urllib.parse import quote
                    return RedirectResponse(f"/app/author/scenario/{lesson_id}?error={quote(exc.message)}", status_code=303)
            save_activity(conn, lesson_id, activity)
        return RedirectResponse(f"/app/author/scenario/{lesson_id}", status_code=303)


def public_question(question: dict) -> dict:
    options = question.get("options") or []
    if isinstance(options, str):
        options = json.loads(options)
    kind = question.get("question_type") or question.get("type") or "multiple_choice"
    answer = str(question.get("correct_answer") or "")
    payload = {
        "id": str(question.get("id")),
        "type": kind,
        "text": str(question.get("question_text") or question.get("text") or ""),
        "options": [str(option) for option in options],
        "explanation": str(question.get("explanation") or ""),
        "aiGenerated": question.get("source_type") == "llm",
    }
    if kind == "multiple_choice":
        payload["correctIndex"] = options.index(answer) if answer in options else 0
    elif kind == "fill_in":
        payload["answer"] = answer
    elif kind == "drag_drop":
        payload["correctOrder"] = [part.strip() for part in answer.split("|") if part.strip()] or list(payload["options"])
    elif kind == "hotspot":
        payload["correctRegion"] = answer
    else:
        payload["correctIndex"] = 0
    return payload
