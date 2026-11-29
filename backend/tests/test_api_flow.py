"""Full diagnostic over HTTP, plus contract rules of every endpoint."""

from collections.abc import Callable, Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.content.loader import get_content
from app.content.models import ItemDef
from app.db import engine
from app.diagnostic import score
from app.engine.adaptive import resolve_item
from app.errors import ApiError
from app.main import app
from app.models import Answer, TestSession
from app.seed import DEMO_JOIN_CODE, seed_demo_data

FORBIDDEN_KEYS = {
    "correct",
    "correct_option_id",
    "is_correct",
    "misconception",
    "misconception_id",
    "misconceptions",
    "observed_misconceptions",
}


@pytest.fixture()
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def _walk(value: Any) -> Iterator[tuple[str | None, Any]]:
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key, inner
            yield from _walk(inner)
    elif isinstance(value, list):
        for inner in value:
            yield None, inner
            yield from _walk(inner)


def assert_student_safe(payload: Any) -> None:
    """No answer keys, correctness or misconception IDs anywhere in ``payload``."""
    misconception_ids = set(get_content().misconceptions)
    for key, value in _walk(payload):
        assert key not in FORBIDDEN_KEYS, f"forbidden key {key!r} in {payload}"
        if isinstance(value, str):
            assert value not in misconception_ids, f"misconception id {value!r} leaked"


def _student(client: TestClient, age_band: int = 3, ui_lang: str = "en") -> dict:
    cohort = client.post("/api/cohorts", json={"name": "Test cohort (fictional)"})
    assert cohort.status_code == 201
    code = cohort.json()["join_code"]
    student = client.post(
        f"/api/cohorts/{code}/students",
        json={"alias": "Test-01", "age_band": age_band, "ui_lang": ui_lang},
    )
    assert student.status_code == 201
    return {**student.json(), "join_code": code}


def _answer_for(question: dict, knows: Callable[[str], bool]) -> str:
    """Pick an option ID like a scripted learner (the test may peek at content)."""
    item = resolve_item(get_content(), question["item_id"])
    if knows(item.skill):
        return item.correct_option_id
    wrong = [o.id for o in item.options if o.id != item.correct_option_id]
    return wrong[0]


def _run_session(
    client: TestClient, student_id: str, knows: Callable[[str], bool]
) -> tuple[str, list[dict]]:
    started = client.post("/api/sessions", json={"student_id": student_id})
    assert started.status_code == 201
    body = started.json()
    responses = [body]
    question = body["first_question"]
    for _ in range(60):
        reply = client.post(
            f"/api/sessions/{body['session_id']}/answers",
            json={
                "item_id": question["item_id"],
                "chosen_option_id": _answer_for(question, knows),
                "response_ms": 1500,
            },
        )
        assert reply.status_code == 200, reply.json()
        responses.append(reply.json())
        if reply.json()["status"] == "done":
            return body["session_id"], responses
        question = reply.json()["next_question"]
    raise AssertionError("session did not finish")


def test_full_session_over_http(client: TestClient) -> None:
    student = _student(client)
    known = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}
    session_id, responses = _run_session(client, student["id"], known.__contains__)

    for payload in responses:
        assert_student_safe(payload)
    assert responses[-1]["next_question"] is None
    assert responses[-1]["questions_asked"] == len(responses) - 1 <= 24

    result = client.get(f"/api/sessions/{session_id}/result")
    assert result.status_code == 200
    body = result.json()
    assert [ref["skill_id"] for ref in body["root_causes"]] == ["N06"]
    assert [step["skill_id"] for step in body["plan"]] == ["N06", "F01", "F02"]
    assert body["is_simulated"] is False
    assert body["explanation"]["source"] == "template"
    assert body["plan"][0]["observed_misconceptions"]  # tutor view has them

    steps = client.get(f"/api/sessions/{session_id}/next-steps")
    assert steps.status_code == 200
    assert_student_safe(steps.json())
    assert [ref["skill_id"] for ref in steps.json()["next_steps"]] == ["N06", "F01"]

    heatmap = client.get(f"/api/cohorts/{student['join_code']}/heatmap").json()
    row = heatmap["students"][0]
    assert row["session_id"] == session_id and row["states"]["N06"] == "gap"
    assert len(heatmap["skills"]) == 23

    assert client.delete(f"/api/students/{student['id']}").status_code == 204
    gone = client.get(f"/api/sessions/{session_id}/result")
    assert gone.status_code == 404
    assert gone.json()["error"]["code"] == "session_not_found"


