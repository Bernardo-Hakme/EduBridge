"""The scripted traffic replayed against every backend version.

Each request has a stable label. The scenario only depends on response
contents and the (framework-independent) content files, so the same script
drives the original FastAPI app and the Django rewrite.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Any

from app.content.loader import get_content
from app.engine.adaptive import resolve_item
from tests.parity.harness import Recorder, SeedFn

GAP_LEARNER = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}


def _answer(question: dict[str, Any], knows: Callable[[str], bool]) -> dict[str, Any]:
    """Answer like a scripted learner (peeking at content is allowed here)."""
    item = resolve_item(get_content(), question["item_id"])
    if knows(item.skill):
        option = item.option(item.correct_option_id)
    else:
        option = next(o for o in item.options if o.id != item.correct_option_id)
    if question["type"] == "numeric":
        return {"numeric_answer": option.text_i18n["en"]}
    return {"chosen_option_id": option.id}


def _run_diagnostic(
    r: Recorder,
    name: str,
    student_id: str,
    knows: Callable[[str], bool],
    *,
    start_query: str = "",
    start_body: dict[str, Any] | None = None,
    start_headers: dict[str, str] | None = None,
    resend_previous: bool = False,
) -> str:
    started = r(
        f"{name}:start",
        "POST",
        f"/api/sessions{start_query}",
        json_body={"student_id": student_id, **(start_body or {})},
        headers=start_headers,
    )
    assert started.status_code == 201, started.text
    body = started.json()
    session_id = body["session_id"]
    question = body["first_question"]
    previous: dict[str, Any] | None = None
    for step in range(60):
        view = "?view=tutor" if step % 2 else ""
        payload = {"item_id": question["item_id"], **_answer(question, knows)}
        if step % 3 == 0:
            payload["response_ms"] = 1500 + step
        reply = r(
            f"{name}:answer{step}",
            "POST",
            f"/api/sessions/{session_id}/answers{view}",
            json_body=payload,
        )
        assert reply.status_code == 200, reply.text
        if resend_previous and step == 2 and previous is not None:
            r(
                f"{name}:resend",
                "POST",
                f"/api/sessions/{session_id}/answers",
                json_body=previous,
            )
        previous = payload
        if reply.json()["status"] == "done":
            return session_id
        question = reply.json()["next_question"]
    raise AssertionError("diagnostic did not finish")


def infrastructure(r: Recorder) -> None:
    r("health", "GET", "/api/health")
    r("health-head", "HEAD", "/api/health")
    r("health-slash", "GET", "/api/health/")
    r("health-slash-query", "GET", "/api/health/?x=1")
    r("health-post", "POST", "/api/health")
    r("unknown-api", "GET", "/api/does-not-exist")
    r("api-root", "GET", "/api")
    r("api-root-slash", "GET", "/api/")
    r("current-put", "PUT", "/api/sessions/current")
    r("session-delete-by-id", "DELETE", "/api/sessions/abc")
    r("cohorts-get", "GET", "/api/cohorts")
    r("cohorts-slash-post", "POST", "/api/cohorts/", json_body={"name": "x"})
    r("openapi", "GET", "/openapi.json")
    r("docs", "GET", "/docs")
    r("redoc", "GET", "/redoc")
    r("docs-oauth", "GET", "/docs/oauth2-redirect")
    r("docs-slash", "GET", "/docs/")
    r("docs-post", "POST", "/docs")
    r("openapi-head", "HEAD", "/openapi.json")
    r("openapi-put", "PUT", "/openapi.json")
    r("oauth-delete", "DELETE", "/docs/oauth2-redirect")
    r("redoc-slash", "GET", "/redoc/")
    r("root-post", "POST", "/")
    r("teacher-class-head", "HEAD", "/api/teacher/class")
    r("resources-slash", "GET", "/api/skills/N01/resources/")
    r("session-slash", "GET", "/api/sessions/abc/")
    r("students-slash-delete", "DELETE", "/api/students/abc/")
    r("double-slash", "GET", "/api/health//")
    r("encoded-path", "GET", "/api/skills/N%2001/resources")
    r("options", "OPTIONS", "/api/health")


def spa(r: Recorder) -> None:
    r("spa-root", "GET", "/")
    r("spa-root-head", "HEAD", "/")
    r("spa-index", "GET", "/index.html")
    r("spa-route", "GET", "/teacher")
    r("spa-deep-route", "GET", "/result/abc?lang=de")
    r("spa-post", "POST", "/teacher")
    r("spa-asset", "GET", "/assets/app.js")
    r("spa-asset-head", "HEAD", "/assets/app.js")
    r("spa-css", "GET", "/assets/app.css")
    r("spa-svg", "GET", "/favicon.svg")
    r("spa-missing-asset", "GET", "/assets/missing.js")
    r("spa-assets-dir", "GET", "/assets")
    r("spa-assets-dir-slash", "GET", "/assets/")
    asset = r.exchanges[-7]
    etag = dict(asset["headers"]).get("etag", '"none"')
    modified = dict(asset["headers"]).get("last-modified", "")
    r("spa-etag", "GET", "/assets/app.js", headers={"If-None-Match": etag})
    r("spa-etag-weak", "GET", "/assets/app.js", headers={"If-None-Match": f"W/{etag}"})
    r("spa-etag-other", "GET", "/assets/app.js", headers={"If-None-Match": '"x"'})
    r("spa-ims", "GET", "/assets/app.js", headers={"If-Modified-Since": modified})
    r(
        "spa-ims-old",
        "GET",
        "/assets/app.js",
        headers={"If-Modified-Since": "Mon, 01 Jan 2001 00:00:00 GMT"},
    )
    r("spa-range", "GET", "/assets/app.js", headers={"Range": "bytes=0-9"})
    r("spa-range-open", "GET", "/assets/app.js", headers={"Range": "bytes=150-"})
    r("spa-range-suffix", "GET", "/assets/app.js", headers={"Range": "bytes=-5"})
    r("spa-range-416", "GET", "/assets/app.js", headers={"Range": "bytes=9999-"})
    r("spa-range-bad", "GET", "/assets/app.js", headers={"Range": "lines=1-2"})
    r(
        "spa-if-range-stale",
        "GET",
        "/assets/app.js",
        headers={"Range": "bytes=0-3", "If-Range": '"stale"'},
    )
    r(
        "spa-if-range-ok",
        "GET",
        "/assets/app.js",
        headers={"Range": "bytes=0-3", "If-Range": etag},
    )
    r("spa-api-prefix-lookalike", "GET", "/apiary")
    r("spa-api-nested", "GET", "/api/x/y")


def skills(r: Recorder) -> None:
    r("skills", "GET", "/api/skills")
    r("skills-de", "GET", "/api/skills?lang=de")
    r("skills-uk", "GET", "/api/skills?lang=uk")
    r("skills-region-tag", "GET", "/api/skills?lang=DE-at")
    r("skills-underscore", "GET", "/api/skills?lang=uk_UA")
    r("skills-fr", "GET", "/api/skills?lang=fr")
    r("skills-empty-lang", "GET", "/api/skills?lang=")
    r(
        "skills-al-de",
        "GET",
        "/api/skills",
        headers={"Accept-Language": "fr-FR,de;q=0.7"},
    )
    r("skills-al-fr", "GET", "/api/skills", headers={"Accept-Language": "fr-FR"})
    r(
        "skills-al-q",
        "GET",
        "/api/skills",
        headers={"Accept-Language": "uk;q=0.5, de;q=0.9, en;q=0"},
    )
    r("skills-al-bad-q", "GET", "/api/skills", headers={"Accept-Language": "de;q=x,uk"})
    r(
        "skills-lang-beats-al",
        "GET",
        "/api/skills?lang=en",
        headers={"Accept-Language": "de"},
    )
    r("skills-band", "GET", "/api/skills?band=2")
    r("skills-band-9", "GET", "/api/skills?band=9")
    r("skills-band-0", "GET", "/api/skills?band=0")
    r("skills-band-x", "GET", "/api/skills?band=x")
    r("skills-band-float", "GET", "/api/skills?band=2.0")
    r("skills-inactive", "GET", "/api/skills?active=false")
    r("skills-active-no", "GET", "/api/skills?active=no")
    r("skills-active-1", "GET", "/api/skills?active=1")
    r("skills-active-bad", "GET", "/api/skills?active=maybe")
    r("skills-combo", "GET", "/api/skills?band=2&active=false&lang=de")
    r("skills-repeat", "GET", "/api/skills?band=2&band=3")
    r("skills-multi-error", "GET", "/api/skills?band=x&active=maybe")
    r("resources", "GET", "/api/skills/N01/resources")
    r("resources-de", "GET", "/api/skills/N01/resources?region=DE")
    r("resources-lower", "GET", "/api/skills/N01/resources?region=de&lang=de")
    r("resources-bad-region", "GET", "/api/skills/N01/resources?region=XYZ")
    r("resources-num-region", "GET", "/api/skills/N01/resources?region=D1")
    r("resources-empty-region", "GET", "/api/skills/N01/resources?region=")
    r("resources-tutor", "GET", "/api/skills/N06/resources?audience=tutor")
    r(
        "resources-learner-uk",
        "GET",
        "/api/skills/F01/resources?audience=learner&lang=uk&region=UA",
    )
    r("resources-bad-audience", "GET", "/api/skills/N01/resources?audience=parent")
    r("resources-unknown", "GET", "/api/skills/NOPE/resources")
    r("resources-unknown-badlang", "GET", "/api/skills/NOPE/resources?lang=xx")
    r("resources-inactive", "GET", "/api/skills/G01/resources")


def cohorts(r: Recorder) -> dict[str, Any]:
    created = r(
        "cohort-create",
        "POST",
        "/api/cohorts",
        json_body={"name": "Parity cohort (fictional)", "region": "de"},
    )
    code = created.json()["join_code"]
    r("cohort-create-strip", "POST", "/api/cohorts", json_body={"name": "  Spaces  "})
    r(
        "cohort-create-null-region",
        "POST",
        "/api/cohorts",
        json_body={"name": "N", "region": None},
    )
    r(
        "cohort-create-empty-region",
        "POST",
        "/api/cohorts",
        json_body={"name": "E", "region": " "},
    )
    r("cohort-empty-object", "POST", "/api/cohorts", json_body={})
    r("cohort-empty-name", "POST", "/api/cohorts", json_body={"name": ""})
    r("cohort-blank-name", "POST", "/api/cohorts", json_body={"name": "   "})
    r("cohort-long-name", "POST", "/api/cohorts", json_body={"name": "x" * 121})
    r("cohort-max-name", "POST", "/api/cohorts", json_body={"name": "y" * 120})
    r(
        "cohort-long-region",
        "POST",
        "/api/cohorts",
        json_body={"name": "A", "region": "DEU"},
    )
    r(
        "cohort-bad-region",
        "POST",
        "/api/cohorts",
        json_body={"name": "A", "region": "1"},
    )
    r("cohort-int-name", "POST", "/api/cohorts", json_body={"name": 5})
    r("cohort-extra-field", "POST", "/api/cohorts", json_body={"name": "X", "extra": 1})
    r("cohort-list-body", "POST", "/api/cohorts", json_body=[1, 2])
    r("cohort-string-body", "POST", "/api/cohorts", json_body="name")
    r(
        "cohort-null-body",
        "POST",
        "/api/cohorts",
        content="null",
        headers={"Content-Type": "application/json"},
    )
    r(
        "cohort-invalid-json",
        "POST",
        "/api/cohorts",
        content='{"name": ',
        headers={"Content-Type": "application/json"},
    )
    r("cohort-no-body", "POST", "/api/cohorts")
    r(
        "cohort-empty-json-body",
        "POST",
        "/api/cohorts",
        content="",
        headers={"Content-Type": "application/json"},
    )
    r(
        "cohort-text-plain",
        "POST",
        "/api/cohorts",
        content='{"name": "Plain"}',
        headers={"Content-Type": "text/plain"},
    )
    r(
        "cohort-no-content-type",
        "POST",
        "/api/cohorts",
        content='{"name": "Untyped"}',
    )
    r(
        "cohort-json-charset",
        "POST",
        "/api/cohorts",
        content='{"name": "Charset"}',
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    r(
        "cohort-vendor-json",
        "POST",
        "/api/cohorts",
        content='{"name": "Vendor"}',
        headers={"Content-Type": "application/vnd.api+json"},
    )
    r(
        "cohort-form",
        "POST",
        "/api/cohorts",
        content="name=Form",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    def student(label: str, body: Any, code_: str = code) -> Any:
        return r(label, "POST", f"/api/cohorts/{code_}/students", json_body=body)

    a = student("student-a", {"alias": "Test-01", "age_band": 3, "ui_lang": "en"})
    b = student(
        "student-b",
        {"alias": " Test-02 ", "age_band": 1, "ui_lang": "de"},
        code.lower(),
    )
    c = student("student-c", {"alias": "Test-03", "age_band": 5, "ui_lang": "uk-UA"})
    d = student("student-d", {"alias": "Test-04", "age_band": "2", "ui_lang": "EN"})
    student("student-blank-alias", {"alias": "   ", "age_band": 3, "ui_lang": "en"})
    student("student-long-alias", {"alias": "a" * 41, "age_band": 3, "ui_lang": "en"})
    student("student-band-0", {"alias": "X", "age_band": 0, "ui_lang": "en"})
    student("student-band-6", {"alias": "X", "age_band": 6, "ui_lang": "en"})
    student("student-band-float", {"alias": "X", "age_band": 2.5, "ui_lang": "en"})
    student("student-band-bool", {"alias": "X", "age_band": True, "ui_lang": "en"})
    student("student-lang-fr", {"alias": "X", "age_band": 3, "ui_lang": "fr"})
    student("student-lang-short", {"alias": "X", "age_band": 3, "ui_lang": "e"})
    student("student-missing", {"alias": "X"})
    student(
        "student-unknown-cohort",
        {"alias": "X", "age_band": 3, "ui_lang": "en"},
        "NOPE99",
    )
    student("student-unknown-cohort-invalid", {"alias": ""}, "NOPE99")

    r("heatmap-empty", "GET", f"/api/cohorts/{code}/heatmap")
    r("heatmap-lower", "GET", f"/api/cohorts/{code.lower()}/heatmap?lang=de")
    r("heatmap-unknown", "GET", "/api/cohorts/NOPE99/heatmap")
    r("heatmap-badlang", "GET", "/api/cohorts/NOPE99/heatmap?lang=fr")
    return {
        "code": code,
        "a": a.json()["id"],
        "b": b.json()["id"],
        "c": c.json()["id"],
        "d": d.json()["id"],
    }


def demo(r: Recorder, seed: SeedFn) -> None:
    seed()
    seed()  # idempotent
    r("demo-heatmap", "GET", "/api/cohorts/DEMO/heatmap")
    r("demo-heatmap-uk", "GET", "/api/cohorts/demo/heatmap?lang=uk")
    r("teacher-class", "GET", "/api/teacher/class")
    r("teacher-class-query", "GET", "/api/teacher/class?lang=de")
    r("teacher-class-post", "POST", "/api/teacher/class")


def sessions(r: Recorder, ids: dict[str, Any]) -> None:
    a = ids["a"]
    r("session-empty", "POST", "/api/sessions", json_body={})
    r(
        "session-unknown-student",
        "POST",
        "/api/sessions",
        json_body={"student_id": "missing"},
    )
    r(
        "session-bad-lang",
        "POST",
        "/api/sessions",
        json_body={"student_id": a, "ui_lang": "fr"},
    )
    r(
        "session-bad-view",
        "POST",
        "/api/sessions?view=admin",
        json_body={"student_id": a},
    )
    r(
        "session-bad-query-lang",
        "POST",
        "/api/sessions?lang=xx",
        json_body={"student_id": a},
    )
    r("current-none", "GET", "/api/sessions/current")

    started = r(
        "a:first-start", "POST", "/api/sessions?view=tutor", json_body={"student_id": a}
    ).json()
    first = started["session_id"]
    item = started["first_question"]["item_id"]
    r("a:current", "GET", "/api/sessions/current")
    r("a:current-tutor", "GET", "/api/sessions/current?view=tutor")
    r("a:current-bad-view", "GET", "/api/sessions/current?view=x")
    r("a:status", "GET", f"/api/sessions/{first}")
    r("a:status-tutor", "GET", f"/api/sessions/{first}?view=tutor")
    for path in ("result", "next-steps", "brief"):
        r(f"a:early-{path}", "GET", f"/api/sessions/{first}/{path}")
    answers = f"/api/sessions/{first}/answers"
    r(
        "a:mismatch",
        "POST",
        answers,
        json_body={"item_id": "Q-N01", "chosen_option_id": "x"},
    )
    r(
        "a:unknown-option",
        "POST",
        answers,
        json_body={"item_id": item, "chosen_option_id": "nope"},
    )
    r("a:no-answer", "POST", answers, json_body={"item_id": item})
    r(
        "a:both-answers",
        "POST",
        answers,
        json_body={"item_id": item, "chosen_option_id": "x", "numeric_answer": "1"},
    )
    r(
        "a:numeric-on-mc",
        "POST",
        answers,
        json_body={"item_id": item, "numeric_answer": 5},
    )
    r(
        "a:numeric-bool",
        "POST",
        answers,
        json_body={"item_id": item, "numeric_answer": True},
    )
    r(
        "a:negative-ms",
        "POST",
        answers,
        json_body={"item_id": item, "chosen_option_id": "x", "response_ms": -1},
    )
    r(
        "a:huge-ms",
        "POST",
        answers,
        json_body={"item_id": item, "chosen_option_id": "x", "response_ms": 3_600_001},
    )
    r("a:missing-item", "POST", answers, json_body={"chosen_option_id": "x"})
    r(
        "a:invalid-json",
        "POST",
        answers,
        content="{",
        headers={"Content-Type": "application/json"},
    )
    r("a:bad-view", "POST", f"{answers}?view=x", json_body={"item_id": item})

    gap = _run_diagnostic(r, "a", a, GAP_LEARNER.__contains__, resend_previous=True)
    r(
        "a:after-finish",
        "POST",
        f"/api/sessions/{gap}/answers",
        json_body={"item_id": "Q-ZZZ", "chosen_option_id": "x"},
    )
    r("a:current-finished", "GET", "/api/sessions/current")
    r("a:status-finished", "GET", f"/api/sessions/{gap}?view=tutor")
    r("a:result", "GET", f"/api/sessions/{gap}/result")
    r("a:result-de", "GET", f"/api/sessions/{gap}/result?lang=de")
    r("a:result-region", "GET", f"/api/sessions/{gap}/result?region=ch")
    r("a:result-bad-region", "GET", f"/api/sessions/{gap}/result?region=XX1")
    r(
        "a:result-al",
        "GET",
        f"/api/sessions/{gap}/result",
        headers={"Accept-Language": "uk"},
    )
    r("a:next-steps", "GET", f"/api/sessions/{gap}/next-steps")
    r("a:next-steps-uk", "GET", f"/api/sessions/{gap}/next-steps?lang=uk&region=UA")
    r("a:brief", "GET", f"/api/sessions/{gap}/brief")
    r("a:brief-15", "GET", f"/api/sessions/{gap}/brief?minutes=15")
    r("a:brief-90", "GET", f"/api/sessions/{gap}/brief?minutes=90")
    r("a:brief-10", "GET", f"/api/sessions/{gap}/brief?minutes=10")
    r("a:brief-91", "GET", f"/api/sessions/{gap}/brief?minutes=91")
    r("a:brief-abc", "GET", f"/api/sessions/{gap}/brief?minutes=abc")
    r("a:brief-de-at", "GET", f"/api/sessions/{gap}/brief?lang=de&region=AT&minutes=45")
    r("a:first-status", "GET", f"/api/sessions/{first}")
    r("a:old-result", "GET", f"/api/sessions/{first}/result")

    good = _run_diagnostic(
        r,
        "b",
        ids["b"],
        lambda skill: True,
        start_headers={"Accept-Language": "uk,de;q=0.8"},
    )
    r("b:result", "GET", f"/api/sessions/{good}/result")
    r("b:next-steps", "GET", f"/api/sessions/{good}/next-steps")
    r("b:brief", "GET", f"/api/sessions/{good}/brief?minutes=30")

    weak = _run_diagnostic(
        r,
        "c",
        ids["c"],
        lambda skill: False,
        start_query="?lang=en",
        start_body={"ui_lang": "de"},
    )
    r("c:result", "GET", f"/api/sessions/{weak}/result")
    r("c:next-steps", "GET", f"/api/sessions/{weak}/next-steps?lang=en")
    r("c:brief", "GET", f"/api/sessions/{weak}/brief?minutes=60&region=ua")

    mixed = _run_diagnostic(
        r, "d", ids["d"], lambda skill: skill < "N05", start_query="?lang=de"
    )
    r("d:result", "GET", f"/api/sessions/{mixed}/result?lang=uk")
    r("d:brief", "GET", f"/api/sessions/{mixed}/brief?minutes=20")
    r("heatmap-after", "GET", f"/api/cohorts/{ids['code']}/heatmap")
    r(
        "heatmap-after-de",
        "GET",
        f"/api/cohorts/{ids['code']}/heatmap",
        headers={"Accept-Language": "de"},
    )

    # Remembering a session in this browser.
    r("forget", "DELETE", "/api/sessions/current")
    r("forget-again", "DELETE", "/api/sessions/current")
    r("current-after-forget", "GET", "/api/sessions/current")
    r.client.cookies.set("edubridge_session", "not-a-session", path="/api")
    r("current-bogus", "GET", "/api/sessions/current")
    r.client.cookies.clear()  # the bogus cookie has no domain; drop it
    resumed = r(
        "d:restart", "POST", "/api/sessions", json_body={"student_id": ids["d"]}
    )
    r("d:current", "GET", "/api/sessions/current")
    r.clock.offset += timedelta(hours=23)
    r("d:current-23h", "GET", "/api/sessions/current")
    r.clock.offset += timedelta(hours=2)
    r("d:current-expired", "GET", "/api/sessions/current")
    r("d:status-expired", "GET", f"/api/sessions/{resumed.json()['session_id']}")

    # Deleting a learner removes everything.
    r("delete-a", "DELETE", f"/api/students/{a}")
    r("delete-a-again", "DELETE", f"/api/students/{a}")
    r("a:gone-result", "GET", f"/api/sessions/{gap}/result")
    r("a:gone-status", "GET", f"/api/sessions/{gap}")
    r(
        "a:gone-answer",
        "POST",
        f"/api/sessions/{gap}/answers",
        json_body={"item_id": "Q-N01"},
    )
    r("d:start-again", "POST", "/api/sessions", json_body={"student_id": ids["d"]})
    r("delete-d", "DELETE", f"/api/students/{ids['d']}")
    r("d:current-deleted", "GET", "/api/sessions/current")
    r("delete-unknown", "DELETE", "/api/students/missing")
    r("student-get", "GET", f"/api/students/{ids['b']}")
    r("heatmap-final", "GET", f"/api/cohorts/{ids['code']}/heatmap")


def run(r: Recorder, seed: SeedFn, *, with_dist: bool) -> None:
    """Run the whole scenario. ``with_dist`` adds the built-frontend requests."""
    infrastructure(r)
    if with_dist:
        spa(r)
    else:
        r("root-message", "GET", "/")
        r("root-message-head", "HEAD", "/")
        r("root-other", "GET", "/teacher")
    skills(r)
    ids = cohorts(r)
    demo(r, seed)
    sessions(r, ids)
