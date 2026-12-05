# SCORM 1.2 and xAPI test protocol

One course export is a single ZIP. It contains the course text, bundled media, lesson navigation and tests. The player does not request `fastlearn.school`.

| Package | Route | What identifies it |
|---|---|---|
| SCORM 1.2 | `/app/course/{id}/export/scorm12` | `imsmanifest.xml`, ADL schema, `schemaversion` 1.2, `adlcp:scormtype="sco"` |
| xAPI / cmi5 | `/app/course/{id}/export/xapi` | `tincan.xml` and `cmi5.xml`, plus `imsmanifest.xml` so Moodle’s SCORM activity can record a grade |
| Offline web | `/app/course/{id}/export/web` | `index.html` opens without an LMS |

Teachers download these from the course page. AI-authored questions inside the package are labelled **AI-ga loodud**.

## Player behaviour

On finish the player calls, in order:

1. `LMSInitialize("")`
2. `LMSSetValue("cmi.core.score.min"|"max"|"raw")`
3. `LMSSetValue("cmi.core.lesson_status", "passed"|"failed"|"completed")`
4. `LMSCommit("")`
5. `LMSFinish("")`

Closing the window before finish sets `cmi.core.exit` to `suspend`, writes `cmi.core.lesson_location` and `cmi.suspend_data`, and the next launch restores the lesson.

The xAPI package posts `initialized`, `experienced`, `answered`, `completed`, and `passed` or `failed` to the LRS endpoint from the launch query string or from `XAPI_LRS_ENDPOINT`. Statements include the actor, verb and activity id.

## Automated evidence in this repository

`tests/test_package_export.py` builds both ZIPs, checks the manifests, runs the player in Chrome against a SCORM 1.2 API, reloads to prove resume, finishes the course, and checks `passed` with score `100`. The xAPI run posts to a local statement store and checks the verbs `experienced`, `answered`, `passed` and `completed`.

## Moodle 4.5 result (5 December 2026)

A clean Moodle was installed for this check. It is not the production site.

| Component | Version |
|---|---|
| Moodle | 4.5.4 (Build 20250414) |
| Database | MariaDB 11.4.14 |
| PHP | 8.2.36 |
| Browser | Chrome, driven by Playwright |

Both ZIPs were imported as SCORM activities. The learner opened the SCORM 1.2 package, answered the question, moved to the second lesson, left the activity, and reopened it. Moodle restored lesson 2. Finishing reported **passed** with score **100**. The grader report shows **100.00** for FastLearn SCORM 1.2 and **100.00** for FastLearn xAPI. `mdl_scorm_scoes_value` stores `cmi.core.lesson_status=passed` and `cmi.core.score.raw=100` for both activities.

The xAPI package also includes `imsmanifest.xml`, which is what Moodle’s SCORM activity grades. With `XAPI_LRS_ENDPOINT` baked in at export, the same attempt posted statements to a local LRS. The `passed` statement records actor `mailto:learner@example.com`, verb `http://adlnet.gov/expapi/verbs/passed`, object `urn:fastlearn:course:sample-course`, and score raw 100. This LRS is a test endpoint, not Learning Locker or SCORM Cloud.

## Conformance

`package_export.validate_scorm12` rejects a ZIP that is missing the ADL SCORM 1.2 metadata, a SCO resource, a mastery score, or a referenced file. That check passed for the packages imported above. It is not the ADL SCORM Cloud test suite. Run the same ZIP through SCORM Cloud before answering the tender row as live. This feature is not live on fastlearn.school until it is deployed and the public documentation URL exists.