def test_response_time_is_stored_but_not_returned(client: TestClient) -> None:
    student = _student(client)
    session_id, responses = _run_session(client, student["id"], lambda s: True)
    with Session(engine) as db:
        answers = db.exec(select(Answer).where(Answer.session_id == session_id)).all()
    assert answers and all(answer.response_ms == 1500 for answer in answers)
    assert all("response_ms" not in str(payload) for payload in responses)


def test_options_are_ids_in_a_deterministic_server_side_order(
    client: TestClient,
) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    question = started["first_question"]
    item = resolve_item(get_content(), question["item_id"])
    shown = [option["id"] for option in question["options"]]
    assert sorted(shown) == sorted(option.id for option in item.options)
    assert all(option_id.startswith(item.id + "-o") for option_id in shown)

    answer = {"item_id": item.id, "chosen_option_id": shown[0]}
    first = client.post(f"/api/sessions/{started['session_id']}/answers", json=answer)
    again = client.post(f"/api/sessions/{started['session_id']}/answers", json=answer)
    assert first.json() == again.json()  # idempotent, same order again


def test_repeated_submission_is_idempotent(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    question = started["first_question"]
    url = f"/api/sessions/{started['session_id']}/answers"
    payload = {
        "item_id": question["item_id"],
        "chosen_option_id": question["options"][0]["id"],
    }
    first = client.post(url, json=payload)
    second = client.post(
        url,
        json={**payload, "chosen_option_id": question["options"][1]["id"]},
    )
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    with Session(engine) as db:
        answers = db.exec(
            select(Answer).where(Answer.session_id == started["session_id"])
        ).all()
    assert len(answers) == 1
    assert answers[0].chosen_option_id == question["options"][0]["id"]


def test_item_must_be_the_current_question(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    reply = client.post(
        f"/api/sessions/{started['session_id']}/answers",
        json={"item_id": "Q-N01", "chosen_option_id": "Q-N01-o0"},
    )
    assert reply.status_code == 409
    assert reply.json()["error"]["code"] == "item_mismatch"


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        ({"chosen_option_id": "nope"}, "unknown_option"),
        ({}, "invalid_answer"),
        ({"chosen_option_id": "x", "numeric_answer": "1"}, "invalid_answer"),
        ({"numeric_answer": "5"}, "invalid_answer"),  # multiple-choice item
    ],
)
def test_invalid_answers_are_rejected(
    client: TestClient, answer: dict, code: str
) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    reply = client.post(
        f"/api/sessions/{started['session_id']}/answers",
        json={"item_id": started["first_question"]["item_id"], **answer},
    )
    assert reply.status_code == 422
    assert reply.json()["error"]["code"] == code


def test_answers_after_finish_are_rejected(client: TestClient) -> None:
    student = _student(client, age_band=1)
    session_id, _ = _run_session(client, student["id"], lambda s: True)
    reply = client.post(
        f"/api/sessions/{session_id}/answers",
        json={"item_id": "Q-N01", "chosen_option_id": "Q-N01-o0"},
    )
    assert reply.status_code == 409
    assert reply.json()["error"]["code"] == "session_not_active"


