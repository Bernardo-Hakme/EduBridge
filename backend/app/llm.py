"""Optional teacher explanation with an offline template fallback.

Purpose:
    Turn a structured result summary into a short paragraph for the tutor.
    The template works with no network and is always computed. If
    ``LLM_ENABLED=true``, Claude may rephrase it; any failure (SDK not
    installed, no credentials, timeout, API error, refusal, empty text) falls
    back to the template.

Privacy and scope:
    The input is only skill names, short translated misconception summaries
    and counts. It
    never contains student IDs, aliases, session IDs or answers. The LLM never
    grades answers or chooses questions.

Dependency:
    The ``anthropic`` SDK is optional (``pip install -r requirements-llm.txt``)
    and imported only when the LLM is enabled.
"""

import json
import logging
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field

from app.config import settings

logger = logging.getLogger(__name__)

LLM_TIMEOUT_SECONDS = 3.0
LLM_MAX_TOKENS = 1024  # a few sentences; also keeps the call inside the timeout
LANGUAGE_NAMES = {"en": "English", "de": "German", "uk": "Ukrainian"}
SYSTEM_PROMPT = (
    "You help a volunteer tutor understand a short maths diagnostic taken by a "
    "child whose schooling was interrupted. Rewrite the draft explanation you "
    "are given into at most four plain sentences in {language}. Use only the "
    "facts in the JSON: skill names, plan order, misconception descriptions and "
    "counts. Do not add facts, scores, grades or advice that is not implied by "
    "them, and do not guess at the child's background. Keep the closing "
    "reminder that these are suggestions to confirm with the learner."
)


class LLMUnavailable(RuntimeError):
    """Raised when the optional LLM cannot produce an explanation."""


@dataclass(frozen=True)
class ExplanationInput:
    """Structured, non-identifying summary of one result.

    Attributes:
        lang: Language for the explanation.
        root_causes: Skill names of the root-cause gaps.
        plan: ``(skill name, reason code, suggested practice)`` in plan order.
        misconceptions: ``(description, count)`` pairs.
        unverified: Skill names left unchecked when the run stopped early.
        questions_asked: Number of answered questions.
        language_flag_skills: Skills where only the verbal item failed.
    """

    lang: str
    root_causes: list[str]
    plan: list[tuple[str, str, int]]
    misconceptions: list[tuple[str, int]]
    unverified: list[str] = field(default_factory=list)
    questions_asked: int = 0
    language_flag_skills: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ExplanationText:
    """An explanation and whether it came from the template or the LLM."""

    text: str
    source: str  # "template" or "llm"


TEMPLATES = {
    "en": {
        "root": "Start with {skills}: this is where the gaps begin; the skills "
        "underneath look secure.",
        "no_root": "No skill could be pinned down as the root cause yet.",
        "no_gaps": "No gaps were found in the skills that were checked "
        "({count} questions).",
        "then": "After that, continue with {skills}, in this order.",
        "errors": "Most frequent error patterns: {items}.",
        "more": "and {count} more (see the plan below)",
        "and": "and",
        "quote": "“{name}”",
        "unverified": "Not checked yet because the question limit was reached: "
        "{skills}.",
        "language": "In {skills} the number version was solved but the word "
        "version was not, so reading may be the barrier rather than maths.",
        "close": "These are suggestions from a short automated check; please "
        "confirm them with the learner.",
        "times": "{count}×",
    },
    "de": {
        "root": "Beginnen Sie mit {skills}: Hier beginnen die Lücken; die "
        "Grundlagen darunter wirken sicher.",
        "no_root": "Eine eindeutige Ursache ließ sich noch nicht bestimmen.",
        "no_gaps": "In den geprüften Fähigkeiten wurden keine Lücken gefunden "
        "({count} Fragen).",
        "then": "Danach weiter mit {skills}, in dieser Reihenfolge.",
        "errors": "Häufigste Fehlermuster: {items}.",
        "more": "und {count} weitere (siehe Plan unten)",
        "and": "und",
        "quote": "„{name}“",
        "unverified": "Noch nicht geprüft, weil die Fragenzahl erreicht war: {skills}.",
        "language": "Bei {skills} wurde die Rechenaufgabe gelöst, die "
        "Textaufgabe aber nicht; eventuell ist das Lesen die Hürde, nicht die "
        "Mathematik.",
        "close": "Das sind Vorschläge aus einer kurzen automatischen Prüfung; "
        "bitte im Gespräch mit dem Kind bestätigen.",
        "times": "{count}×",
    },
    "uk": {
        "root": "Почніть з {skills}: саме тут починаються прогалини, а базові "
        "вміння під ними виглядають засвоєними.",
        "no_root": "Першопричину поки що не вдалося визначити.",
        "no_gaps": "У перевірених уміннях прогалин не виявлено ({count} запитань).",
        "then": "Потім продовжуйте з {skills}, у такому порядку.",
        "errors": "Найчастіші типові помилки: {items}.",
        "more": "і ще {count} (див. план нижче)",
        "and": "і",
        "quote": "«{name}»",
        "quote_inner": "„{name}“",  # for names that already contain « »
        "unverified": "Ще не перевірено, бо досягнуто ліміту запитань: {skills}.",
        "language": "У {skills} числовий варіант розв'язано, а текстовий — ні, "
        "тож перешкодою може бути читання, а не математика.",
        "close": "Це лише пропозиції короткої автоматичної перевірки; будь "
        "ласка, підтвердіть їх у розмові з дитиною.",
        "times": "{count}×",
    },
}


