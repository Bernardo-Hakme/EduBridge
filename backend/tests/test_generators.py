"""Question generators: independent answer checks, distractors, reproducibility."""

import ast
import operator
import re
from fractions import Fraction

import pytest

from app.content.generators import fractions as frac
from app.content.generators import ratio_algebra as ratio
from app.content.generators import whole_numbers as whole
from app.content.loader import ContentError, load_content
from app.content.numbers import FracLit, parse_number, to_fraction
from app.content.registry import (
    GENERATORS,
    build_item,
    generate,
    get_generator,
    item_factories,
    parse_generated_id,
)

SEEDS = range(300)
REQUIRED = {"N04", "N05", "F03", "F04", "F08", "R01", "R02", "A01"}
_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def _evaluate(expression: str) -> Fraction:
    """Evaluate ``+ - * /`` on integers with exact fractions (no eval)."""

    def visit(node: ast.AST) -> Fraction:
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return Fraction(node.value)
        raise ValueError(f"unsupported expression: {expression}")

    return visit(ast.parse(expression, mode="eval").body)


def _option_value(text: str) -> Fraction:
    value = parse_number(text.removesuffix(" EUR"))
    assert value is not None, text
    return value


def _numbers(text: str) -> list[int]:
    return [int(number) for number in re.findall(r"\d+", text)]


def _independent_answer(skill_id: str, stem: str, option_values: list[Fraction]):
    """Recompute the answer from the English stem without the generator code."""
    if skill_id in {"N03", "N04", "N05", "N06", "N08", "N09", "N10", "F04"}:
        expression = stem.removesuffix(" = ?").replace("×", "*").replace("÷", "/")
        return _evaluate(expression)
    if skill_id == "F07":
        left, right = stem.removesuffix(" = ?").split(" + ")
        return parse_number(left) + parse_number(right)
    if skill_id == "N07":
        (number,) = _numbers(stem)
        hundreds, rest = divmod(number, 100)
        return Fraction((hundreds + (rest >= 50)) * 100)
    if skill_id == "N14":
        a, b = _numbers(stem)
        return Fraction(
            next(n for n in range(1, a * b + 1) if n % a == 0 and n % b == 0)
        )
    if skill_id == "N02":
        number, digit = _numbers(stem)
        position = len(str(number)) - 1 - str(number).index(str(digit))
        return Fraction(digit * 10**position)
    if skill_id in {"F02", "F03", "F06"}:
        return max(option_values)
    if skill_id == "F08":
        percent, amount = _numbers(stem)
        return Fraction(percent, 100) * amount
    if skill_id == "R01":
        cups, people, target = _numbers(stem)
        return Fraction(cups, people) * target
    if skill_id == "R02":
        match = re.match(r"(\d+) notebooks cost ([\d.]+) EUR.*?(\d+) notebooks", stem)
        count, price, target = match.groups()
        return Fraction(price) / int(count) * int(target)
    if skill_id == "A01":
        left, right = stem.split(".")[0].split("=")
        return _evaluate(left.strip()) - _evaluate(right.replace("[ ]", "0").strip())
    raise AssertionError(f"no independent check for {skill_id}")


def test_required_keystone_generators_are_registered() -> None:
    item_factories()
    assert REQUIRED <= set(GENERATORS)


@pytest.mark.parametrize("skill_id", sorted(item_factories()))
def test_correct_answer_matches_independent_computation(skill_id: str) -> None:
    for seed in SEEDS:
        item = build_item(skill_id, seed)
        values = [_option_value(opt.text_i18n["en"]) for opt in item.options]
        correct = item.option(item.correct_option_id)
        if item.visual and item.visual["type"] == "dots":
            expected = Fraction(item.visual["count"])
        elif item.visual and item.visual["type"] == "parts":
            expected = Fraction(item.visual["shaded"], item.visual["total"])
        else:
            expected = _independent_answer(skill_id, item.stem_i18n["en"], values)
        assert _option_value(correct.text_i18n["en"]) == expected, item


