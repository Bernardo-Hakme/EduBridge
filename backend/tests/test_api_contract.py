"""Contract smoke tests for the mock API routes."""

from fastapi.testclient import TestClient

from app.main import app


def test_skills_returns_active_graph() -> None:
    """Skills endpoint exposes the 23 active MVP skills and the content version."""
    with TestClient(app) as client:
        response = client.get("/api/skills")

    assert response.status_code == 200
    body = response.json()
    assert body["content_version"].startswith("0.2.0+")
    assert len(body["skills"]) == 23
    assert body["skills"][0]["id"] == "N01"
    assert all(skill["active"] for skill in body["skills"])


def test_session_contract_never_returns_answer_key() -> None:
    """Session question and answer responses match the client-safe contract."""
    with TestClient(app) as client:
        created = client.post("/api/sessions", json={"student_name": "Demo learner"})
        session_id = created.json()["session_id"]
        question = created.json()["first_question"]
        first_answer = client.post(
            f"/api/sessions/{session_id}/answers",
            json={"question_id": question["id"], "answer": 4},
        )
        second_answer = client.post(
            f"/api/sessions/{session_id}/answers",
            json={"question_id": "mock-q2", "answer": 7},
        )

    assert created.status_code == 200
    assert question["prompt"].startswith("MOCK:")
    assert "answer" not in question
    assert first_answer.status_code == 200
    assert first_answer.json()["next_question"]["id"] == "mock-q2"
    assert "answer" not in first_answer.json()["next_question"]
    assert second_answer.status_code == 200
    assert second_answer.json()["finished"] is True
    assert second_answer.json()["next_question"] is None


def test_teacher_and_result_routes_match_contract() -> None:
    """Teacher and result mocks provide frontend-ready response shapes."""
    with TestClient(app) as client:
        teacher = client.get("/api/teacher/class")
        result = client.get("/api/sessions/demo-session/result")

    assert teacher.status_code == 200
    assert teacher.json()["students"][0]["top_gap"] == "division"
    assert result.status_code == 200
    assert result.json()["plan"][0]["practice_items"][0]["type"] == "numeric"