MAX_ERROR_PATTERNS = 2  # the full list is in the plan below the explanation


def _skill_list(names: list[str], texts: Mapping[str, str]) -> str:
    """Quote each skill name and join them, the last two with "and".

    Skill names can contain commas, so plain comma lists are ambiguous.
    """
    quoted = [
        texts[
            "quote_inner" if "«" in name and "quote_inner" in texts else "quote"
        ].format(name=name)
        for name in names
    ]
    if len(quoted) <= 1:
        return "".join(quoted)
    return f"{', '.join(quoted[:-1])} {texts['and']} {quoted[-1]}"


def template_explanation(data: ExplanationInput) -> str:
    """Build the offline explanation from the plan and misconceptions.

    Args:
        data: Structured summary.

    Returns:
        str: A short paragraph in ``data.lang`` (English if no template).
    """
    texts = TEMPLATES.get(data.lang, TEMPLATES["en"])
    sentences = []
    if not data.plan:
        sentences.append(texts["no_gaps"].format(count=data.questions_asked))
    elif data.root_causes:
        sentences.append(
            texts["root"].format(skills=_skill_list(data.root_causes, texts))
        )
    else:
        sentences.append(texts["no_root"])
    later = [name for name, _, _ in data.plan if name not in data.root_causes]
    if later:
        sentences.append(texts["then"].format(skills=_skill_list(later, texts)))
    if data.misconceptions:
        ranked = sorted(data.misconceptions, key=lambda pair: -pair[1])
        items = "; ".join(
            f"{description.rstrip('.')} ({texts['times'].format(count=count)})"
            for description, count in ranked[:MAX_ERROR_PATTERNS]
        )
        hidden = len(ranked) - MAX_ERROR_PATTERNS
        if hidden > 0:
            items += "; " + texts["more"].format(count=hidden)
        sentences.append(texts["errors"].format(items=items))
    if data.unverified:
        sentences.append(
            texts["unverified"].format(skills=_skill_list(data.unverified, texts))
        )
    if data.language_flag_skills:
        sentences.append(
            texts["language"].format(
                skills=_skill_list(data.language_flag_skills, texts)
            )
        )
    sentences.append(texts["close"])
    return " ".join(sentences)


def _request_llm(
    data: ExplanationInput, draft: str, system_prompt: str = SYSTEM_PROMPT
) -> str:
    """Ask Claude to rephrase ``draft``; raise :class:`LLMUnavailable` on failure.

    One request, 3 second timeout, no retries. Server-side refusal fallbacks
    are enabled, and a refusal still falls back to the template.
    """
    try:
        import anthropic
    except ImportError as error:
        raise LLMUnavailable("anthropic SDK not installed") from error

    payload = {"draft": draft, **asdict(data)}
    client = anthropic.Anthropic(
        api_key=settings.llm_api_key or None,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=0,
    )
    language = LANGUAGE_NAMES.get(data.lang, "English")
    try:
        response = client.beta.messages.create(
            model=settings.llm_model,
            max_tokens=LLM_MAX_TOKENS,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            system=system_prompt.format(language=language),
            messages=[
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}
            ],
        )
    except anthropic.APITimeoutError as error:
        raise LLMUnavailable("timeout") from error
    except anthropic.APIConnectionError as error:
        raise LLMUnavailable("connection error") from error
    except anthropic.APIStatusError as error:
        raise LLMUnavailable(f"API status {error.status_code}") from error
    if response.stop_reason == "refusal":
        raise LLMUnavailable("refusal")
    text = "".join(
        block.text for block in response.content if block.type == "text"
    ).strip()
    if not text:
        raise LLMUnavailable("empty response")
    return text


