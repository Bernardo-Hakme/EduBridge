"""Question generator registry.

Purpose:
    A generator is a function ``(rng, difficulty) -> GeneratedQuestion`` for one
    skill. It returns the stem per language, the correct value (computed with
    integer or ``Fraction`` math) and distractors computed by named buggy
    procedures, each tagged with a misconception ID from misconceptions.json.

    :func:`build_item` turns a generator and a seed into an :class:`ItemDef`
    with ID ``G-<skill>-<seed>``. The same seed always gives the same item, so
    only the seed is stored on the Answer row.

Errors:
    ``KeyError`` for unknown skills; ``GeneratorError`` if a generator cannot
    produce distinct options.
"""

import random
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, NotRequired, TypedDict

from app.content.models import ItemDef, LanguageLoad, OptionDef
from app.content.numbers import Number, ValueStyle, format_value, to_fraction

GENERATOR_LANGUAGES = ("en", "de", "uk")
GENERATED_ID = re.compile(r"^G-([A-Z]\d{2})-(\d+)$")
MAX_SEED = 2**31 - 1
MAX_ATTEMPTS = 200


class GeneratorError(RuntimeError):
    """Raised when a generator cannot produce a valid question."""


class GeneratedQuestion(TypedDict):
    """Raw generator output before it becomes an item."""

    skill_id: str
    stem: dict[str, str]
    correct: Number
    distractors: list[tuple[Number, str]]
    value_style: ValueStyle
    visual: NotRequired[dict[str, Any]]


Generator = Callable[[random.Random, int], GeneratedQuestion]


@dataclass(frozen=True)
class GeneratorSpec:
    """A registered generator and the item metadata it implies."""

    skill_id: str
    func: Generator
    difficulty: int
    band: int
    language_load: LanguageLoad
    fluency: bool = False


GENERATORS: dict[str, GeneratorSpec] = {}


def register_generator(
    skill_id: str,
    *,
    difficulty: int,
    band: int,
    language_load: LanguageLoad,
    fluency: bool = False,
) -> Callable[[Generator], Generator]:
    """Register the decorated function as the generator for ``skill_id``.

    Args:
        skill_id: Skill the generated items test.
        difficulty: Default difficulty (1-5) used when serving items.
        band: Band of the skill, copied onto generated items.
        language_load: How much reading the stem needs.
        fluency: Whether the item is a fluency fact (never timed).

    Returns:
        Callable: Decorator returning the function unchanged.

    Raises:
        ValueError: If the skill ID is empty or already registered.
    """

    def decorator(func: Generator) -> Generator:
        if not skill_id or skill_id in GENERATORS:
            raise ValueError(f"Invalid or duplicate question generator: {skill_id!r}")
        GENERATORS[skill_id] = GeneratorSpec(
            skill_id, func, difficulty, band, language_load, fluency
        )
        return func

    return decorator


def _load_generators() -> None:
    """Import the generator modules so their decorators run."""
    import app.content.generators  # noqa: F401


def get_generator(skill_id: str) -> GeneratorSpec:
    """Return the registered generator for ``skill_id``.

    Raises:
        KeyError: If no generator is registered for the skill.
    """
    _load_generators()
    return GENERATORS[skill_id]


def generate(
    skill_id: str, seed: int, difficulty: int | None = None
) -> GeneratedQuestion:
    """Run the generator for ``skill_id`` with a seeded RNG.

    Args:
        skill_id: Skill to generate for.
        seed: Non-negative integer seed.
        difficulty: Overrides the registered default difficulty.

    Returns:
        GeneratedQuestion: Raw question with computed answer and distractors.
    """
    spec = get_generator(skill_id)
    question = spec.func(random.Random(seed), difficulty or spec.difficulty)
    values = [question["correct"], *(value for value, _ in question["distractors"])]
    exact = [to_fraction(value) for value in values]
    if len(set(exact)) != len(exact):
        raise GeneratorError(f"{skill_id} seed {seed}: options are not distinct")
    return question


def generated_item_id(skill_id: str, seed: int) -> str:
    """Return the item ID for a generated item."""
    return f"G-{skill_id}-{seed}"


def parse_generated_id(item_id: str) -> tuple[str, int] | None:
    """Return ``(skill_id, seed)`` for a generated item ID, else ``None``."""
    match = GENERATED_ID.match(item_id)
    if match is None:
        return None
    return match.group(1), int(match.group(2))


def build_item(skill_id: str, seed: int) -> ItemDef:
    """Build the reproducible item for ``(skill_id, seed)``.

    Options are shuffled with an RNG derived from the seed, so the correct
    option is not always ``-o0``. Values are rendered per language.

    Args:
        skill_id: Skill with a registered generator.
        seed: Non-negative integer seed.

    Returns:
        ItemDef: A multiple-choice item with ``seed`` set.
    """
    spec = get_generator(skill_id)
    question = generate(skill_id, seed)
    item_id = generated_item_id(skill_id, seed)
    entries: list[tuple[Number, str | None]] = [
        (question["correct"], None),
        *question["distractors"],
    ]
    random.Random(f"{item_id}:options").shuffle(entries)
    options = [
        OptionDef(
            id=f"{item_id}-o{k}",
            text_i18n={
                lang: format_value(value, lang, question["value_style"])
                for lang in GENERATOR_LANGUAGES
            },
            misconception=misconception,
        )
        for k, (value, misconception) in enumerate(entries)
    ]
    correct_index = next(k for k, (_, m) in enumerate(entries) if m is None)
    return ItemDef(
        id=item_id,
        skill=skill_id,
        type="mc",
        stem_i18n=question["stem"],
        options=options,
        correct_option_id=options[correct_index].id,
        difficulty=spec.difficulty,
        anchor=False,
        band=spec.band,
        language_load=spec.language_load,
        needs_translation=spec.language_load != "none",
        fluency=spec.fluency,
        visual=question.get("visual"),
        i18n_review={lang: "machine" for lang in GENERATOR_LANGUAGES if lang != "en"},
        seed=seed,
    )


def item_factories() -> dict[str, Callable[[int], ItemDef]]:
    """Return ``seed -> ItemDef`` factories for every registered generator."""
    _load_generators()
    return {
        skill_id: (lambda seed, skill_id=skill_id: build_item(skill_id, seed))
        for skill_id in GENERATORS
    }


def retry(attempt: Callable[[], GeneratedQuestion | None]) -> GeneratedQuestion:
    """Call ``attempt`` until it returns a question (rejection sampling).

    Args:
        attempt: Draws parameters from the RNG and returns ``None`` to reject.

    Returns:
        GeneratedQuestion: The first accepted question.

    Raises:
        GeneratorError: If no attempt succeeds.
    """
    for _ in range(MAX_ATTEMPTS):
        question = attempt()
        if question is not None:
            return question
    raise GeneratorError("rejection sampling found no valid parameters")


def all_distinct(*values: Number) -> bool:
    """Return whether the exact values are pairwise different."""
    exact = [to_fraction(value) for value in values]
    return len(set(exact)) == len(exact)


def uk_plural(count: int, one: str, few: str, many: str) -> str:
    """Return the Ukrainian noun form for ``count`` (1 / 2-4 / 5+ rule)."""
    if count % 10 == 1 and count % 100 != 11:
        return one
    if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        return few
    return many
