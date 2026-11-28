"""Mock diagnostic session endpoints for parallel frontend/backend work."""

from uuid import uuid4

from fastapi import APIRouter

from app.schemas import (
    CreateSessionRequest,
    CreateSessionResponse,
    PlanStep,
    ProfileItem,
    Question,
    QuestionType,
    SessionResultResponse,
    SkillState,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)

router = APIRouter(tags=["sessions"])


def _mock_question(question_id: str, prompt: str) -> Question:
    """Build a client-safe placeholder numeric question.

    Args:
        question_id: Stable identifier for this mock prompt.
        prompt: Text presented to the learner.

    Returns:
        Question: Mock payload with no answer key.
    """
    return Question(
        id=question_id,
        skill_id="addition",
        prompt=prompt,
        type=QuestionType.NUMERIC,
    )


@router.post("/sessions", response_model=CreateSessionResponse)
def create_session(payload: CreateSessionRequest) -> CreateSessionResponse:
    """Create a mock session and return its first question.

    Args:
        payload: Learner name from the frontend.

    Returns:
        CreateSessionResponse: A generated ID and a clearly mocked prompt.
    """
    del payload
    return CreateSessionResponse(
        session_id=str(uuid4()),
        first_question=_mock_question("mock-q1", "MOCK: What is 2 + 2?"),
    )


@router.post(
    "/sessions/{session_id}/answers",
    response_model=SubmitAnswerResponse,
)
def submit_answer(
    session_id: str,
    payload: SubmitAnswerRequest,
) -> SubmitAnswerResponse:
    """Return a fixed mock answer evaluation and graph update.

    Args:
        session_id: Session identifier supplied by the client.
        payload: Question ID and learner-provided answer.

    Returns:
        SubmitAnswerResponse: A mock result, never an answer key.
    """
    del session_id
    finished = payload.question_id == "mock-q2"
    return SubmitAnswerResponse(
        correct=True,
        finished=finished,
        next_question=(
            None if finished else _mock_question("mock-q2", "MOCK: What is 3 + 4?")
        ),
        graph_state={
            "addition": SkillState.MASTERED,
            "subtraction": SkillState.PROBING,
            "multiplication": SkillState.UNKNOWN,
            "division": SkillState.UNKNOWN,
        },
    )


@router.get(
    "/sessions/{session_id}/result",
    response_model=SessionResultResponse,
)
def get_session_result(session_id: str) -> SessionResultResponse:
    """Return a sample profile and recovery plan for API contract work.

    Args:
        session_id: Session identifier supplied by the client.

    Returns:
        SessionResultResponse: A deterministic mock result.
    """
    del session_id
    return SessionResultResponse(
        profile=[
            ProfileItem(
                skill_id="addition",
                name="Whole-number addition",
                mastery_pct=100,
            ),
            ProfileItem(
                skill_id="subtraction",
                name="Whole-number subtraction",
                mastery_pct=65,
            ),
            ProfileItem(
                skill_id="multiplication",
                name="Whole-number multiplication",
                mastery_pct=45,
            ),
            ProfileItem(
                skill_id="division",
                name="Whole-number division",
                mastery_pct=20,
            ),
        ],
        root_causes=["division"],
        explanation="MOCK: Division is the current practice priority.",
        plan=[
            PlanStep(
                step=1,
                skill_id="division",
                title="MOCK: Practice whole-number division",
                practice_items=[
                    _mock_question(
                        "mock-practice-1",
                        "MOCK: Share 12 objects into 3 groups.",
                    )
                ],
            )
        ],
    )
