"""Teacher explanation: offline template, optional LLM and its fallbacks."""

import sys
import types
from dataclasses import asdict, fields

import pytest

from app import llm
from app.config import settings
from app.llm import ExplanationInput, LLMUnavailable, teacher_explanation

DATA = ExplanationInput(
    lang="en",
    root_causes=["Division as sharing/grouping, fact families"],
    plan=[
        ("Division as sharing/grouping, fact families", "root_cause", 6),
        ("Unit fractions and equal partitioning", "blocked_by", 4),
    ],
    misconceptions=[("Picks the wrong operation.", 2)],
    questions_asked=16,
)


def test_template_is_used_when_llm_disabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_enabled", False)
    result = teacher_explanation(DATA)
    assert result.source == "template"
    assert "Start with “Division as sharing/grouping, fact families”:" in result.text
    assert "“Unit fractions and equal partitioning”" in result.text
    assert "Picks the wrong operation (2×)" in result.text


def test_skill_names_are_quoted_and_joined_with_and() -> None:
    data = ExplanationInput(
        **{**asdict(DATA), "root_causes": ["A, B", "C"], "lang": "de"}
    )
    assert "Beginnen Sie mit „A, B“ und „C“:" in llm.template_explanation(data)


def test_ukrainian_names_with_guillemets_get_inner_quotes() -> None:
    data = ExplanationInput(
        **{**asdict(DATA), "root_causes": ["«=» як рівність"], "lang": "uk"}
    )
    assert "Почніть з „«=» як рівність“:" in llm.template_explanation(data)


def test_only_the_most_frequent_error_patterns_are_named() -> None:
    data = ExplanationInput(
        **{
            **asdict(DATA),
            "misconceptions": [
                ("Rare", 1),
                ("Often", 5),
                ("Sometimes", 2),
                ("Once", 1),
            ],
        }
    )
    text = llm.template_explanation(data)
    assert (
        "Most frequent error patterns: Often (5×); Sometimes (2×); and 2 more" in text
    )
    assert "Rare" not in text and "Once" not in text


@pytest.mark.parametrize("lang", ["de", "uk", "xx"])
def test_template_works_in_every_language(lang: str) -> None:
    text = llm.template_explanation(ExplanationInput(**{**asdict(DATA), "lang": lang}))
    assert "Division as sharing/grouping" in text


def test_template_without_gaps() -> None:
    text = llm.template_explanation(
        ExplanationInput(
            lang="en", root_causes=[], plan=[], misconceptions=[], questions_asked=9
        )
    )
    assert text.startswith("No gaps were found") and "9 questions" in text


def test_input_holds_no_identifiers() -> None:
    names = {field.name for field in fields(ExplanationInput)}
    assert not names & {"student_id", "alias", "session_id", "cohort_id", "answers"}


def test_llm_text_is_used_when_enabled(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_enabled", True)
    monkeypatch.setattr(llm, "_request_llm", lambda data, draft: "LLM text")
    assert teacher_explanation(DATA) == llm.ExplanationText("LLM text", "llm")


def test_llm_failure_falls_back_to_template(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_enabled", True)

    def fail(data, draft):
        raise LLMUnavailable("timeout")

    monkeypatch.setattr(llm, "_request_llm", fail)
    result = teacher_explanation(DATA)
    assert result.source == "template" and result.text == llm.template_explanation(DATA)


def test_missing_sdk_falls_back_to_template(monkeypatch) -> None:
    monkeypatch.setattr(settings, "llm_enabled", True)
    monkeypatch.setitem(sys.modules, "anthropic", None)  # import raises ImportError
    assert teacher_explanation(DATA).source == "template"


def _fake_sdk(response=None, error_name: str | None = None):
    """A stand-in ``anthropic`` module recording how the client was used."""
    calls: dict = {}

    class APIConnectionError(Exception):
        pass

    class APITimeoutError(APIConnectionError):
        pass

    class APIStatusError(Exception):
        status_code = 500

    class Messages:
        def create(self, **kwargs):
            calls["create"] = kwargs
            if error_name is not None:
                raise getattr(module, error_name)("simulated failure")
            return response

    class Client:
        def __init__(self, **kwargs):
            calls["client"] = kwargs
            self.beta = types.SimpleNamespace(messages=Messages())

    module = types.SimpleNamespace(
        Anthropic=Client,
        APIConnectionError=APIConnectionError,
        APITimeoutError=APITimeoutError,
        APIStatusError=APIStatusError,
    )
    return module, calls


def _response(stop_reason: str, text: str):
    block = types.SimpleNamespace(type="text", text=text)
    return types.SimpleNamespace(stop_reason=stop_reason, content=[block])


def test_request_uses_short_timeout_and_no_identifiers(monkeypatch) -> None:
    module, calls = _fake_sdk(response=_response("end_turn", " Rephrased. "))
    monkeypatch.setitem(sys.modules, "anthropic", module)
    assert llm._request_llm(DATA, "draft") == "Rephrased."
    assert calls["client"]["timeout"] == 3.0 and calls["client"]["max_retries"] == 0
    request = calls["create"]
    assert request["model"] == settings.llm_model
    assert request["fallbacks"] == "default"
    content = request["messages"][0]["content"]
    assert "Division as sharing/grouping" in content and "student" not in content


def test_refusal_and_timeout_raise_unavailable(monkeypatch) -> None:
    module, _ = _fake_sdk(response=_response("refusal", "no"))
    monkeypatch.setitem(sys.modules, "anthropic", module)
    with pytest.raises(LLMUnavailable, match="refusal"):
        llm._request_llm(DATA, "draft")
    module, _ = _fake_sdk(error_name="APITimeoutError")
    monkeypatch.setitem(sys.modules, "anthropic", module)
    with pytest.raises(LLMUnavailable, match="timeout"):
        llm._request_llm(DATA, "draft")
