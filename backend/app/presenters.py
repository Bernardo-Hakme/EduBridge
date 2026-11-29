"""Turn engine and content objects into client-safe API payloads.

Every function that builds a student-facing payload lives here, so the rule
"no answer keys, no correctness, no misconception IDs" is checked in one place.
"""

import json
from typing import Any

from app.content.loader import Content
from app.content.models import INTERNAL_RESOURCE_FIELDS, ItemDef, SkillDef
from app.engine.adaptive import DiagnosticRun, SkillStatus, resolve_item
from app.engine.planner import (
    build_plan,
    explanation,
    misconception_summary,
    observed_misconception,
    resources_for,
    skill_name,
)
from app.i18n import pick
from app.llm import ExplanationInput, teacher_explanation
from app.models import Answer, Student, TestSession
from app.schemas import (
    AnswerOption,
    AnswerReview,
    Explanation,
    GraphNodeState,
    LearnerTip,
    NextStep,
    NextStepsResponse,
    Question,
    QuestionType,
    Resource,
    Skill,
    SkillRef,
    StrandProgress,
    TutorResultResponse,
)

View = str  # "student" or "tutor"


def skill_out(skill: SkillDef, lang: str) -> Skill:
    """Return a graph node with its name in ``lang`` (English fallback)."""
    name, used, translation = pick(skill.name_i18n, lang, skill.i18n_review)
    return Skill(
        id=skill.id,
        name=name,
        name_lang=used,
        translation=translation,
        strand=skill.strand,
        nl_domain=skill.nl_domain,
        year_intro=skill.year_intro,
        band=skill.band,
        keystone=skill.keystone,
        active=skill.active,
        prerequisites=skill.prereqs,
    )


def question_out(item: ItemDef, session: TestSession, seq: int) -> Question:
    """Return the client-safe question in the session's language.

    Options come in the session's stored shuffled order and carry only an ID
    and a text. ``correct_option_id`` and misconception tags are never copied.
    """
    lang = session.ui_lang
    stem, used, translation = pick(item.stem_i18n, lang, item.i18n_review)
    options = None
    if item.type == "mc":
        order = json.loads(session.option_order_json or "[]") or [
            option.id for option in item.options
        ]
        by_id = {option.id: option for option in item.options}
        options = [
            AnswerOption(
                id=option_id,
                text=pick(by_id[option_id].text_i18n, used, item.i18n_review)[0],
            )
            for option_id in order
        ]
    return Question(
        item_id=item.id,
        skill_id=item.skill,
        seq=seq,
        type=QuestionType.MULTIPLE_CHOICE
        if item.type == "mc"
        else QuestionType.NUMERIC,
        stem=stem,
        options=options,
        lang=used,
        translation=translation,
        language_load=item.language_load,
        fluency=item.fluency,
        visual=item.visual,
    )


def graph_state(
    run: DiagnosticRun, current: ItemDef | None, view: View
) -> dict[str, GraphNodeState]:
    """Return the graph colouring for ``view``.

    The student view only distinguishes ``unknown``, ``probing`` (current
    skill) and ``assessed`` (tested at least once), so colours never reveal
    whether an answer was right. The tutor view shows full engine states.
    """
    states = run.assessments(final=current is None)
    result: dict[str, GraphNodeState] = {}
    for skill_id, state in states.items():
        if current is not None and skill_id == current.skill:
            result[skill_id] = GraphNodeState.PROBING
        elif view == "student":
            result[skill_id] = (
                GraphNodeState.ASSESSED if state.n_items else GraphNodeState.UNKNOWN
            )
        else:
            result[skill_id] = GraphNodeState(state.status.value)
    return result


def _ref(content: Content, skill_id: str | None, lang: str) -> SkillRef | None:
    if skill_id is None:
        return None
    return SkillRef(skill_id=skill_id, name=skill_name(content, skill_id, lang))


