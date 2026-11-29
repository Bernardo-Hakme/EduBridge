"""Generators for the non-keystone skills: N01, N07, N08, N09, N10, N14, F01, F07.

Engine v2 decides every skill with at least two items, so each active skill
needs more than its single static item. As elsewhere, correct answers are
computed with integers or ``Fraction`` and every distractor comes from a named
buggy procedure whose docstring names its misconception ID.
"""

import random
from fractions import Fraction
from math import gcd

from app.content.numbers import FracLit, format_value
from app.content.registry import (
    GeneratedQuestion,
    all_distinct,
    register_generator,
    retry,
)

LANGS = ("en", "de", "uk")

# --- Buggy procedures ---------------------------------------------------------


def skips_one(count: int) -> int:
    """OFF_BY_ONE_COUNT: skips one object while counting."""
    return count - 1


def counts_one_twice(count: int) -> int:
    """OFF_BY_ONE_COUNT: counts one object twice."""
    return count + 1


def rounding_cascade(number: int) -> int:
    """ROUNDING_CASCADE: rounds the ones into the tens, then the tens up again.

    3647 -> 3650 -> 3700 instead of 3600.
    """
    tens_rounded = (number + 5) // 10 * 10
    return (tens_rounded + 50) // 100 * 100


def rounds_to_thousands(number: int) -> int:
    """PLACE_VALUE_SLIP: rounds to the wrong place (thousands, not hundreds)."""
    return (number + 500) // 1000 * 1000


def column_add(a: int, b: int, drop_carries_from: set[int]) -> int:
    """FORGOT_CARRY: column addition that drops the carry out of some columns.

    ``drop_carries_from`` holds column indexes (0 = ones) whose carry is lost.
    """
    result, place, carry, column = 0, 1, 0, 0
    while a or b or carry:
        total = a % 10 + b % 10 + carry
        carry = 0 if column in drop_carries_from else total // 10
        result += (total % 10) * place
        a, b, place, column = a // 10, b // 10, place * 10, column + 1
    return result


def ones_digit_only(a: int, b: int) -> int:
    """PARTIAL_PRODUCT_ONLY: multiplies by the ones digit of ``b`` only."""
    return a * (b % 10)


