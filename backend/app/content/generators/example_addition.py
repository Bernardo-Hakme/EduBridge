"""Single-digit addition example demonstrating the question registry pattern."""

from random import randint
from typing import Any

from app.content.registry import register_generator


def generate_example_addition() -> dict[str, Any]:
    """Generate an EXAMPLE ONLY single-digit addition prompt and private answer.

    Returns:
        dict[str, Any]: Question prompt and server-only ``answer`` field.

    Raises:
        None.
    """
    left = randint(0, 9)
    right = randint(0, 9)
    return {
        "skill_id": "addition",
        "prompt": f"What is {left} + {right}?",
        "answer": left + right,
    }


register_generator("addition", generate_example_addition)
