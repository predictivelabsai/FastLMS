/* FastLearn offline course player. SCORM 1.2 and xAPI/cmi5. No network calls except a configured LRS. */
(function () {
  "use strict";

  var course = window.FASTLEARN_COURSE || { title: "Course", lessons: [], mastery: 70, format: "web" };
  var started = Date.now();
  var scorm = null;
  var scormOn = false;
  var finished = false;
  var state = { lesson: 0, visited: {}, answers: {}, checked: {} };
  var lrs = null;
  var sent = {};
  window.__fastlearnStatements = [];

  function findAPI(win) {
    var attempts = 0;
    var cursor = win;
    while (cursor && attempts < 12) {
      if (cursor.API) return cursor.API;
      attempts += 1;
      if (cursor.parent && cursor.parent !== cursor) cursor = cursor.parent;
      else break;
    }
    if (win.opener) {
      try { return findAPI(win.opener); } catch (error) { return null; }
    }
    return null;
  }

  function scormOk(value) {
    return value === true || value === "true" || value === "True";
  }

  function initScorm() {
    if (course.format === "web") return;
    scorm = findAPI(window);
    if (!scorm || !scorm.LMSInitialize) return;
    scormOn = scormOk(scorm.LMSInitialize(""));
    if (!scormOn) return;
    var location = scorm.LMSGetValue("cmi.core.lesson_location") || "";
    var suspend = scorm.LMSGetValue("cmi.suspend_data") || "";
    var status = scorm.LMSGetValue("cmi.core.lesson_status") || "";
    if (suspend) {
      try {
        var saved = JSON.parse(suspend);
        state.answers = saved.answers || {};
        state.visited = saved.visited || {};
        state.checked = saved.checked || {};
        if (typeof saved.lesson === "number") state.lesson = saved.lesson;
      } catch (error) { /* ignore corrupt suspend data */ }
    }
    if (location && !isNaN(parseInt(location, 10))) state.lesson = parseInt(location, 10);
    if (status === "passed" || status === "completed" || status === "failed") finished = true;
    scorm.LMSSetValue("cmi.core.lesson_status", finished ? status : "incomplete");
    scorm.LMSCommit("");
  }

  function sessionTime() {
    var total = Math.max(0, Math.floor((Date.now() - started) / 10));
    var cs = total % 100;
    var seconds = Math.floor(total / 100);
    var ss = seconds % 60;
    var minutes = Math.floor(seconds / 60) % 60;
    var hours = Math.floor(seconds / 3600);
    function pad(value, width) { return String(value).padStart(width, "0"); }
    return pad(hours, 4) + ":" + pad(minutes, 2) + ":" + pad(ss, 2) + "." + pad(cs, 2);
  }

  function persist(status) {
    if (!scormOn) return;
    var payload = JSON.stringify({
      lesson: state.lesson, visited: state.visited, answers: state.answers, checked: state.checked,
    });
    if (payload.length > 4000) {
      payload = JSON.stringify({ lesson: state.lesson, visited: state.visited });
    }
    if (payload.length > 4000) payload = JSON.stringify({ lesson: state.lesson });
    scorm.LMSSetValue("cmi.suspend_data", payload);
    scorm.LMSSetValue("cmi.core.lesson_location", String(state.lesson));
    scorm.LMSSetValue("cmi.core.session_time", sessionTime());
    if (status) scorm.LMSSetValue("cmi.core.lesson_status", status);
    scorm.LMSCommit("");
  }

  function questions() {
    var all = [];
    (course.lessons || []).forEach(function (lesson) {
      (lesson.questions || []).forEach(function (question) { all.push(question); });
    });
    return all;
  }

  function score() {
    var all = questions();
    if (!all.length) return 100;
    var correct = all.filter(function (question) {
      return Number(state.answers[question.id]) === Number(question.correctIndex);
    }).length;
    return Math.round((correct / all.length) * 100);
  }

  function ready() {
    var lessons = course.lessons || [];
    if (!lessons.length) return true;
    var seen = lessons.every(function (lesson) { return state.visited[lesson.id]; });
    var answered = questions().every(function (question) {
      return state.answers[question.id] !== undefined;
    });
    return seen && answered;
  }

  function outcome() {
    var value = score();
    var mastery = Number(course.mastery || 0);
    if (!questions().length) return { score: value, status: "completed", success: true };
    var passed = value >= mastery;
    return { score: value, status: passed ? "passed" : "failed", success: passed };
  }

  function parseActor(raw) {
    if (!raw) return { mbox: "mailto:learner@example.com", name: "Learner", objectType: "Agent" };
    try { return JSON.parse(raw); } catch (error) { return { mbox: "mailto:" + raw, objectType: "Agent" }; }
  }

  function lrsConfig() {
    if (course.format !== "xapi") return null;
    var params = new URLSearchParams(location.search);
    var baked = window.FASTLEARN_LRS || {};
    var endpoint = params.get("endpoint") || baked.endpoint || "";
    var auth = params.get("auth") || baked.auth || "";
    if (auth && !/^(Basic|Bearer)\s/i.test(auth)) auth = "Basic " + auth;
    if (endpoint && endpoint.slice(-1) !== "/") endpoint += "/";
    return {
      endpoint: endpoint,
      auth: auth,
      actor: parseActor(params.get("actor") || baked.actor || ""),
      registration: params.get("registration") || baked.registration || "",
      activityId: params.get("activity_id") || params.get("activityId") || course.activityId,
      fetchUrl: params.get("fetch") || "",
    };
  }

  async function prepareLrs() {
    lrs = lrsConfig();
    if (!lrs || !lrs.endpoint) return;
    if (lrs.fetchUrl) {
      var response = await fetch(lrs.fetchUrl, { credentials: "omit" });
      var payload = await response.json();
      var token = payload["auth-token"] || "";
      if (token) lrs.auth = /^Basic\s/i.test(token) ? token : "Basic " + token;
    }
  }

  async function statement(verbId, display, objectId, name, result) {
    if (!lrs || !lrs.endpoint) return;
    var key = verbId + "|" + objectId + "|" + JSON.stringify(result || {});
    if (sent[key]) return;
    sent[key] = true;
    var body = {
      actor: lrs.actor,
      verb: { id: verbId, display: { "en-US": display } },
      object: {
        id: objectId,
        definition: { name: { "en-US": name || course.title }, type: "http://adlnet.gov/expapi/activities/lesson" },
      },
    };
    if (objectId === lrs.activityId) {
      body.object.definition.type = "http://adlnet.gov/expapi/activities/course";
    }
    if (result) body.result = result;
    if (lrs.registration) {
      body.context = { registration: lrs.registration };
    }
    window.__fastlearnStatements.push(body);
    var headers = {
      "Content-Type": "application/json",
      "X-Experience-API-Version": "1.0.3",
    };
    if (lrs.auth) headers.Authorization = lrs.auth;
    try {
      await fetch(lrs.endpoint + "statements", { method: "POST", headers: headers, body: JSON.stringify(body), credentials: "omit" });
    } catch (error) {
      document.body.dataset.xapiError = "lrs-unreachable";
    }
  }

  function commitFinal() {
    var result = outcome();
    if (scormOn) {
      scorm.LMSSetValue("cmi.core.score.min", "0");
      scorm.LMSSetValue("cmi.core.score.max", "100");
      scorm.LMSSetValue("cmi.core.score.raw", String(result.score));
      scorm.LMSSetValue("cmi.core.lesson_status", result.status);
      scorm.LMSSetValue("cmi.core.exit", "");
      scorm.LMSSetValue("cmi.core.session_time", sessionTime());
      scorm.LMSCommit("");
      if (!finished) scorm.LMSFinish("");
    }
    finished = true;
    document.body.dataset.lmsStatus = result.status;
    document.body.dataset.lmsScore = String(result.score);
    var scaled = Math.round(result.score) / 100;
    statement("http://adlnet.gov/expapi/verbs/completed", "completed", lrs ? lrs.activityId : course.activityId, course.title, {
      completion: true, duration: isoDuration(),
    });
    statement(
      result.success ? "http://adlnet.gov/expapi/verbs/passed" : "http://adlnet.gov/expapi/verbs/failed",
      result.success ? "passed" : "failed",
      lrs ? lrs.activityId : course.activityId,
      course.title,
      { score: { scaled: scaled, raw: result.score, min: 0, max: 100 }, success: result.success, completion: true },
    );
    return result;
  }

  function isoDuration() {
    var seconds = Math.max(1, Math.round((Date.now() - started) / 1000));
    return "PT" + seconds + "S";
  }

  function suspend() {
    if (finished || !scormOn) return;
    scorm.LMSSetValue("cmi.core.exit", "suspend");
    persist("incomplete");
    scorm.LMSFinish("");
    scormOn = false;
  }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (key) {
      if (key === "text") node.textContent = attrs[key];
      else node.setAttribute(key, attrs[key]);
    });
    (children || []).forEach(function (child) { if (child) node.appendChild(child); });
    return node;
  }

  function render() {
    var root = document.getElementById("app");
    root.textContent = "";
    var lessons = course.lessons || [];
    if (!lessons.length) {
      lessons = [{ id: "intro", title: course.title, html: "<p>" + (course.description || "") + "</p>", questions: [] }];
    }
    if (state.lesson < 0 || state.lesson >= lessons.length) state.lesson = 0;
    var lesson = lessons[state.lesson];
    state.visited[lesson.id] = true;

    var navButtons = lessons.map(function (item, index) {
      var button = el("button", { type: "button", text: item.title });
      if (index === state.lesson) button.setAttribute("aria-current", "true");
      if (state.visited[item.id]) button.className = "done";
      button.addEventListener("click", function () {
        state.lesson = index;
        persist(finished ? outcome().status : "incomplete");
        render();
      });
      return button;
    });

    var body = el("div", { class: "lesson-body" });
    body.innerHTML = lesson.html || "<p></p>";
    var mainChildren = [el("h2", { text: lesson.title }), body];
    if (lesson.aiGenerated) mainChildren.unshift(el("p", { class: "ai-label", text: "AI-ga loodud" }));

    (lesson.questions || []).forEach(function (question) {
      var options = (question.options || []).map(function (option, index) {
        var input = el("input", { type: "radio", name: "q-" + question.id, value: String(index) });
        if (Number(state.answers[question.id]) === index) input.checked = true;
        input.addEventListener("change", function () { state.answers[question.id] = index; });
        var label = el("label", { class: "option" }, [input, el("span", { text: option })]);
        return label;
      });
      var field = el("fieldset", {}, [el("legend", { text: question.text })].concat(options));
      if (question.aiGenerated) field.appendChild(el("p", { class: "ai-label", text: "AI-ga loodud" }));
      if (state.checked[question.id]) {
        var correct = Number(state.answers[question.id]) === Number(question.correctIndex);
        field.appendChild(el("p", {
          class: "feedback " + (correct ? "good" : "bad"),
          text: (correct ? "Correct. " : "Not quite. ") + (question.explanation || ""),
        }));
      }
      mainChildren.push(field);
    });

    var check = el("button", { class: "check", type: "button", text: "Save answers" });
    check.addEventListener("click", function () {
      (lesson.questions || []).forEach(function (question) {
        if (state.answers[question.id] === undefined) return;
        state.checked[question.id] = true;
        var correct = Number(state.answers[question.id]) === Number(question.correctIndex);
        statement(
          "http://adlnet.gov/expapi/verbs/answered",
          "answered",
          course.activityId + "/questions/" + question.id,
          question.text,
          { success: correct, response: question.options[state.answers[question.id]] || "" },
        );
      });
      persist(finished ? outcome().status : "incomplete");
      render();
    });
    var finish = el("button", { class: "finish", type: "button", id: "finish-course", text: "Finish and report score" });
    finish.disabled = !ready();
    finish.addEventListener("click", function () {
      var result = commitFinal();
      render();
      var status = document.getElementById("status");
      if (status) status.textContent = "Reported " + result.status + " with score " + result.score + ".";
    });
    mainChildren.push(el("div", { class: "actions" }, lesson.questions && lesson.questions.length ? [check, finish] : [finish]));
    if (finished) {
      var result = outcome();
      mainChildren.push(el("div", { class: "status", id: "status", text: "Reported " + result.status + " with score " + result.score + "." }));
    } else {
      mainChildren.push(el("div", { class: "status", id: "status", text: ready() ? "Ready to report." : "Open every lesson and answer every question." }));
    }

    var nav = el("nav", { "aria-label": "Lessons" }, [
      el("h1", { text: course.title }),
      el("p", { text: course.description || "Text, media, navigation and tests in one package." }),
    ].concat(navButtons));
    var main = el("main", { id: "lesson", class: "lesson", tabindex: "-1" }, mainChildren);
    main.dataset.lessonId = String(lesson.id);
    root.appendChild(el("a", { class: "skip", href: "#lesson", text: "Skip to lesson" }));
    root.appendChild(el("div", { class: "shell" }, [nav, main]));
    statement("http://adlnet.gov/expapi/verbs/experienced", "experienced", course.activityId + "/lessons/" + lesson.id, lesson.title, {});
    document.title = lesson.title + " — " + course.title;
  }

  window.addEventListener("pagehide", suspend);

  prepareLrs().then(function () {
    initScorm();
    var opening = lrs && lrs.endpoint
      ? statement("http://adlnet.gov/expapi/verbs/initialized", "initialized", lrs.activityId, course.title, {})
      : Promise.resolve();
    return opening.then(render);
  });
})();
