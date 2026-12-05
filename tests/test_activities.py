"""Branching scenarios, hotspot simulations and extra question types."""

import activities
from tests.test_package_export import _browser, _serve
import package_export


def test_roleplay_has_six_nodes_and_two_branches():
    activity = activities.roleplay_template()
    assert len(activity["nodes"]) == 6
    choices = [node for node in activity["nodes"] if node["type"] == "choice"]
    assert len(choices) == 2
    assert all(len(node["choices"]) == 2 for node in choices)
    assert all(choice.get("feedback") for node in choices for choice in node["choices"])
    good = [
        {"node": "n2", "choice": "Offer to walk through it"},
        {"node": "n5", "choice": "Agree a next check-in"},
    ]
    scored = activities.scenario_points(activity, good)
    assert scored["flags"] == ["helped", "followup"]
    assert scored["ratio"] == 1


def test_hotspot_template_has_three_steps():
    activity = activities.hotspot_template()
    hotspot = next(node for node in activity["nodes"] if node["type"] == "hotspot")
    assert len(hotspot["steps"]) == 3
    path = [{"node": "h2", "step": step["label"]} for step in hotspot["steps"]]
    assert activities.scenario_points(activity, path)["ratio"] == 1


def test_hotspot_requires_three_steps():
    try:
        activities.add_node(activities.empty_scenario(), {
            "id": "h", "type": "hotspot", "text": "Short",
            "steps": [{"label": "Only one"}],
        })
    except activities.ActivityError as exc:
        assert "3" in exc.message
    else:
        raise AssertionError("expected a three-step requirement")


def test_question_types_score_without_a_code_editor():
    assert activities.question_correct({"type": "fill_in", "answer": "Paris"}, " paris ")
    assert not activities.question_correct({"type": "fill_in", "answer": "Paris"}, "Lyon")
    assert activities.question_correct(
        {"type": "drag_drop", "correctOrder": ["A", "B", "C"]},
        ["A", "B", "C"],
    )
    assert activities.question_correct({"type": "hotspot", "correctRegion": "valve"}, "valve")
    exported = activities.public_question({
        "id": 4, "question_type": "multiple_choice", "question_text": "Q",
        "options": ["no", "yes"], "correct_answer": "yes",
    })
    assert exported["correctIndex"] == 1


def test_exported_player_reports_scenario_and_new_questions():
    scenario = activities.empty_scenario()
    scenario = activities.add_node(scenario, {"id": "n1", "type": "content", "text": "A colleague asks.", "next": "n2"})
    scenario = activities.add_node(scenario, {"id": "n2", "type": "choice", "text": "What do you do?", "choices": [
        {"label": "Good path", "next": "n3", "feedback": "Well done.", "score": 1, "flag": "ok"},
        {"label": "Weak path", "next": "n3", "feedback": "Not this time.", "score": 0},
    ]})
    scenario = activities.add_node(scenario, {"id": "n3", "type": "end", "text": "Conversation over."})
    course = {
        "id": 9,
        "slug": "scenario-course",
        "title": "Scenario course",
        "description": "Branching",
        "language": "en",
        "published": True,
        "mastery": 70,
        "activityId": "urn:fastlearn:course:scenario-course",
        "lessons": [
            {
                "id": "1",
                "title": "Talk",
                "html": "<p>Role play.</p>",
                "scenario": scenario,
                "questions": [{
                    "id": "q1", "type": "fill_in", "text": "Capital of France?",
                    "options": [], "answer": "Paris", "explanation": "Paris.",
                }],
            },
            {
                "id": "2",
                "title": "Bench",
                "html": "<p>Simulation.</p>",
                "scenario": activities.hotspot_template(),
                "questions": [],
            },
        ],
        "assets": {},
    }
    server = _serve(package_export.build_scorm12_zip(course))
    host = f"http://127.0.0.1:{server.server_address[1]}"
    playwright, browser = _browser()
    try:
        context = browser.new_context()
        context.add_init_script(__import__("tests.test_package_export", fromlist=["SCORM_API"]).SCORM_API)
        page = context.new_page()
        page.goto(host + "/index.html")
        page.wait_for_selector("#lesson")
        page.get_by_role("button", name="Continue").click()
        page.get_by_role("button", name="Good path").click()
        page.get_by_text("Well done.").wait_for()
        page.locator("input[name='q-q1']").fill("Paris")
        page.get_by_role("button", name="Save answers").click()
        page.get_by_role("button", name="Bench").click()
        page.wait_for_selector("[data-lesson-id='2']")
        page.get_by_role("button", name="Continue").click()
        page.get_by_role("button", name="Put on gloves").click()
        page.get_by_role("button", name="Open the valve").click()
        page.get_by_role("button", name="Read the gauge").click()
        page.get_by_text("Simulation complete.").wait_for()
        page.get_by_role("button", name="Finish and report score").click()
        page.wait_for_function("() => document.body.dataset.lmsStatus === 'passed'")
        assert page.evaluate("document.body.dataset.lmsScore") == "100"
    finally:
        browser.close()
        playwright.stop()
        server.shutdown()
