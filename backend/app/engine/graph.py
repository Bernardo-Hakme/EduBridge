"""Skill-graph traversal: validation and prerequisite-first ordering."""

from app.schemas import Skill


def topological_order(skills: list[Skill]) -> list[str]:
    """Return skill IDs in prerequisite-before-dependent order.

    Ties are broken by the order skills appear in the input list, so the
    result is the same every time for the same input.

    Args:
        skills: Skill definitions, possibly supplied in arbitrary file order.

    Returns:
        list[str]: A deterministic topological ordering of skill IDs.

    Raises:
        ValueError: On duplicate IDs, prerequisites naming unknown skills,
            or cycles (including a skill that requires itself).
    """
    # 1. Duplicate check: collect the IDs in file order and compare the
    #    number of unique IDs with the total number of skills.
    all_ids = [skill.id for skill in skills]
    if len(set(all_ids)) != len(all_ids):
        duplicates = sorted({sid for sid in all_ids if all_ids.count(sid) > 1})
        raise ValueError(f"Duplicate skill IDs: {duplicates}")

    # 2. Missing-prerequisite check: every prerequisite must be a known ID.
    known_ids = set(all_ids)
    for skill in skills:
        for prerequisite in skill.prerequisites:
            if prerequisite not in known_ids:
                raise ValueError(
                    f"Skill {skill.id!r} requires unknown skill {prerequisite!r}"
                )

    # 3. Build the ordering. "placed" holds IDs already added to the result.
    ordered: list[str] = []
    placed: set[str] = set()
    remaining = list(skills)  # skills not yet placed, still in file order

    while remaining:
        # Find the FIRST remaining skill (file order = tie-break) whose
        # prerequisites have all been placed already.
        next_skill = next(
            (
                skill
                for skill in remaining
                if all(prereq in placed for prereq in skill.prerequisites)
            ),
            None,
        )

        # Nothing is ready but skills remain: they wait on each other forever.
        if next_skill is None:
            stuck = [skill.id for skill in remaining]
            raise ValueError(f"Cycle detected among skills: {stuck}")

        ordered.append(next_skill.id)
        placed.add(next_skill.id)
        remaining.remove(next_skill)

    return ordered
