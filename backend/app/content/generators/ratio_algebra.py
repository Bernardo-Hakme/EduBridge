"""Ratio, proportion and equivalence generators: R01, R02, A01.

Every distractor comes from a named buggy procedure below; each docstring
names the misconception ID it models.
"""

import random
from fractions import Fraction

from app.content.numbers import Number, format_value
from app.content.registry import (
    GeneratedQuestion,
    all_distinct,
    register_generator,
    retry,
    uk_plural,
)

# --- Buggy procedures ---------------------------------------------------------


def additive_scaling(
    known_amount: Number, known_count: int, target_count: int
) -> Number:
    """ADDITIVE_NOT_MULTIPLICATIVE: adds the change in count instead of scaling.

    2 cups for 3 people, asked for 9 people: 6 more people, so 2 + 6 = 8.
    """
    return known_amount + (target_count - known_count)


def multiplies_by_target(known_amount: Number, target_count: int) -> Number:
    """FORGOT_UNIT_RATE: multiplies by the target count without the unit rate."""
    return known_amount * target_count


def equals_as_operator(a: int, b: int, c: int) -> int:
    """EQUALS_AS_OPERATOR: writes the result of the left side into the box."""
    del c
    return a + b


def adds_all_numbers(*numbers: int) -> int:
    """ADDS_ALL_NUMBERS: adds every number that appears in the problem."""
    return sum(numbers)


# --- Generators ---------------------------------------------------------------


@register_generator("R01", difficulty=3, band=3, language_load="high")
def recipe_scaling(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Scale a recipe by a whole-number factor."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        cups, people, factor = rng.randint(2, 5), rng.randint(2, 6), rng.randint(2, 4)
        target = people * factor
        correct = cups * factor
        distractors = [
            (additive_scaling(cups, people, target), "ADDITIVE_NOT_MULTIPLICATIVE"),
            (multiplies_by_target(cups, target), "FORGOT_UNIT_RATE"),
        ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        cups_uk = uk_plural(cups, "склянка", "склянки", "склянок")
        return {
            "skill_id": "R01",
            "stem": {
                "en": (
                    f"A recipe uses {cups} cups of flour for {people} people. "
                    f"How many cups for {target} people?"
                ),
                "de": (
                    f"Ein Rezept braucht {cups} Tassen Mehl für {people} Personen. "
                    f"Wie viele Tassen braucht man für {target} Personen?"
                ),
                "uk": (
                    f"За рецептом на {people} "
                    f"{uk_plural(people, 'особу', 'особи', 'осіб')} потрібно "
                    f"{cups} {cups_uk} борошна. Скільки склянок потрібно на "
                    f"{target} {uk_plural(target, 'особу', 'особи', 'осіб')}?"
                ),
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("R02", difficulty=4, band=3, language_load="low")
def unit_price(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Price of m notebooks from the price of n (m not a multiple of n)."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        count = rng.randint(2, 5)
        target = rng.randint(count + 1, 10)
        if target % count == 0:
            return None  # force the unit rate instead of a whole-number factor
        unit = Fraction(rng.randrange(50, 255, 5), 100)
        price = unit * count
        correct = unit * target
        distractors = [
            (additive_scaling(price, count, target), "ADDITIVE_NOT_MULTIPLICATIVE"),
            (multiplies_by_target(price, target), "FORGOT_UNIT_RATE"),
        ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        stems = {}
        for lang in ("en", "de", "uk"):
            money = format_value(price, lang, "money")
            if lang == "en":
                stems[lang] = (
                    f"{count} notebooks cost {money}. "
                    f"How much do {target} notebooks cost?"
                )
            elif lang == "de":
                stems[lang] = (
                    f"{count} Hefte kosten {money}. Wie viel kosten {target} Hefte?"
                )
            else:
                stems[lang] = (
                    f"{count} {uk_plural(count, 'зошит', 'зошити', 'зошитів')} "
                    f"коштують {money}. Скільки коштують {target} "
                    f"{uk_plural(target, 'зошит', 'зошити', 'зошитів')}?"
                )
        return {
            "skill_id": "R02",
            "stem": stems,
            "correct": correct,
            "distractors": distractors,
            "value_style": "money",
        }

    return retry(attempt)


@register_generator("A01", difficulty=2, band=1, language_load="low")
def missing_number_equivalence(
    rng: random.Random, difficulty: int
) -> GeneratedQuestion:
    """``a + b = [ ] + c``: the box makes both sides equal."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(3, 9), rng.randint(2, 9)
        c = rng.randint(2, a + b - 1)
        if c in (a, b):
            return None  # the answer would just be the other addend
        correct = a + b - c
        distractors = [
            (equals_as_operator(a, b, c), "EQUALS_AS_OPERATOR"),
            (adds_all_numbers(a, b, c), "ADDS_ALL_NUMBERS"),
        ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        sentence = f"{a} + {b} = [ ] + {c}."
        return {
            "skill_id": "A01",
            "stem": {
                "en": f"{sentence} What number goes in the box?",
                "de": f"{sentence} Welche Zahl gehört in das Kästchen?",
                "uk": f"{sentence} Яке число треба вписати в клітинку?",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)