def test_result_requires_finished_session(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    for path in ("result", "next-steps"):
        reply = client.get(f"/api/sessions/{started['session_id']}/{path}")
        assert reply.status_code == 409
        assert reply.json()["error"]["code"] == "session_not_finished"


def test_student_graph_view_hides_outcomes(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    question = started["first_question"]
    url = f"/api/sessions/{started['session_id']}/answers"
    answer = {
        "item_id": question["item_id"],
        "chosen_option_id": question["options"][0]["id"],
    }
    student_view = client.post(url, json=answer).json()["graph_state"]
    assert set(student_view.values()) <= {"unknown", "probing", "assessed"}
    tutor_view = client.post(url + "?view=tutor", json=answer).json()["graph_state"]
    assert set(tutor_view.values()) <= {
        "unknown",
        "probing",
        "mastered",
        "inferred_mastered",
        "gap",
        "blocked",
    }


def test_session_language_and_translation_label(client: TestClient) -> None:
    student = _student(client, ui_lang="de")
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    question = started["first_question"]
    assert question["lang"] == "de" and question["translation"] == "machine"
    english = client.post(
        "/api/sessions", json={"student_id": student["id"], "ui_lang": "en"}
    ).json()
    assert english["first_question"]["translation"] == "source"


def test_unknown_language_is_rejected(client: TestClient) -> None:
    reply = client.get("/api/skills?lang=fr")
    assert reply.status_code == 400
    assert reply.json()["error"]["code"] == "unsupported_language"
    student = client.post("/api/cohorts", json={"name": "x"}).json()["join_code"]
    reply = client.post(
        f"/api/cohorts/{student}/students",
        json={"alias": "A", "age_band": 2, "ui_lang": "fr"},
    )
    assert reply.status_code == 400


def test_accept_language_and_fallback(client: TestClient) -> None:
    german = client.get("/api/skills", headers={"Accept-Language": "fr-FR,de;q=0.7"})
    assert german.json()["lang"] == "de"
    assert german.json()["skills"][0]["name"] == "Zählen und Anzahl bis 20"
    fallback = client.get("/api/skills", headers={"Accept-Language": "fr-FR"})
    assert fallback.status_code == 200 and fallback.json()["lang"] == "en"


def test_skills_filters(client: TestClient) -> None:
    assert len(client.get("/api/skills").json()["skills"]) == 23
    all_skills = client.get("/api/skills?active=false").json()["skills"]
    assert len(all_skills) == len(get_content().skills)
    band_two = client.get("/api/skills?band=2").json()["skills"]
    assert band_two and all(skill["band"] == 2 for skill in band_two)
    inactive = next(
        s
        for s in client.get("/api/skills?active=false&lang=de").json()["skills"]
        if not s["active"]
    )
    assert inactive["name_lang"] == "en" and inactive["translation"] == "source"


def test_resources_endpoint(client: TestClient) -> None:
    reply = client.get("/api/skills/N04/resources?lang=de")
    assert reply.status_code == 200
    body = reply.json()
    assert (body["skill_id"], body["lang"], body["region"]) == ("N04", "de", None)
    assert [r["title"] for r in body["resources"]] == ["Aufgaben zur Subtraktion"]
    first = body["resources"][0]
    assert first["url"].startswith("https://de.serlo.org/")
    assert first["license"] == "CC BY-SA 4.0"
    assert not {"verified", "notes", "checked_by", "last_checked"} & set(first)
    regional = client.get("/api/skills/N04/resources?region=at&audience=learner")
    assert regional.status_code == 200 and regional.json()["region"] == "AT"
    bad = client.get("/api/skills/N04/resources?region=Deutschland")
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "invalid_region"
    missing = client.get("/api/skills/ZZZ/resources")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "skill_not_found"


def test_errors_share_one_shape(client: TestClient) -> None:
    for reply in (
        client.get("/api/does-not-exist"),
        client.post("/api/cohorts", json={}),
        client.post("/api/sessions", json={"student_id": "missing"}),
        client.get("/api/cohorts/NOPE/heatmap"),
        client.delete("/api/students/missing"),
    ):
        body = reply.json()
        assert set(body) == {"error"}
        assert set(body["error"]) == {"code", "message"}


def test_teacher_class_redirects_to_demo_heatmap(client: TestClient) -> None:
    reply = client.get("/api/teacher/class", follow_redirects=False)
    assert reply.status_code == 307
    assert reply.headers["location"] == f"/api/cohorts/{DEMO_JOIN_CODE}/heatmap"


def test_demo_heatmap_is_labelled_simulated(client: TestClient) -> None:
    with Session(engine) as db:
        seed_demo_data(db)
    heatmap = client.get(f"/api/cohorts/{DEMO_JOIN_CODE.lower()}/heatmap").json()
    assert len(heatmap["students"]) == 12
    assert all(row["is_simulated"] is True for row in heatmap["students"])
    assert all(row["alias"].startswith("Demo-") for row in heatmap["students"])


# --- Numeric answers (no static content uses them yet) -------------------------


def _numeric_item() -> ItemDef:
    return ItemDef.model_validate(
        {
            "id": "T-NUM",
            "skill": "F06",
            "type": "numeric",
            "stem_i18n": {"en": "1/2 as a decimal?"},
            "options": [
                {"id": "T-NUM-o0", "text_i18n": {"en": "0.5"}, "misconception": None},
                {
                    "id": "T-NUM-o1",
                    "text_i18n": {"en": "1.2"},
                    "misconception": "WHOLE_NUMBER_BIAS",
                },
            ],
            "correct_option_id": "T-NUM-o0",
            "difficulty": 1,
            "anchor": False,
            "band": 2,
            "language_load": "none",
            "needs_translation": False,
        }
    )


@pytest.mark.parametrize("typed", ["0,5", "0.5", " 0,50 ", "1/2"])
def test_numeric_answer_accepts_either_decimal_separator(typed: str) -> None:
    correct, misconception, option_id, normalized = score(_numeric_item(), None, typed)
    assert (correct, misconception, option_id, normalized) == (
        True,
        None,
        "T-NUM-o0",
        "1/2",
    )


def test_numeric_answer_matching_a_distractor_records_its_misconception() -> None:
    correct, misconception, option_id, _ = score(_numeric_item(), None, "1,2")
    assert (correct, misconception, option_id) == (
        False,
        "WHOLE_NUMBER_BIAS",
        "T-NUM-o1",
    )


def test_numeric_answer_without_match_and_unparseable() -> None:
    assert score(_numeric_item(), None, "7")[:3] == (False, None, None)
    with pytest.raises(ApiError) as error:
        score(_numeric_item(), None, "seven")
    assert error.value.code == "unparseable_number"


def test_cohort_region_flows_into_results(client: TestClient) -> None:
    cohort = client.post("/api/cohorts", json={"name": "Graz group", "region": "at"})
    assert cohort.status_code == 201 and cohort.json()["region"] == "AT"
    bad = client.post("/api/cohorts", json={"name": "x", "region": "AUT"})
    assert bad.status_code == 400 and bad.json()["error"]["code"] == "invalid_region"

    code = cohort.json()["join_code"]
    student = client.post(
        f"/api/cohorts/{code}/students",
        json={"alias": "Fox-3", "age_band": 1, "ui_lang": "uk"},
    ).json()
    session_id, _ = _run_session(client, student["id"], lambda s: False)
    result = client.get(f"/api/sessions/{session_id}/result?lang=de").json()
    assert result["region"] == "AT" and result["lang"] == "de"
    override = client.get(f"/api/sessions/{session_id}/result?region=CH").json()
    assert override["region"] == "CH"
    steps = client.get(f"/api/sessions/{session_id}/next-steps").json()
    assert steps["region"] == "AT" and steps["lang"] == "uk"
    assert all("resources" in step for step in steps["next_steps"])
    assert_student_safe(steps)


# --- Remembering a session in this browser (cookie) -----


def test_browser_can_resume_and_reopen_its_session(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]})
    assert "edubridge_session" in started.headers["set-cookie"]
    assert "HttpOnly" in started.headers["set-cookie"]
    session_id = started.json()["session_id"]

    current = client.get("/api/sessions/current")
    assert current.status_code == 200
    body = current.json()
    assert body["session_id"] == session_id and body["status"] == "in_progress"
    assert body["question"]["item_id"] == started.json()["first_question"]["item_id"]
    assert body["student_alias"] == "Test-01"
    assert_student_safe(body)

    # finish it (the helper starts a second session, which becomes "current")
    finished_id, _ = _run_session(client, student["id"], lambda s: True)
    again = client.get("/api/sessions/current").json()
    assert again["session_id"] == finished_id
    assert again["status"] == "finished" and again["question"] is None
    assert client.get(f"/api/sessions/{finished_id}/next-steps").status_code == 200