def _refs(content: Content, skill_ids: list[str], lang: str) -> list[SkillRef]:
    return [SkillRef(skill_id=s, name=skill_name(content, s, lang)) for s in skill_ids]


def resources_out(
    content: Content,
    skill_id: str,
    lang: str,
    region: str | None = None,
    audience: str | None = None,
) -> list[Resource]:
    """Return ranked verified resources (see ``planner.resources_for``)."""
    return [
        Resource(**resource.model_dump(exclude=INTERNAL_RESOURCE_FIELDS))
        for resource in resources_for(content, skill_id, lang, region, audience)
    ]


def answer_reviews(
    content: Content, answers: list[Answer], lang: str
) -> list[AnswerReview]:
    """Return each answered question with the learner's choice and the key.

    Tutor view of finished sessions only. Items that no longer exist in the
    content are shown with a placeholder stem.
    """
    reviews = []
    for answer in answers:
        item = resolve_item(content, answer.item_id)
        misconception = (
            content.misconceptions.get(answer.misconception_id)
            if answer.misconception_id
            else None
        )
        if item is None:
            stem, chosen_text, correct_text = "(item no longer in content)", None, "?"
        else:
            stem = pick(item.stem_i18n, lang, item.i18n_review)[0]
            chosen = item.option(answer.chosen_option_id or "")
            chosen_text = (
                pick(chosen.text_i18n, lang, item.i18n_review)[0]
                if chosen
                else answer.numeric_answer
            )
            correct = item.option(item.correct_option_id)
            correct_text = pick(correct.text_i18n, lang, item.i18n_review)[0]
        reviews.append(
            AnswerReview(
                seq=answer.seq,
                item_id=answer.item_id,
                skill_id=answer.skill_id,
                skill_name=skill_name(content, answer.skill_id, lang),
                stem=stem,
                chosen_option_id=answer.chosen_option_id,
                chosen_text=chosen_text,
                correct_text=correct_text,
                is_correct=answer.is_correct,
                misconception_id=answer.misconception_id,
                misconception_description=(
                    misconception_summary(content, answer.misconception_id, lang)
                    if misconception and answer.misconception_id
                    else None
                ),
            )
        )
    return reviews


def tutor_result(
    content: Content,
    session: TestSession,
    student: Student,
    lang: str,
    region: str | None = None,
    answers: list[Answer] | None = None,
) -> TutorResultResponse:
    """Return the tutor view of a finished session's stored result.

    Names, reasons and tutor resources use ``lang``; learner resources use the
    session's language. ``region`` (the cohort's country) ranks local
    resources first.
    """
    result: dict[str, Any] = json.loads(session.result_json or "{}")
    plan = build_plan(
        content, result, lang, learner_lang=session.ui_lang, region=region
    )
    misconceptions = [
        observed_misconception(content, misconception_id, count, lang)
        for misconception_id, count in result["misconception_counts"].items()
    ]
    skill_states = [
        {"skill_id": skill_id, "name": skill_name(content, skill_id, lang), **state}
        for skill_id, state in result["skill_states"].items()
    ]
    explanation = teacher_explanation(
        ExplanationInput(
            lang=lang,
            root_causes=[skill_name(content, s, lang) for s in result["root_causes"]],
            plan=[
                (step["name"], step["reason"]["code"], step["suggested_practice"])
                for step in plan
            ],
            misconceptions=sorted(
                ((m["description"], m["count"]) for m in misconceptions),
                key=lambda pair: -pair[1],
            ),
            unverified=[skill_name(content, s, lang) for s in result["unverified"]],
            questions_asked=result["questions_asked"],
            language_flag_skills=[
                skill_name(content, flag["skill_id"], lang)
                for flag in result["language_flags"]
            ],
        )
    )
    return TutorResultResponse(
        session_id=session.id,
        student_alias=student.alias,
        is_simulated=result["is_simulated"],
        content_version=result["content_version"],
        engine_version=result["engine_version"],
        lang=lang,
        region=region,
        questions_asked=result["questions_asked"],
        stopped_reason=result["stopped_reason"],
        root_causes=_refs(content, result["root_causes"], lang),
        plan=plan,
        blocked=_refs(content, result["blocked"], lang),
        unverified=_refs(content, result["unverified"], lang),
        floor_reached=result.get("floor_reached", False),
        floor_band=result.get("floor_band"),
        secure_up_to=[
            StrandProgress(
                strand=strand,
                secure=_ref(content, entry["secure"], lang),
                first_gap=_ref(content, entry["first_gap"], lang),
            )
            for strand, entry in result.get("secure_up_to", {}).items()
        ],
        misconceptions=misconceptions,
        skill_states=skill_states,
        answers=answer_reviews(content, answers or [], lang),
        language_flags=result["language_flags"],
        explanation=Explanation(text=explanation.text, source=explanation.source),
    )


