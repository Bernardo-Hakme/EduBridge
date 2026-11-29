"""Whole-number generators: N02, N03, N04, N05, N06.

Every distractor comes from a named buggy procedure below. Each procedure's
docstring names the misconception ID it models.
"""

import random

from app.content.registry import (
    GeneratedQuestion,
    all_distinct,
    register_generator,
    retry,
)


def same_stem(text: str) -> dict[str, str]:
    """Return a language-neutral stem for every generator language."""
    return {"en": text, "de": text, "uk": text}


# --- Buggy procedures ---------------------------------------------------------


def digit_value_as_face(digit: int, place: int) -> int:
    """DIGIT_VALUE_AS_FACE: reports the digit itself instead of its value."""
    del place
    return digit


def place_value_slip(digit: int, place: int) -> int:
    """PLACE_VALUE_SLIP: places the digit one position too far left."""
    return digit * 10 ** (place + 1)


def counts_start_number(a: int, b: int) -> int:
    """OFF_BY_ONE_COUNT: counting on from ``a`` counts ``a`` itself as step one."""
    return a + b - 1


def subtracts_instead(a: int, b: int) -> int:
    """OPERATION_CONFUSION: subtracts (larger minus smaller) instead of adding."""
    return abs(a - b)


def smaller_from_larger(a: int, b: int) -> int:
    """SMALLER_FROM_LARGER: in each column takes the larger minus the smaller digit.

    ``62 - 38`` becomes tens ``6 - 3 = 3`` and ones ``8 - 2 = 6``: 36.
    """
    result, place = 0, 1
    while a or b:
        result += abs(a % 10 - b % 10) * place
        a, b, place = a // 10, b // 10, place * 10
    return result


def no_reduce_after_borrow(a: int, b: int) -> int:
    """NO_REDUCE_AFTER_BORROW: borrows ten for the ones but keeps the tens digit.

    ``62 - 38`` becomes ones ``12 - 8 = 4`` and tens ``6 - 3 = 3``: 34.
    """
    ones = a % 10 - b % 10
    if ones < 0:
        ones += 10
    return (a // 10 - b // 10) * 10 + ones


def forgot_carry(a: int, b: int) -> int:
    """FORGOT_CARRY: adds each column but drops the carried ten.

    ``47 + 38`` becomes ones ``15 -> 5`` and tens ``4 + 3 = 7``: 75.
    """
    return (a // 10 + b // 10) * 10 + (a % 10 + b % 10) % 10


def adds_instead(a: int, b: int) -> int:
    """OPERATION_CONFUSION: adds instead of multiplying or dividing."""
    return a + b


def skip_count_one_group_short(a: int, b: int) -> int:
    """OFF_BY_ONE_COUNT: skip-counts ``b`` groups of ``a`` but skips one group."""
    return a * (b - 1)


def subtracts_instead_of_dividing(a: int, b: int) -> int:
    """OPERATION_CONFUSION: subtracts the divisor instead of dividing."""
    return a - b


# --- Generators ---------------------------------------------------------------


@register_generator("N02", difficulty=1, band=1, language_load="low")
def place_value_tens(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Value of the tens digit in a two-digit number."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        tens, ones = rng.randint(1, 9), rng.randint(0, 9)
        if tens == ones:
            return None  # "the digit 4" in 44 would be ambiguous
        number, place = tens * 10 + ones, 1
        correct = tens * 10**place
        return {
            "skill_id": "N02",
            "stem": {
                "en": f"In the number {number}, what is the value of the digit {tens}?",
                "de": f"Welchen Wert hat die Ziffer {tens} in der Zahl {number}?",
                "uk": f"Яке значення має цифра {tens} у числі {number}?",
            },
            "correct": correct,
            "distractors": [
                (digit_value_as_face(tens, place), "DIGIT_VALUE_AS_FACE"),
                (place_value_slip(tens, place), "PLACE_VALUE_SLIP"),
            ],
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N03", difficulty=1, band=1, language_load="none", fluency=True)
def add_within_20(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Single-digit addition that bridges ten (sum 11-18)."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(2, 9), rng.randint(2, 9)
        if a + b < 11:
            return None
        distractors = [
            (counts_start_number(a, b), "OFF_BY_ONE_COUNT"),
            (subtracts_instead(a, b), "OPERATION_CONFUSION"),
        ]
        if not all_distinct(a + b, *(value for value, _ in distractors)):
            return None
        return {
            "skill_id": "N03",
            "stem": same_stem(f"{a} + {b} = ?"),
            "correct": a + b,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N04", difficulty=2, band=1, language_load="none")
def add_subtract_regrouping(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """Two-digit subtraction with borrowing or addition with carrying."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        if rng.random() < 0.6:
            a, b = rng.randint(31, 98), rng.randint(12, 89)
            if not (a > b and a % 10 < b % 10 and a - b >= 10):
                return None
            correct = a - b
            symbol = "-"
            distractors = [
                (smaller_from_larger(a, b), "SMALLER_FROM_LARGER"),
                (no_reduce_after_borrow(a, b), "NO_REDUCE_AFTER_BORROW"),
            ]
        else:
            a, b = rng.randint(15, 79), rng.randint(15, 79)
            if not (a % 10 + b % 10 >= 10 and a + b < 100):
                return None
            correct = a + b
            symbol = "+"
            distractors = [
                (forgot_carry(a, b), "FORGOT_CARRY"),
                (subtracts_instead(a, b), "OPERATION_CONFUSION"),
            ]
        if not all_distinct(correct, *(value for value, _ in distractors)):
            return None
        return {
            "skill_id": "N04",
            "stem": same_stem(f"{a} {symbol} {b} = ?"),
            "correct": correct,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N05", difficulty=2, band=1, language_load="none", fluency=True)
def times_tables(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """A multiplication fact up to 10 x 10."""
    low, high = (2, 5) if difficulty <= 1 else (3, 9)

    def attempt() -> GeneratedQuestion | None:
        a, b = rng.randint(low, high), rng.randint(low, high)
        distractors = [
            (adds_instead(a, b), "OPERATION_CONFUSION"),
            (skip_count_one_group_short(a, b), "OFF_BY_ONE_COUNT"),
        ]
        if not all_distinct(a * b, *(value for value, _ in distractors)):
            return None
        return {
            "skill_id": "N05",
            "stem": {
                "en": f"{a} × {b} = ?",
                "de": f"{a} · {b} = ?",
                "uk": f"{a} · {b} = ?",
            },
            "correct": a * b,
            "distractors": distractors,
            "value_style": "integer",
        }

    return retry(attempt)


@register_generator("N06", difficulty=2, band=2, language_load="none")
def division_facts(rng: random.Random, difficulty: int) -> GeneratedQuestion:
    """A division fact from the tables (no remainder)."""
    del difficulty

    def attempt() -> GeneratedQuestion | None:
        quotient, divisor = rng.randint(2, 9), rng.randint(2, 9)
        dividend = quotient * divisor
        distractors = [
            (adds_instead(dividend, divisor), "OPERATION_CONFUSION"),
            (subtracts_instead_of_dividing(dividend, divisor), "OPERATION_CONFUSION"),
        ]
        if not all_distinct(quotient, *(value for value, _ in distractors)):
            return None
        return {
            "skill_id": "N06",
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