@pytest.mark.parametrize("skill_id", sorted(item_factories()))
def test_distractors_differ_from_answer_and_each_other(skill_id: str) -> None:
    misconceptions = load_content().misconceptions
    for seed in SEEDS:
        question = generate(skill_id, seed)
        correct = to_fraction(question["correct"])
        values = [to_fraction(value) for value, _ in question["distractors"]]
        assert correct not in values
        assert len(set(values)) == len(values)
        assert all(m in misconceptions for _, m in question["distractors"])
        item = build_item(skill_id, seed)
        for lang in ("en", "de", "uk"):
            texts = [opt.text_i18n[lang] for opt in item.options]
            assert len(set(texts)) == len(texts)


@pytest.mark.parametrize("skill_id", sorted(item_factories()))
def test_same_seed_gives_same_item(skill_id: str) -> None:
    for seed in (0, 1, 12345, 2**31 - 1):
        first, second = build_item(skill_id, seed), build_item(skill_id, seed)
        assert first == second
        assert parse_generated_id(first.id) == (skill_id, seed)
        assert first.seed == seed


@pytest.mark.parametrize("skill_id", sorted(item_factories()))
def test_correct_option_position_varies(skill_id: str) -> None:
    positions = set()
    for seed in range(40):
        item = build_item(skill_id, seed)
        positions.add([opt.id for opt in item.options].index(item.correct_option_id))
    assert len(positions) > 1


def test_generated_items_carry_generator_metadata() -> None:
    item = build_item("N05", 3)
    assert item.fluency and item.language_load == "none"
    assert item.i18n_review == {"de": "machine", "uk": "machine"}
    assert item.band == get_generator("N05").band


def test_parse_generated_id_rejects_static_ids() -> None:
    assert parse_generated_id("Q-N04") is None
    assert parse_generated_id("G-N04-x") is None


# --- Named buggy procedures (examples from the content guide) ------------------


def test_add_num_add_den() -> None:
    assert frac.add_num_add_den(FracLit(1, 2), FracLit(1, 3)) == FracLit(2, 5)


def test_add_num_mult_den() -> None:
    assert frac.add_num_mult_den(FracLit(1, 2), FracLit(1, 3)) == FracLit(2, 6)


def test_smaller_from_larger() -> None:
    assert whole.smaller_from_larger(62, 38) == 36


def test_no_reduce_after_borrow() -> None:
    assert whole.no_reduce_after_borrow(62, 38) == 34


def test_forgot_carry() -> None:
    assert whole.forgot_carry(47, 38) == 75


def test_percent_procedures() -> None:
    assert frac.percent_as_number(25, 80) == 25
    assert frac.divides_by_percent_number(25, 80) == Fraction(16, 5)
    assert frac.subtracts_percent(25, 80) == 55


def test_additive_not_multiplicative() -> None:
    assert ratio.additive_scaling(2, 3, 9) == 8
    assert ratio.additive_scaling(Fraction(9, 2), 3, 7) == Fraction(17, 2)


def test_forgot_unit_rate() -> None:
    assert ratio.multiplies_by_target(Fraction(9, 2), 7) == Fraction(63, 2)


def test_equals_as_operator_and_adds_all() -> None:
    assert ratio.equals_as_operator(8, 4, 5) == 12
    assert ratio.adds_all_numbers(8, 4, 5) == 17


def test_decimal_and_fraction_comparison_bugs() -> None:
    options = [Fraction(4, 10), Fraction(35, 100), Fraction(7, 100)]
    assert frac.longer_decimal_is_larger(options) == Fraction(35, 100)
    assert frac.ignores_placeholder_zero(options) == Fraction(7, 100)
    fractions = [FracLit(1, 3), FracLit(1, 6), FracLit(2, 5)]
    assert frac.picks_largest_denominator(fractions) == FracLit(1, 6)
    assert frac.picks_largest_numerator(fractions) == FracLit(2, 5)


def test_place_value_procedures() -> None:
    assert whole.digit_value_as_face(4, 1) == 4
    assert whole.place_value_slip(4, 1) == 400


def test_real_content_needs_the_generators_for_keystones() -> None:
    with pytest.raises(ContentError, match="active keystone N02 has fewer than 2"):
        load_content(generators={})