def test_forget_current_session(client: TestClient) -> None:
    student = _student(client)
    client.post("/api/sessions", json={"student_id": student["id"]})
    assert client.get("/api/sessions/current").status_code == 200
    assert client.delete("/api/sessions/current").status_code == 204
    gone = client.get("/api/sessions/current")
    assert gone.status_code == 404
    assert gone.json()["error"]["code"] == "no_current_session"


def test_unknown_or_expired_cookie_is_cleared(client: TestClient) -> None:
    client.cookies.set("edubridge_session", "not-a-session", path="/api")
    reply = client.get("/api/sessions/current")
    assert reply.status_code == 404
    assert 'edubridge_session=""' in reply.headers.get("set-cookie", "")

    student = _student(client)
    session_id = client.post(
        "/api/sessions", json={"student_id": student["id"]}
    ).json()["session_id"]
    with Session(engine) as db:
        row = db.get(TestSession, session_id)
        row.started_at = row.started_at - timedelta(hours=25)
        db.add(row)
        db.commit()
    assert client.get("/api/sessions/current").status_code == 404


def test_deleted_student_session_is_not_resumable(client: TestClient) -> None:
    student = _student(client)
    client.post("/api/sessions", json={"student_id": student["id"]})
    client.delete(f"/api/students/{student['id']}")
    assert client.get("/api/sessions/current").status_code == 404


