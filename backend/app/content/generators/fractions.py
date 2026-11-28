"""Fraction, decimal and percent generators: F02, F03, F04, F06, F08.

Correct answers use ``fractions.Fraction``. Every distractor comes from a named
buggy procedure below; each docstring names the misconception ID it models.
"""

import random
from fractions import Fraction
from math import gcd

from app.content.numbers import FracLit
from app.content.registry import (
    GeneratedQuestion,
    all_distinct,
    register_generator,
    retry,
)

LARGEST_FRACTION_STEM = {
    "en": "Which fraction is the largest?",
    "de": "Welcher Bruch ist am größten?",
    "uk": "Який дріб найбільший?",
}


# --- Buggy procedures ---------------------------------------------------------


def picks_largest_denominator(fractions: list[FracLit]) -> FracLit:
    """BIGGER_DENOM_BIGGER_FRAC: a bigger denominator means a bigger fraction."""
    return max(fractions, key=lambda fraction: fraction.den)


def picks_largest_numerator(fractions: list[FracLit]) -> FracLit:
    """WHOLE_NUMBER_BIAS: compares numerators as if they were whole numbers."""
    return max(fractions, key=lambda fraction: fraction.num)


def add_num_add_den(left: FracLit, right: FracLit) -> FracLit:
    """ADD_NUM_ADD_DEN: adds numerators and denominators (1/2 + 1/3 = 2/5)."""
    return FracLit(left.num + right.num, left.den + right.den)


def add_num_mult_den(left: FracLit, right: FracLit) -> FracLit:
    """ADD_NUM_MULT_DEN: adds numerators, multiplies denominators (= 2/6)."""
    return FracLit(left.num + right.num, left.den * right.den)


def longer_decimal_is_larger(decimals: list[Fraction]) -> Fraction:
    """WHOLE_NUMBER_BIAS: reads the digits after the point as a whole number.

    0.35 is read as "35", which beats "4" in 0.4.
    """

    def as_whole_number(value: Fraction) -> int:
        digits = 0
        while (value * 10**digits).denominator != 1:
            digits += 1
        return int(value * 10**digits)

    return max(decimals, key=as_whole_number)


def ignores_placeholder_zero(decimals: list[Fraction]) -> Fraction:
    """PLACE_VALUE_SLIP: ignores a leading zero, so 0.07 is read as 0.7."""

    def shifted(value: Fraction) -> Fraction:
        return value * 10 if value < Fraction(1, 10) else value

    return max(decimals, key=shifted)


def percent_as_number(percent: int, amount: int) -> int:
    """PERCENT_AS_NUMBER: gives the percent value itself (25% of 80 = 25)."""
    del amount
    return percent


def divides_by_percent_number(percent: int, amount: int) -> Fraction:
    """DIVIDES_BY_PERCENT_NUMBER: divides the amount by the percent (80 / 25)."""
    return Fraction(amount, percent)


def subtracts_percent(percent: int, amount: int) -> int:
    """SUBTRACTS_PERCENT: subtracts the percent number from the amount."""
    return amount - percent


# --- Generators ---------------------------------------------------------------


def _largest_fraction_question(
    skill_id: str, options: list[FracLit]
) -> GeneratedQuestion | None:
    """Build a "which is largest" question if every distractor is diagnostic."""
    correct = max(options, key=lambda fraction: fraction.value)
    by_denominator = picks_largest_denominator(options)
    by_numerator = picks_largest_numerator(options)
    if len({correct, by_denominator, by_numerator}) != 3:
        return None
    dens = sorted(fraction.den for fraction in options)
    nums = sorted(fraction.num for fraction in options)
    if dens[-1] == dens[-2] or nums[-1] == nums[-2]:
        return None  # the buggy pick would be ambiguous
    if not all_distinct(*options):
        return None
    return {
        "skill_id": skill_id,
        "stem": dict(LARGEST_FRACTION_STEM),
        "correct": correct,
        "distractors": [
            (by_denominator, "BIGGER_DENOM_BIGGER_FRAC"),
            (by_numerator, "WHOLE_NUMBER_BIAS"),
        ],
        "value_style": "fraction",
    }


