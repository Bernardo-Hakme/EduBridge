"""Unit tests for skill-graph ordering and validation."""

import pytest

from app.content.loader import load_skills
from app.engine.graph import topological_order
from app.schemas import Skill


def make_skill(skill_id: str, prerequisites: list[str]) -> Skill:
    """Build a minimal skill for graph tests.

    Args:
        skill_id: Identifier for the skill.
        prerequisites: IDs of skills required first.

    Returns:
        Skill: A skill with placeholder text fields.
    """
    return Skill(
        id=skill_id,
        name=skill_id,
        description="test skill",
        domain="test",
        prerequisites=prerequisites,
    )


def test_real_skills_are_ordered_prerequisites_first() -> None:
    """The versioned skills.json graph yields the expected stable order."""
    assert topological_order(load_skills()) == [
        "addition",
        "subtraction",
        "multiplication",
        "division",
    ]


def test_order_fixes_shuffled_input() -> None:
    """Skills listed dependents-first are still returned prerequisites-first."""
    skills = [
        make_skill("c", ["b"]),
        make_skill("b", ["a"]),
        make_skill("a", []),
    ]

    assert topological_order(skills) == ["a", "b", "c"]


def test_ties_are_broken_by_input_order() -> None:
    """Two ready skills come out in the order they were given."""
    skills = [
        make_skill("root", []),
        make_skill("second", ["root"]),
        make_skill("first", ["root"]),
    ]

    assert topological_order(skills) == ["root", "second", "first"]


def test_every_prerequisite_precedes_its_dependent() -> None:
    """In a diamond graph, each skill appears after all its prerequisites."""
    skills = [
        make_skill("d", ["b", "c"]),
        make_skill("b", ["a"]),
        make_skill("c", ["a"]),
        make_skill("a", []),
    ]

    order = topological_order(skills)

    for skill in skills:
        for prerequisite in skill.prerequisites:
            assert order.index(prerequisite) < order.index(skill.id)


def test_empty_graph_returns_empty_list() -> None:
    """No skills means an empty order, not an error."""
    assert topological_order([]) == []


def test_input_list_is_not_modified() -> None:
    """Ordering must not reorder or consume the caller's list."""
    skills = [make_skill("b", ["a"]), make_skill("a", [])]

    topological_order(skills)

    assert [skill.id for skill in skills] == ["b", "a"]


def test_duplicate_ids_raise() -> None:
    """Two skills sharing an ID are invalid."""
    skills = [make_skill("a", []), make_skill("a", [])]

    with pytest.raises(ValueError, match="Duplicate"):
        topological_order(skills)


def test_unknown_prerequisite_raises() -> None:
    """A prerequisite naming a missing skill is invalid."""
    with pytest.raises(ValueError, match="unknown skill 'ghost'"):
        topological_order([make_skill("a", ["ghost"])])


def test_self_prerequisite_raises() -> None:
    """A skill that requires itself is a cycle."""
    with pytest.raises(ValueError, match="Cycle"):
        topological_order([make_skill("a", ["a"])])


def test_two_skill_cycle_raises() -> None:
    """Skills that require each other are a cycle."""
    skills = [make_skill("a", ["b"]), make_skill("b", ["a"])]

    with pytest.raises(ValueError, match="Cycle"):
        topological_order(skills)