def test_session_status_by_id(client: TestClient) -> None:
    student = _student(client)
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    reply = client.get(f"/api/sessions/{started['session_id']}")
    assert reply.status_code == 200 and reply.json()["questions_asked"] == 0
    assert client.get("/api/sessions/missing").status_code == 404


# --- Feedback after the diagnostic -----


def test_feedback_only_after_finish_with_learner_tips_and_tutor_review(
    client: TestClient,
) -> None:
    student = _student(client, ui_lang="de")
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    early = client.get(f"/api/sessions/{started['session_id']}/next-steps")
    assert early.status_code == 409  # nothing before the test is done

    known = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}
    session_id, responses = _run_session(client, student["id"], known.__contains__)
    for payload in responses:
        assert "tips" not in str(payload)

    steps = client.get(f"/api/sessions/{session_id}/next-steps").json()
    assert_student_safe(steps)
    tips = [tip for step in steps["next_steps"] for tip in step["tips"]]
    assert tips, "a learner with gaps gets at least one tip"
    assert all(tip["lang"] == "de" and tip["translation"] == "machine" for tip in tips)
    stems = {
        resolve_item(get_content(), item_id).stem_i18n["de"]
        for item_id in get_content().item_by_id
        if resolve_item(get_content(), item_id).stem_i18n.get("de")
    }
    assert not any(stem in tip["text"] for tip in tips for stem in stems)

    result = client.get(f"/api/sessions/{session_id}/result?lang=en").json()
    review = result["answers"]
    assert len(review) == result["questions_asked"]
    assert [row["seq"] for row in review] == list(range(1, len(review) + 1))
    wrong = [row for row in review if not row["is_correct"]]
    assert wrong
    for row in review:
        item = resolve_item(get_content(), row["item_id"])
        expected = item.option(row["chosen_option_id"]).misconception
        assert row["misconception_id"] == expected
    assert all(row["correct_text"] and row["stem"] for row in review)
    first = result["plan"][0]["observed_misconceptions"][0]
    assert first["tutor_explanation"] and first["translation"] == "machine"


def test_explanation_names_mistakes_in_the_page_language() -> None:
    """German and Ukrainian explanations use translated mistake summaries."""
    from app.content.loader import load_content
    from app.engine.planner import misconception_summary

    content = load_content()
    english = content.misconceptions["ADDS_ALL_NUMBERS"].description.rstrip(".")
    for lang in ("de", "uk"):
        summary = misconception_summary(content, "ADDS_ALL_NUMBERS", lang)
        assert summary and summary != english and not summary.endswith(".")
    assert misconception_summary(content, "ADDS_ALL_NUMBERS", "en")
