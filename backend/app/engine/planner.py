"""Recovery-plan construction stub."""

from app.schemas import PlanStep, Skill


def build_recovery_plan(
    target_skill_id: str,
    skills: list[Skill],
    mastery_pct: dict[str, int],
) -> list[PlanStep]:
    """Build the prerequisite recovery sequence up to a selected target skill.

    Args:
        target_skill_id: Skill the learner or teacher selected as the goal.
        skills: Validated skill DAG.
        mastery_pct: Mastery percentage indexed by skill ID.

    Returns:
        list[PlanStep]: Non-mastered prerequisite skills in topological order,
            including client-safe practice items for the first step.

    Raises:
        NotImplementedError: Until planning and practice selection are implemented.
        ValueError: Intended for invalid targets, mastery values, or skill graphs.
    """
    raise NotImplementedError("TODO(owner A): implement topological recovery planning")
