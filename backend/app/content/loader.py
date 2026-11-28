"""Loader for the version-controlled skill graph JSON."""

import json
from pathlib import Path

from app.schemas import Skill

SKILLS_PATH = Path(__file__).resolve().parents[2] / "data" / "skills.json"


def load_skills() -> list[Skill]:
    """Read and validate the skills source-of-truth file.

    Returns:
        list[Skill]: Skill nodes in the order stored in skills.json.

    Raises:
        OSError: If the skills file cannot be read.
        ValueError: If JSON or an individual skill violates the contract.
    """
    raw_data = json.loads(SKILLS_PATH.read_text(encoding="utf-8"))
    return [Skill.model_validate(item) for item in raw_data["skills"]]
