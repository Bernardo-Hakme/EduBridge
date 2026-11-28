"""Skill-graph traversal stubs."""

from app.schemas import Skill


def topological_order(skills: list[Skill]) -> list[str]:
    """Return skill IDs in prerequisite-before-dependent order.

    Args:
        skills: Skill definitions, possibly supplied in arbitrary file order.

    Returns:
        list[str]: A deterministic topological ordering of skill IDs.

    Raises:
        NotImplementedError: Until the graph traversal is implemented.
        ValueError: Intended for cycles, missing prerequisites, and duplicate IDs.
    """
    raise NotImplementedError("TODO(owner A): implement topological skill ordering")
