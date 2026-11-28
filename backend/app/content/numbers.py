"""Exact number parsing and language-aware formatting for answers and options.

Purpose:
    Normalize typed numeric answers (``"0,5"``, ``" 1 250 "``) to exact
    ``Fraction`` values, and render computed values in the notation of a content
    language.

Thousands versus decimal separators:
    * Spaces (regular, no-break, thin, narrow no-break) are accepted only as
      thousands separators in groups of three: ``"1 250"`` is 1250.
    * If both ``.`` and ``,`` appear, the last one is the decimal separator and
      the other one a thousands separator: ``"1.250,5"`` and ``"1,250.5"`` are
      1250.5.
    * One kind of separator appearing more than once is a thousands separator:
      ``"1.250.000"`` is 1250000.
    * A single ``.`` or ``,`` is always a decimal separator, so ``"1.250"`` and
      ``"1,250"`` are both 1.25. Items never render thousands separators in
      numeric-entry prompts, and a child who types one separator almost always
      means a decimal one.

Errors:
    ``parse_number`` returns ``None`` instead of raising for unparseable input.
    ``format_value`` raises ``ValueError`` for values it cannot render exactly.
"""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from typing import Literal

ValueStyle = Literal["integer", "decimal", "fraction", "money"]

SPACE_CHARS = "     "
DECIMAL_SEPARATOR = {"en": ".", "de": ",", "uk": ","}

_SPACE_RE = re.compile(f"[{SPACE_CHARS}]+")
_SPACED_GROUPS_RE = re.compile(r"^\d{1,3}( \d{3})+([.,]\d+)?$")
_FRACTION_RE = re.compile(r"^(\d+)/(\d+)$")


@dataclass(frozen=True)
class FracLit:
    """A fraction as written, without reducing (``2/6`` stays ``2/6``)."""

    num: int
    den: int

    @property
    def value(self) -> Fraction:
        """Return the exact value of the written fraction."""
        return Fraction(self.num, self.den)


Number = int | Fraction | FracLit


def to_fraction(value: Number) -> Fraction:
    """Return the exact value of an int, Fraction or written fraction."""
    if isinstance(value, FracLit):
        return value.value
    return Fraction(value)


def parse_number(text: str) -> Fraction | None:
    """Parse a typed answer into an exact value.

    Args:
        text: Learner input such as ``"0,5"``, ``"-3"``, ``"1 250"`` or ``"3/4"``.

    Returns:
        Fraction | None: The value, or ``None`` if the input is not a number.
    """
    cleaned = _SPACE_RE.sub(" ", text.replace("−", "-")).strip()
    negative = cleaned.startswith("-")
    if negative:
        cleaned = cleaned[1:].strip()
    if not cleaned:
        return None

    fraction = _FRACTION_RE.match(cleaned.replace(" ", ""))
    if fraction:
        numerator, denominator = (int(part) for part in fraction.groups())
        if denominator == 0:
            return None
        value = Fraction(numerator, denominator)
        return -value if negative else value

    if " " in cleaned:
        if not _SPACED_GROUPS_RE.match(cleaned):
            return None
        cleaned = cleaned.replace(" ", "")

    normalized = _normalize_separators(cleaned)
    if normalized is None:
        return None
    try:
        value = Fraction(Decimal(normalized))
    except (InvalidOperation, ValueError):
        return None
    return -value if negative else value


def _normalize_separators(text: str) -> str | None:
    """Turn ``text`` with ``.``/``,`` separators into a plain decimal string."""
    if not re.fullmatch(r"[\d.,]+", text) or not re.search(r"\d", text):
        return None
    dots, commas = text.count("."), text.count(",")
    if dots and commas:
        decimal_sep = "." if text.rfind(".") > text.rfind(",") else ","
        thousands_sep = "," if decimal_sep == "." else "."
        integer_part, _, fraction_part = text.rpartition(decimal_sep)
        if decimal_sep in integer_part or not _valid_groups(
            integer_part, thousands_sep
        ):
            return None
        return integer_part.replace(thousands_sep, "") + "." + fraction_part
    separator = "." if dots else "," if commas else ""
    count = dots or commas
    if count > 1:
        return text.replace(separator, "") if _valid_groups(text, separator) else None
    if count == 1:
        integer_part, _, fraction_part = text.partition(separator)
        return f"{integer_part or '0'}.{fraction_part or '0'}"
    return text


def _valid_groups(text: str, separator: str) -> bool:
    """Check ``1.234.567``-style grouping: leading 1-3 digits, then groups of 3."""
    pattern = rf"\d{{1,3}}({re.escape(separator)}\d{{3}})*"
    return re.fullmatch(pattern, text) is not None


def format_value(value: Number, lang: str, style: ValueStyle) -> str:
    """Render a value in the notation of ``lang``.

    Args:
        value: Exact value to render.
        lang: Content language code (decides the decimal separator).
        style: ``integer``, ``decimal`` (exact, no rounding), ``fraction``
            (``a/b`` as written) or ``money`` (two decimals plus ``EUR``).

    Returns:
        str: The rendered value.

    Raises:
        ValueError: If the value has no exact rendering in that style.
    """
    separator = DECIMAL_SEPARATOR.get(lang, ".")
    if style == "fraction":
        if isinstance(value, FracLit):
            return f"{value.num}/{value.den}"
        exact = to_fraction(value)
        return f"{exact.numerator}/{exact.denominator}"
    exact = to_fraction(value)
    if style == "integer":
        if exact.denominator != 1:
            raise ValueError(f"{value!r} is not an integer")
        return str(exact.numerator)
    if style == "money":
        cents = exact * 100
        if cents.denominator != 1:
            raise ValueError(f"{value!r} is not a whole number of cents")
        sign = "-" if cents < 0 else ""
        whole, rest = divmod(abs(cents.numerator), 100)
        return f"{sign}{whole}{separator}{rest:02d} EUR"
    return _exact_decimal(exact).replace(".", separator)


def _exact_decimal(value: Fraction) -> str:
    """Return the terminating decimal expansion of ``value``."""
    denominator = value.denominator
    for prime in (2, 5):
        while denominator % prime == 0:
            denominator //= prime
    if denominator != 1:
        raise ValueError(f"{value} has no terminating decimal expansion")
    digits = 0
    while (value * 10**digits).denominator != 1:
        digits += 1
    text = f"{Decimal(value.numerator) / Decimal(value.denominator):.{digits}f}"
    return text