@register_generator("F02", difficulty=2, band=2, language_load="low")
def compare_unit_fractions(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Largest of 1/a, 1/y and 2/x with 2a < x < y (x odd)."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a = rng.randint(2, 4)
        y = rng.randint(2 * a + 2, 12)
        x = rng.randint(2 * a + 1, y - 1)
        if x % 2 == 0:
            return None
        options = [FracLit(1, a), FracLit(1, y), FracLit(2, x)]
        return _largest_fraction_question("F02", options)

    return retry(attempt)


@register_generator("F03", difficulty=3, band=2, language_load="low")
def compare_fractions(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Largest of three proper fractions where size, numerator and denominator
    each point at a different option.

    The largest value has a small denominator and is above 1/2; another option
    has the largest denominator and a small numerator; the third has the
    largest numerator but a value below the correct one.
    """
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        den_x = rng.randint(3, 7)
        num_x = rng.randint(den_x // 2 + 1, den_x - 1)
        den_y = rng.randint(9, 12)
        num_y = rng.randint(1, 3)
        num_z = rng.randint(num_x + 1, den_y - 2)
        den_z = rng.randint(num_z + 1, den_y - 1)
        if gcd(num_x, den_x) != 1 or gcd(num_y, den_y) != 1 or gcd(num_z, den_z) != 1:
            return None
        options = [FracLit(num_x, den_x), FracLit(num_y, den_y), FracLit(num_z, den_z)]
        return _largest_fraction_question("F03", options)

    return retry(attempt)


@register_generator("F04", difficulty=3, band=3, language_load="none")
def add_unlike_fractions(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Sum of two proper fractions with coprime denominators (sum below 1)."""
    high = 6 if difficulty <= 3 else 9

    def attempt() -> GeneratedQuestion | None:
        b, d = rng.randint(2, high), rng.randint(2, high)
        a, c = rng.randint(1, b - 1), rng.randint(1, d - 1)
        if b == d or gcd(b, d) != 1 or gcd(a, b) != 1 or gcd(c, d) != 1:
            return None
        left, right = FracLit(a, b), FracLit(c, d)
        correct = left.value + right.value
        if correct >= 1:
            return None
        distractors = [
            (add_num_add_den(left, right), "ADD_NUM_ADD_DEN"),
            (add_num_mult_den(left, right), "ADD_NUM_MULT_DEN"),
        ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        stem = f"{a}/{b} + {c}/{d} = ?"
        return {
            "skill_id": "F04",
            "stem": {"en": stem, "de": stem, "uk": stem},
            "correct": correct,
            "distractors": distractors,
            "value_style": "fraction",
        }

    return retry(attempt)


@register_generator("F06", difficulty=3, band=2, language_load="low")
def compare_decimals(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Largest of 0.a, 0.cd (c < a) and 0.0e (e > a)."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a = rng.randint(3, 8)
        tenths_only = Fraction(a, 10)
        longer = Fraction(rng.randint(1, a - 1) * 10 + rng.randint(1, 9), 100)
        leading_zero = Fraction(rng.randint(a + 1, 9), 100)
        options = [tenths_only, longer, leading_zero]
        correct = max(options)
        by_digits = longer_decimal_is_larger(options)
        by_shift = ignores_placeholder_zero(options)
        if len({correct, by_digits, by_shift}) != 3:
            return None
        return {
            "skill_id": "F06",
            "stem": {
                "en": "Which number is the largest?",
                "de": "Welche Zahl ist am größten?",
                "uk": "Яке число найбільше?",
            },
            "correct": correct,
            "distractors": [
                (by_digits, "WHOLE_NUMBER_BIAS"),
                (by_shift, "PLACE_VALUE_SLIP"),
            ],
            "value_style": "decimal",
        }

    return retry(attempt)


@register_generator("F08", difficulty=3, band=3, language_load="low")
def percent_of_amount(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """p% of N with a whole-number result."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        percent = rng.choice([10, 20, 25, 50])
        amount = rng.randrange(20, 201, 10 if percent in (10, 50) else 20)
        if amount == 100:
            return None  # p% of 100 equals p
        correct = Fraction(amount * percent, 100)
        if correct.denominator != 1:
            return None
        distractors = [
            (percent_as_number(percent, amount), "PERCENT_AS_NUMBER"),
            (divides_by_percent_number(percent, amount), "DIVIDES_BY_PERCENT_NUMBER"),
            (subtracts_percent(percent, amount), "SUBTRACTS_PERCENT"),
        ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        return {
            "skill_id": "F08",
            "stem": {
                "en": f"What is {percent}% of {amount}?",
                "de": f"Wie viel sind {percent} % von {amount}?",
                "uk": f"Скільки становлять {percent} % від {amount}?",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "decimal",
        }

    return retry(attempt)