def teacher_explanation(data: ExplanationInput) -> ExplanationText:
    """Return the explanation: LLM text if enabled and working, else template.

    Args:
        data: Structured, non-identifying summary.

    Returns:
        ExplanationText: Text plus ``source`` (``template`` or ``llm``).
    """
    draft = template_explanation(data)
    if not settings.llm_enabled:
        return ExplanationText(draft, "template")
    try:
        return ExplanationText(_request_llm(data, draft), "llm")
    except LLMUnavailable as error:
        logger.info("Teacher explanation uses the template: %s", error)
        return ExplanationText(draft, "template")


BRIEF_SYSTEM_PROMPT = (
    "You help a volunteer tutor prepare the next session with a child whose "
    "schooling was interrupted. Rewrite the draft coaching note you are given "
    "into two or three warm, practical sentences in {language} that tell the "
    "tutor how to approach the session. Use only the facts in the JSON (skill "
    "names, plan order, misconception descriptions, counts). Do not add scores, "
    "grades, new activities or guesses about the child's background."
)

BRIEF_TEMPLATES = {
    "en": {
        "focus": "In this {minutes}-minute session, focus on {skills}.",
        "none": "No gaps were found; use the {minutes} minutes to consolidate "
        "and try slightly harder tasks.",
        "start": "Start with something the learner can already do, keep the "
        "pace calm, and ask them to explain their thinking aloud.",
        "errors": "Watch for: {items}.",
    },
    "de": {
        "focus": "Konzentrieren Sie sich in dieser {minutes}-Minuten-Einheit auf "
        "{skills}.",
        "none": "Es wurden keine Lücken gefunden; nutzen Sie die {minutes} "
        "Minuten zum Festigen und für etwas schwierigere Aufgaben.",
        "start": "Beginnen Sie mit etwas, das das Kind schon kann, bleiben Sie "
        "ruhig im Tempo und lassen Sie es seine Überlegungen laut erklären.",
        "errors": "Achten Sie auf: {items}.",
    },
    "uk": {
        "focus": "У цьому {minutes}-хвилинному занятті зосередьтеся на: {skills}.",
        "none": "Прогалин не виявлено; використайте {minutes} хвилин, щоб "
        "закріпити матеріал і спробувати трохи складніші завдання.",
        "start": "Почніть з того, що дитина вже вміє, тримайте спокійний темп "
        "і просіть пояснювати свої міркування вголос.",
        "errors": "Зверніть увагу на: {items}.",
    },
}


def template_brief_note(data: ExplanationInput, minutes: int, focus: list[str]) -> str:
    """Build the offline coaching note for a session brief.

    Args:
        data: Structured, non-identifying summary of the result.
        minutes: Planned session length.
        focus: Names of the skills the session focuses on.

    Returns:
        str: Two or three sentences in ``data.lang`` (English if no template).
    """
    texts = BRIEF_TEMPLATES.get(data.lang, BRIEF_TEMPLATES["en"])
    sentences = [
        texts["focus"].format(minutes=minutes, skills=", ".join(focus))
        if focus
        else texts["none"].format(minutes=minutes),
        texts["start"],
    ]
    if data.misconceptions:
        items = "; ".join(description for description, _ in data.misconceptions[:2])
        sentences.append(texts["errors"].format(items=items))
    return " ".join(sentences)


def brief_note(
    data: ExplanationInput, minutes: int, focus: list[str]
) -> ExplanationText:
    """Return the brief's coaching note: LLM text if enabled, else template.

    Same rules as :func:`teacher_explanation`: names and counts only, short
    timeout, template on any failure.
    """
    draft = template_brief_note(data, minutes, focus)
    if not settings.llm_enabled:
        return ExplanationText(draft, "template")
    try:
        return ExplanationText(_request_llm(data, draft, BRIEF_SYSTEM_PROMPT), "llm")
    except LLMUnavailable as error:
        logger.info("Session brief note uses the template: %s", error)
        return ExplanationText(draft, "template")
