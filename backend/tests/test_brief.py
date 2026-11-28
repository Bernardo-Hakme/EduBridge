"""Tutor session brief: timing, content rules, language and AI note."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import llm
from app.brief import _split, focus_count_for
from app.config import settings
from app.content.loader import get_content
from app.db import engine
from app.engine.adaptive import KNOWN_MASTERED, resolve_item
from app.main import app
from app.seed import DEMO_JOIN_CODE, seed_demo_data

KNOWN = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def _finished_session(client: TestClient, knows=KNOWN.__contains__, lang="en") -> str:
    cohort = client.post("/api/cohorts", json={"name": "Brief", "region": "DE"})
    student = client.post(
        f"/api/cohorts/{cohort.json()['join_code']}/students",
        json={"alias": "Brief-1", "age_band": 3, "ui_lang": lang},
    ).json()
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    question = started["first_question"]
    while True:
        item = resolve_item(get_content(), question["item_id"])
        option = (
            item.correct_option_id
            if knows(item.skill)
            else next(o.id for o in item.options if o.misconception)
        )
        reply = client.post(
            f"/api/sessions/{started['session_id']}/answers",
            json={"item_id": question["item_id"], "chosen_option_id": option},
        ).json()
        if reply["status"] == "done":
            return started["session_id"]
        question = reply["next_question"]


@pytest.mark.parametrize("minutes", range(15, 91, 5))
@pytest.mark.parametrize("gaps", range(6))
def test_blocks_add_up_to_the_session_length(minutes: int, gaps: int) -> None:
    focus = focus_count_for(minutes, gaps)
    warm, pairs, check = _split(minutes, focus)
    assert warm + sum(a + b for a, b in pairs) + check == minutes
    assert all(a > 0 and b > 0 for a, b in pairs)
    assert focus <= 3


def test_brief_follows_the_plan(client: TestClient) -> None:
    session_id = _finished_session(client)
    brief = client.get(f"/api/sessions/{session_id}/brief?minutes=30").json()
    result = client.get(f"/api/sessions/{session_id}/result").json()

    assert sum(block["minutes"] for block in brief["blocks"]) == 30
    plan_ids = [step["skill_id"] for step in result["plan"]]
    focus_ids = [ref["skill_id"] for ref in brief["focus"]]
    assert focus_ids == plan_ids[: len(focus_ids)] and focus_ids[0] == "N06"
    assert [r["skill_id"] for r in brief["later"]] == plan_ids[len(focus_ids) :]

    kinds = [block["kind"] for block in brief["blocks"]]
    assert kinds[0] == "warm_up" and kinds[-1] == "check"
    warm = brief["blocks"][0]
    states = {s["skill_id"]: s["status"] for s in result["skill_states"]}
    assert states[warm["skill_id"]] in KNOWN_MASTERED

    explain = next(b for b in brief["blocks"] if b["kind"] == "explain")
    assert explain["ai_drafted"] and explain["misconceptions"]
    assert brief["region"] == "DE" and brief["coach_note"]["source"] == "template"


def test_check_questions_are_fresh_and_answered(client: TestClient) -> None:
    session_id = _finished_session(client)
    brief = client.get(f"/api/sessions/{session_id}/brief").json()
    result = client.get(f"/api/sessions/{session_id}/result").json()
    served = {row["item_id"] for row in result["answers"]}
    assert brief["check_questions"]
    for question in brief["check_questions"]:
        assert question["item_id"] not in served
        item = resolve_item(get_content(), question["item_id"])
        correct = item.option(item.correct_option_id).text_i18n["en"]
        assert question["answer"] == correct and correct in question["options"]


def test_brief_in_german_is_labelled_machine(client: TestClient) -> None:
    session_id = _finished_session(client)
    brief = client.get(f"/api/sessions/{session_id}/brief?lang=de").json()
    assert brief["lang"] == "de" and brief["translation"] == "machine"
    assert brief["blocks"][-1]["title"] == "Abschluss-Check"


def test_brief_without_gaps_extends(client: TestClient) -> None:
    session_id = _finished_session(client, knows=lambda skill: True)
    brief = client.get(f"/api/sessions/{session_id}/brief?minutes=20").json()
    assert brief["focus"] == [] and brief["check_questions"] == []
    assert [b["kind"] for b in brief["blocks"]] == ["warm_up", "extend"]
    assert sum(b["minutes"] for b in brief["blocks"]) == 20


def test_brief_rules(client: TestClient) -> None:
    cohort = client.post("/api/cohorts", json={"name": "x"}).json()
    student = client.post(
        f"/api/cohorts/{cohort['join_code']}/students",
        json={"alias": "R", "age_band": 2, "ui_lang": "en"},
    ).json()
    started = client.post("/api/sessions", json={"student_id": student["id"]}).json()
    early = client.get(f"/api/sessions/{started['session_id']}/brief")
    assert early.status_code == 409
    for minutes in (10, 120):
        reply = client.get(
            f"/api/sessions/{started['session_id']}/brief?minutes={minutes}"
        )
        assert reply.status_code == 422


def test_simulated_sessions_are_labelled(client: TestClient) -> None:
    with Session(engine) as db:
        seed_demo_data(db)
    heatmap = client.get(f"/api/cohorts/{DEMO_JOIN_CODE}/heatmap").json()
    session_id = heatmap["students"][0]["session_id"]
    brief = client.get(f"/api/sessions/{session_id}/brief").json()
    assert brief["is_simulated"] and any("Simulated" in n for n in brief["notes"])


def test_coach_note_uses_llm_when_enabled(client: TestClient, monkeypatch) -> None:
    session_id = _finished_session(client)
    calls = []

    def fake(data, draft, system_prompt=llm.SYSTEM_PROMPT):
        calls.append((data, system_prompt))
        return "Rephrased note."

    monkeypatch.setattr(settings, "llm_enabled", True)
    monkeypatch.setattr(llm, "_request_llm", fake)
    brief = client.get(f"/api/sessions/{session_id}/brief").json()
    assert brief["coach_note"] == {"text": "Rephrased note.", "source": "llm"}
    data, prompt = calls[-1]
    assert prompt is llm.BRIEF_SYSTEM_PROMPT
    assert "Brief-1" not in str(data)  # no learner identifiers reach the LLM