NEXT_STEPS_MESSAGES = {
    "en": {
        "steps": "Thank you! Next, you will practise: {skills}.",
        "none": "Thank you! Your tutor will choose the next topic with you.",
    },
    "de": {
        "steps": "Danke! Als Nächstes übst du: {skills}.",
        "none": "Danke! Deine Lehrkraft sucht mit dir das nächste Thema aus.",
    },
    "uk": {
        "steps": "Дякуємо! Далі ти потренуєш: {skills}.",
        "none": "Дякуємо! Твій учитель разом з тобою обере наступну тему.",
    },
}
MAX_NEXT_STEPS = 2


MAX_TIPS_PER_STEP = 2


def learner_tips(
    content: Content, counts: dict[str, int], lang: str
) -> list[LearnerTip]:
    """Return friendly tips for the most frequent traps on one skill.

    Only the explanation text is sent: no misconception IDs, no counts and no
    test questions.
    """
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    tips = []
    for misconception_id, _ in ordered[:MAX_TIPS_PER_STEP]:
        text = explanation(content, misconception_id, "learner", lang)
        if text is not None:
            tips.append(LearnerTip(text=text[0], lang=text[1], translation=text[2]))
    return tips


def next_steps(
    content: Content, session: TestSession, lang: str, region: str | None = None
) -> NextStepsResponse:
    """Return the student view: up to two skills to practise, no scores.

    Each step carries learner resources in ``lang`` (English fallback), with
    resources for ``region`` first.
    """
    result = json.loads(session.result_json or "{}")
    skill_ids = [entry["skill_id"] for entry in result["gaps"]][:MAX_NEXT_STEPS]
    refs = _refs(content, skill_ids, lang)
    messages = NEXT_STEPS_MESSAGES.get(lang, NEXT_STEPS_MESSAGES["en"])
    message = (
        messages["steps"].format(skills=", ".join(ref.name for ref in refs))
        if refs
        else messages["none"]
    )
    by_skill = result.get("misconceptions_by_skill", {})
    steps = [
        NextStep(
            skill_id=ref.skill_id,
            name=ref.name,
            tips=learner_tips(content, by_skill.get(ref.skill_id, {}), lang),
            resources=resources_out(
                content, ref.skill_id, lang, region, audience="learner"
            ),
        )
        for ref in refs
    ]
    return NextStepsResponse(
        session_id=session.id,
        lang=lang,
        region=region,
        message=message,
        next_steps=steps,
    )


def heatmap_states(
    result_json: str | None,
) -> tuple[dict[str, str], list[str], bool | None]:
    """Return ``(states, root causes, is_simulated)`` from a stored result."""
    if not result_json:
        return {}, [], None
    result = json.loads(result_json)
    states = {
        skill_id: state["status"]
        for skill_id, state in result["skill_states"].items()
        if state["status"] != SkillStatus.UNKNOWN.value
    }
    return states, result["root_causes"], result["is_simulated"]
