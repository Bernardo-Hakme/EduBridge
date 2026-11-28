"""Question generator registry shared by engine wiring and examples."""

from collections.abc import Callable
from typing import Any

from app.content.models import ItemDef

QuestionGenerator = Callable[..., dict[str, Any]]
GENERATORS: dict[str, QuestionGenerator] = {}


def register_generator(skill_id: str, generator: QuestionGenerator) -> None:
    """Register a question generator for a skill.

    Args:
        skill_id: Skill identifier used by the content graph.
        generator: Callable returning a server-side question payload.

    Returns:
        None.

    Raises:
        ValueError: If the skill ID is empty or already registered.
    """
    if not skill_id or skill_id in GENERATORS:
        raise ValueError(f"Invalid or duplicate question generator: {skill_id!r}")
    GENERATORS[skill_id] = generator


def get_generator(skill_id: str) -> QuestionGenerator:
    """Look up a registered question generator by skill.

    Args:
        skill_id: Skill identifier to resolve.

    Returns:
        QuestionGenerator: Registered callable for the requested skill.

    Raises:
        KeyError: If no generator is registered for the skill.
    """
    return GENERATORS[skill_id]


def item_factories() -> dict[str, Callable[[int], ItemDef]]:
    """Return ``seed -> ItemDef`` factories for the content loader.

    TODO(phase 3): build these from the registered generators. None of the
    registered generators produce items for the current skill IDs yet.
    """
    return {}
