"""Numeric answer normalization and value formatting."""

from fractions import Fraction

import pytest

from app.content.numbers import FracLit, format_value, parse_number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0,5", Fraction(1, 2)),
        ("0.5", Fraction(1, 2)),
        (" 1 250 ", Fraction(1250)),
        ("1.250", Fraction(5, 4)),  # a single separator is always decimal
        ("1,250", Fraction(5, 4)),
        ("1 250", Fraction(1250)),  # thin space
        ("1 250,5", Fraction(2501, 2)),  # narrow no-break space
        ("1.250.000", Fraction(1250000)),  # repeated separator = thousands
        ("1.250,5", Fraction(2501, 2)),  # both: last one is decimal
        ("1,250.5", Fraction(2501, 2)),
        ("-3", Fraction(-3)),
        ("−3,5", Fraction(-7, 2)),  # Unicode minus sign
        ("3/4", Fraction(3, 4)),
        (",5", Fraction(1, 2)),
        ("24", Fraction(24)),
    ],
)
def test_parse_number_accepts(text: str, expected: Fraction) -> None:
    assert parse_number(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "  ", "abc", "1 2", "12 34", "1.2.3", "1,2.3.4", "1/0", "--3", "1..2"],
)
def test_parse_number_rejects(text: str) -> None:
    assert parse_number(text) is None


def test_format_value_uses_language_decimal_separator() -> None:
    assert format_value(Fraction(16, 5), "en", "decimal") == "3.2"
    assert format_value(Fraction(16, 5), "de", "decimal") == "3,2"
    assert format_value(Fraction(16, 5), "uk", "decimal") == "3,2"
    assert format_value(20, "de", "decimal") == "20"


def test_format_value_money_and_fractions() -> None:
    assert format_value(Fraction(21, 2), "en", "money") == "10.50 EUR"
    assert format_value(Fraction(21, 2), "de", "money") == "10,50 EUR"
    assert format_value(FracLit(2, 6), "en", "fraction") == "2/6"
    assert format_value(Fraction(2, 6), "en", "fraction") == "1/3"


def test_format_value_refuses_inexact_output() -> None:
    with pytest.raises(ValueError):
        format_value(Fraction(1, 3), "en", "decimal")
    with pytest.raises(ValueError):
        format_value(Fraction(1, 2), "en", "integer")