def no_place_shift(a: int, b: int) -> int:
    """NO_PLACE_SHIFT: adds the tens partial product without shifting it."""
    return a * (b % 10) + a * (b // 10)


def adds_instead(a: int, b: int) -> int:
    """OPERATION_CONFUSION: adds instead of dividing."""
    return a + b


def subtracts_instead(a: int, b: int) -> int:
    """OPERATION_CONFUSION: subtracts instead of dividing."""
    return a - b


def plain_product(a: int, b: int) -> int:
    """LCM_GCD_CONFUSION: gives the product instead of the least common multiple."""
    return a * b


def greatest_common_divisor(a: int, b: int) -> int:
    """LCM_GCD_CONFUSION: gives the greatest common divisor instead."""
    return gcd(a, b)


def shaded_to_unshaded(shaded: int, total: int) -> FracLit:
    """PART_TO_PART_FRACTION: compares shaded with unshaded parts."""
    return FracLit(shaded, total - shaded)


def names_unshaded(shaded: int, total: int) -> FracLit:
    """COUNTS_UNSHADED: names the unshaded part instead of the shaded part."""
    return FracLit(total - shaded, total)


def right_aligned_digits(tenths: int, hundredths: int) -> Fraction:
    """DECIMAL_ALIGN_ERROR: adds the digits right-aligned (0.6 + 0.25 = 0.31)."""
    return Fraction(tenths + hundredths, 100)


def ten_times(value: Fraction) -> Fraction:
    """PLACE_VALUE_SLIP: answer is off by a factor of ten."""
    return value * 10


# --- Generators ---------------------------------------------------------------


def _check(correct, distractors) -> bool:
    return all_distinct(correct, *(value for value, _ in distractors))


@register_generator("N01", difficulty=1, band=1, language_load="low")
def count_dots(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Count a picture of dots (5-20)."""
    del difficulty
    count = rng.randint(5, 20)
    return {
        "skill_id": "N01",
        "stem": {
            "en": "How many dots are there?",
            "de": "Wie viele Punkte sind es?",
            "uk": "Скільки тут крапок?",
        },
        "correct": count,
        "distractors": [
            (skips_one(count), "OFF_BY_ONE_COUNT"),
            (counts_one_twice(count), "OFF_BY_ONE_COUNT"),
        ],
        "value_style": "integer",
        "visual": {"type": "dots", "count": count},
    }


@register_generator("N07", difficulty=3, band=2, language_load="low")
def round_to_hundreds(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Round a four-digit number whose tens digit is 4 and ones digit is 5-9."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        number = rng.randint(1, 9) * 1000 + rng.randint(0, 9) * 100 + 40
        number += rng.randint(5, 9)
        correct = number // 100 * 100  # tens digit 4: always rounds down
        distractors = [
            (rounding_cascade(number), "ROUNDING_CASCADE"),
            (rounds_to_thousands(number), "PLACE_VALUE_SLIP"),
        ]
        if not _check(correct, distractors):
            return None
        return {
            "skill_id": "N07",
            "stem": {
                "en": f"Round {number} to the nearest hundred.",
                "de": f"Runde {number} auf Hunderter.",
                "uk": f"Округли число {number} до сотень.",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N08", difficulty=3, band=2, language_load="none")
def add_three_digit(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Three-digit addition with a carry out of the ones and the tens."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(105, 699), rng.randint(105, 299)
        if a % 10 + b % 10 < 10 or (a // 10) % 10 + (b // 10) % 10 + 1 < 10:
            return None
        correct = a + b
        distractors = [
            (column_add(a, b, {0, 1}), "FORGOT_CARRY"),
            (column_add(a, b, {0}), "FORGOT_CARRY"),
        ]
        if correct >= 1000 or not _check(correct, distractors):
            return None
        stem = f"{a} + {b} = ?"
        return {
            "skill_id": "N08",
            "stem": dict.fromkeys(LANGS, stem),
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N09", difficulty=3, band=2, language_load="none")
def multiply_two_digit(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Two-digit times two-digit multiplication."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(12, 39), rng.randint(12, 29)
        if b % 10 == 0:
            return None
        correct = a * b
        distractors = [
            (ones_digit_only(a, b), "PARTIAL_PRODUCT_ONLY"),
            (no_place_shift(a, b), "NO_PLACE_SHIFT"),
        ]
        if not _check(correct, distractors):
            return None
        return {
            "skill_id": "N09",
            "stem": {
                "en": f"{a} × {b} = ?",
                "de": f"{a} · {b} = ?",
                "uk": f"{a} · {b} = ?",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N10", difficulty=3, band=2, language_load="none")
def long_division(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Three-digit by two-digit division without remainder."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        divisor, quotient = rng.randint(11, 19), rng.randint(11, 39)
        dividend = divisor * quotient
        if dividend >= 1000:
            return None
        distractors = [
            (adds_instead(dividend, divisor), "OPERATION_CONFUSION"),
            (subtracts_instead(dividend, divisor), "OPERATION_CONFUSION"),
        ]
        if not _check(quotient, distractors):
            return None
        return {
            "skill_id": "N10",
            "stem": {
                "en": f"{dividend} ÷ {divisor} = ?",
                "de": f"{dividend} : {divisor} = ?",
                "uk": f"{dividend} : {divisor} = ?",
            },
            "correct": quotient,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N14", difficulty=3, band=3, language_load="high")
def least_common_multiple(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """LCM of two numbers that share a factor and do not divide each other."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(4, 12), rng.randint(4, 12)
        if a >= b or gcd(a, b) == 1 or b % a == 0:
            return None
        correct = a * b // gcd(a, b)
        distractors = [
            (plain_product(a, b), "LCM_GCD_CONFUSION"),
            (greatest_common_divisor(a, b), "LCM_GCD_CONFUSION"),
        ]
        if not _check(correct, distractors):
            return None
        return {
            "skill_id": "N14",
            "stem": {
                "en": f"What is the smallest number that both {a} and {b} divide into?",
                "de": f"Welche ist die kleinste Zahl, die durch {a} und durch {b} "
                "teilbar ist?",
                "uk": f"Яке найменше число ділиться і на {a}, і на {b}?",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("F01", difficulty=2, band=2, language_load="low")
def shaded_fraction(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Name the shaded fraction of a shape cut into equal parts."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        total = rng.randint(3, 8)
        shaded = rng.randint(1, total - 1)
        if 2 * shaded >= total:
            return None  # keep shaded:unshaded a proper fraction like 2/5
        correct = FracLit(shaded, total)
        distractors = [
            (shaded_to_unshaded(shaded, total), "PART_TO_PART_FRACTION"),
            (names_unshaded(shaded, total), "COUNTS_UNSHADED"),
        ]
        if not _check(correct, distractors):
            return None
        return {
            "skill_id": "F01",
            "stem": {
                "en": "What fraction of the shape is shaded?",
                "de": "Welcher Bruchteil der Form ist gefärbt?",
                "uk": "Яка частина фігури зафарбована?",
            },
            "correct": correct,
            "distractors": distractors,
            "value_style": "fraction",
            "visual": {"type": "parts", "total": total, "shaded": shaded},
        }

    return retry(attempt)


@register_generator("F07", difficulty=3, band=3, language_load="none")
def add_decimals(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Tenths plus hundredths, e.g. 0.6 + 0.25."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        tenths, hundredths = rng.randint(1, 9), rng.randint(11, 89)
        if hundredths % 10 == 0:
            return None
        left, right = Fraction(tenths, 10), Fraction(hundredths, 100)
        correct = left + right
        distractors = [
            (right_aligned_digits(tenths, hundredths), "DECIMAL_ALIGN_ERROR"),
            (ten_times(correct), "PLACE_VALUE_SLIP"),
        ]
        if not _check(correct, distractors):
            return None
        stem = {
            lang: f"{format_value(left, lang, 'decimal')} + "
            f"{format_value(right, lang, 'decimal')} = ?"
            for lang in LANGS
        }
        return {
            "skill_id": "F07",
            "stem": stem,
            "correct": correct,
            "distractors": distractors,
            "value_style": "decimal",
        }

    return retry(attempt)
