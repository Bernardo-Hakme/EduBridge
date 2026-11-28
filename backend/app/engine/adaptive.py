"""Adaptive diagnostic-engine stubs."""

from app.schemas import Question, Skill, SkillState


def choose_next_skill(
    skills: list[Skill],
    graph_state: dict[str, SkillState],
) -> str | None:
    """Choose the next skill to probe using the adaptive diagnostic rules.

    Args:
        skills: Validated skill DAG.
        graph_state: Current state for each skill.

    Returns:
        str | None: Next skill ID, or ``None`` when the diagnostic is complete.

    Raises:
        NotImplementedError: Until adaptive probe selection is implemented.
        ValueError: Intended for invalid graphs or state maps.
    """
    raise NotImplementedError("TODO(owner A): implement adaptive skill selection")


def infer_mastery(
    skill_id: str,
    correct: bool,
    skills: list[Skill],
    graph_state: dict[str, SkillState],
) -> dict[str, SkillState]:
    """Update inferred mastery and probing states after one scored response.

    Args:
        skill_id: Skill tested by the submitted question.
        correct: Server-side correctness result.
        skills: Validated skill DAG.
        graph_state: Existing state for each skill.

    Returns:
        dict[str, SkillState]: Updated state map without exposing answer values.

    Raises:
        NotImplementedError: Until prerequisite inference is implemented.
        ValueError: Intended for unknown skills or inconsistent state maps.
    """
    raise NotImplementedError("TODO(owner A): implement mastery inference")


def build_question(skill_id: str, question_id: str) -> Question:
    """Build a parametrized question for a skill using its registered template.

    Args:
        skill_id: Skill for which a question is requested.
        question_id: Unique identifier assigned to the generated prompt.

    Returns:
        Question: Client-safe prompt; answer key must remain server-side.

    Raises:
        NotImplementedError: Until question-template selection is implemented.
        KeyError: Intended when a skill has no registered generator.
    """
    raise NotImplementedError("TODO(owner A): connect skill to question templates")
