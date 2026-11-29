"""Tutor session brief: a timed plan for the next tutoring session.

Purpose:
    Turn a finished diagnostic into a ready-to-use plan for the next session:
    a warm-up on a secure prerequisite, then for each focus skill (root causes
    first) an "explain" block using the tutor explanation of the most frequent
    misconception and a "practice" block, then an exit check with freshly
    generated questions and their answers. Everything is deterministic and
    built from stored data; only the short coaching note may be rephrased by
    the optional LLM (with template fallback).

Timing:
    ``minutes`` is split as warm-up (5, or 3 under 20 minutes), exit check
    (same), and the rest across up to three focus skills (one under 20
    minutes left, two under 40), each 40% explain and 60% practice. Blocks add
    up to exactly ``minutes``.
"""

import json
from typing import Any

from app.content.loader import Content
from app.content.registry import build_item
from app.engine.adaptive import KNOWN_MASTERED, derive_seed, resolve_item
from app.engine.graph import SkillGraph
from app.engine.planner import build_plan, misconception_summary, skill_name
from app.i18n import pick
from app.llm import ExplanationInput, brief_note
from app.models import Answer, Student, TestSession
from app.schemas import (
    BriefBlock,
    CheckQuestion,
    Explanation,
    SessionBriefResponse,
    SkillRef,
)

CHECK_QUESTIONS_PER_SKILL = 2
SEED_ATTEMPTS = 20

TEXTS = {
    "en": {
        "warm_up": "Warm-up: {skill}",
        "warm_up_text": "A few quick tasks on {skill}, which the learner already "
        "masters. Starting with success builds confidence.",
        "warm_up_none": "Warm-up",
        "warm_up_none_text": "A short chat about everyday maths (shopping, "
        "cooking, time) to settle in.",
        "teach": "Explain: {skill}",
        "teach_generic": "Show one example with objects or a drawing, then let "
        "the learner explain it back in their own words.",
        "practice": "Practice: {skill}",
        "practice_text": "About {n} short tasks: work through the first ones "
        "together, then let the learner try alone and say each step aloud.",
        "check": "Exit check",
        "check_text": "A few quick questions on today's skills (answers below). "
        "Do not correct during the check; note what happens for next time.",
        "check_none": "Ask the learner to solve and explain one new example "
        "aloud, and note whether today's idea stuck.",
        "extend": "Consolidate and extend",
        "extend_text": "No gaps were found in the skills checked. Mix tasks "
        "from the skills the learner masters and try a few slightly harder ones.",
        "language": "Reading may be a barrier in {skills}: read word problems "
        "aloud or start from the number version.",
        "unverified": "Not checked yet (question limit reached): {skills}. "
        "Consider a short follow-up diagnostic.",
        "simulated": "Simulated learner: this brief is for demonstration only.",
        "floor": "Gaps reach below band {band}; the foundations were not fully "
        "checked. Start with a short foundations diagnostic.",
        "streak": "The diagnostic stopped after many wrong answers in a row to "
        "avoid frustration; keep the next session short and encouraging.",
    },
    "de": {
        "warm_up": "Aufwärmen: {skill}",
        "warm_up_text": "Ein paar kurze Aufgaben zu {skill}, das das Kind schon "
        "beherrscht. Ein Einstieg mit Erfolg stärkt das Selbstvertrauen.",
        "warm_up_none": "Aufwärmen",
        "warm_up_none_text": "Ein kurzes Gespräch über Alltagsmathematik "
        "(Einkaufen, Kochen, Uhrzeit) zum Ankommen.",
        "teach": "Erklären: {skill}",
        "teach_generic": "Zeigen Sie ein Beispiel mit Material oder einer "
        "Zeichnung und lassen Sie das Kind es in eigenen Worten erklären.",
        "practice": "Üben: {skill}",
        "practice_text": "Etwa {n} kurze Aufgaben: die ersten gemeinsam lösen, "
        "dann das Kind allein rechnen und jeden Schritt laut sagen lassen.",
        "check": "Abschluss-Check",
        "check_text": "Ein paar kurze Fragen zu den heutigen Themen (Lösungen "
        "unten). Während des Checks nicht korrigieren; notieren Sie, was auffällt.",
        "check_none": "Lassen Sie das Kind ein neues Beispiel lösen und laut "
        "erklären, und notieren Sie, ob die Idee sitzt.",
        "extend": "Festigen und erweitern",
        "extend_text": "In den geprüften Fähigkeiten wurden keine Lücken "
        "gefunden. Mischen Sie Aufgaben aus beherrschten Bereichen und "
        "probieren Sie einige etwas schwierigere.",
        "language": "Bei {skills} könnte das Lesen eine Hürde sein: "
        "Textaufgaben vorlesen oder mit der Rechenaufgabe beginnen.",
        "unverified": "Noch nicht geprüft (Fragenzahl erreicht): {skills}. "
        "Eine kurze Nachdiagnose ist sinnvoll.",
        "simulated": "Simuliertes Kind: Dieser Plan dient nur zur Demonstration.",
        "floor": "Die Lücken reichen unter Stufe {band}; die Grundlagen wurden "
        "nicht vollständig geprüft. Beginnen Sie mit einer kurzen Grundlagendiagnose.",
        "streak": "Die Diagnose wurde nach vielen falschen Antworten in Folge "
        "beendet, um Frust zu vermeiden; halten Sie die nächste Einheit kurz und "
        "ermutigend.",
    },
    "uk": {
        "warm_up": "Розминка: {skill}",
        "warm_up_text": "Кілька коротких завдань на тему «{skill}», яку дитина "
        "вже засвоїла. Початок з успіху додає впевненості.",
        "warm_up_none": "Розминка",
        "warm_up_none_text": "Коротка розмова про математику в житті (покупки, "
        "кулінарія, час), щоб налаштуватися.",
        "teach": "Пояснення: {skill}",
        "teach_generic": "Покажіть один приклад на предметах або малюнку, а "
        "потім попросіть дитину пояснити його своїми словами.",
        "practice": "Практика: {skill}",
        "practice_text": "Близько {n} коротких завдань: перші розв'яжіть разом, "
        "потім дитина працює сама й називає кожен крок уголос.",
        "check": "Підсумкова перевірка",
        "check_text": "Кілька коротких запитань на сьогоднішні теми (відповіді "
        "нижче). Не виправляйте під час перевірки; занотуйте, що помітили.",
        "check_none": "Попросіть дитину розв'язати й пояснити вголос один "
        "новий приклад і занотуйте, чи засвоєно ідею.",
        "extend": "Закріплення й розширення",
        "extend_text": "У перевірених уміннях прогалин не виявлено. Поєднуйте "
        "завдання із засвоєних тем і спробуйте кілька трохи складніших.",
        "language": "У темах {skills} перешкодою може бути читання: читайте "
        "текстові задачі вголос або починайте з числового варіанту.",
        "unverified": "Ще не перевірено (досягнуто ліміту запитань): {skills}. "
        "Варто провести коротку додаткову діагностику.",
        "simulated": "Симульований учень: цей план лише для демонстрації.",
        "floor": "Прогалини сягають нижче рівня {band}; основи перевірено не "
        "повністю. Почніть з короткої діагностики основ.",
        "streak": "Діагностику зупинено після багатьох неправильних відповідей "
        "поспіль, щоб уникнути розчарування; зробіть наступне заняття коротким і "
        "підбадьорливим.",
    },
}


def _split(minutes: int, focus_count: int) -> tuple[int, list[tuple[int, int]], int]:
    """Return (warm-up, [(explain, practice) per focus skill], check) minutes."""
    edge = 3 if minutes < 20 else 5
    rest = minutes - 2 * edge
    if focus_count == 0:
        return edge, [], minutes - edge
    per_skill = [rest // focus_count] * focus_count
    per_skill[-1] += rest - sum(per_skill)
    pairs = [(round(total * 0.4), total - round(total * 0.4)) for total in per_skill]
    return edge, pairs, edge


def focus_count_for(minutes: int, gaps: int) -> int:
    """Return how many skills fit into a session of ``minutes``."""
    edge = 3 if minutes < 20 else 5
    rest = minutes - 2 * edge
    limit = 1 if rest < 20 else 2 if rest < 40 else 3
    return min(limit, gaps)


def _warm_up_skill(
    graph: SkillGraph, states: dict[str, Any], focus_skill: str | None
) -> str | None:
    """Return the closest secure prerequisite of the first focus skill."""
    if focus_skill is None:
        return None
    secure = [
        skill_id
        for skill_id in graph.prerequisites(focus_skill, transitive=True)
        if states.get(skill_id, {}).get("status") in KNOWN_MASTERED
    ]
    if not secure:
        return None
    return max(secure, key=lambda s: (graph.depth[s], graph.index[s]))


def _check_questions(
    content: Content,
    session_id: str,
    skill_id: str,
    served: set[tuple[str, tuple[str, ...]]],
    lang: str,
) -> list[CheckQuestion]:
    """Return fresh generated questions (with answers) for ``skill_id``."""
    if skill_id not in content.generators:
        return []
    questions: list[CheckQuestion] = []
    for attempt in range(SEED_ATTEMPTS):
        if len(questions) == CHECK_QUESTIONS_PER_SKILL:
            break
        item = build_item(skill_id, derive_seed(session_id, "brief", skill_id, attempt))
        if item.signature() in served:
            continue
        served.add(item.signature())
        correct = item.option(item.correct_option_id)
        questions.append(
            CheckQuestion(
                skill_id=skill_id,
                item_id=item.id,
                stem=pick(item.stem_i18n, lang, item.i18n_review)[0],
                options=[
                    pick(option.text_i18n, lang, item.i18n_review)[0]
                    for option in item.options
                ],
                answer=pick(correct.text_i18n, lang, item.i18n_review)[0],
            )
        )
    return questions


def build_brief(
    content: Content,
    session: TestSession,
    student: Student,
    answers: list[Answer],
    lang: str,
    region: str | None,
    minutes: int,
) -> SessionBriefResponse:
    """Return the tutor session brief for a finished session.

    Args:
        content: Validated content.
        session: Finished session with ``result_json``.
        student: The learner (only the alias is shown, to the tutor).
        answers: The session's answers (to avoid reusing test questions).
        lang: Tutor's language.
        region: Cohort country for resources.
        minutes: Planned session length (15-90).

    Returns:
        SessionBriefResponse: Timed blocks, check questions and notes.
    """
    texts = TEXTS.get(lang, TEXTS["en"])
    result: dict[str, Any] = json.loads(session.result_json or "{}")
    graph = SkillGraph.from_skills(content.active_skills())
    plan = build_plan(
        content, result, lang, learner_lang=session.ui_lang, region=region
    )
    focus_steps = plan[: focus_count_for(minutes, len(plan))]
    warm, pairs, check = _split(minutes, len(focus_steps))
    states = result["skill_states"]

    blocks: list[BriefBlock] = []
    warm_skill = _warm_up_skill(
        graph, states, focus_steps[0]["skill_id"] if focus_steps else None
    )
    if warm_skill:
        name = skill_name(content, warm_skill, lang)
        blocks.append(
            BriefBlock(
                kind="warm_up",
                minutes=warm,
                title=texts["warm_up"].format(skill=name),
                instructions=texts["warm_up_text"].format(skill=name),
                skill_id=warm_skill,
                skill_name=name,
            )
        )
    else:
        blocks.append(
            BriefBlock(
                kind="warm_up",
                minutes=warm,
                title=texts["warm_up_none"],
                instructions=texts["warm_up_none_text"],
            )
        )

    served = set()
    for answer in answers:
        item = resolve_item(content, answer.item_id)
        if item is not None:
            served.add(item.signature())
    check_questions: list[CheckQuestion] = []
    for step, (explain_minutes, practice_minutes) in zip(
        focus_steps, pairs, strict=True
    ):
        skill_id, name = step["skill_id"], step["name"]
        top = step["observed_misconceptions"][:1]
        note = top[0]["tutor_explanation"] if top else None
        blocks.append(
            BriefBlock(
                kind="explain",
                minutes=explain_minutes,
                title=texts["teach"].format(skill=name),
                instructions=note or texts["teach_generic"],
                skill_id=skill_id,
                skill_name=name,
                misconceptions=[entry["description"] for entry in top],
                ai_drafted=bool(note),
            )
        )
        blocks.append(
            BriefBlock(
                kind="practice",
                minutes=practice_minutes,
                title=texts["practice"].format(skill=name),
                instructions=texts["practice_text"].format(
                    n=step["suggested_practice"]
                ),
                skill_id=skill_id,
                skill_name=name,
                resources=step["resources"],
            )
        )
        check_questions += _check_questions(content, session.id, skill_id, served, lang)

    if not focus_steps:
        blocks.append(
            BriefBlock(
                kind="extend",
                minutes=check,
                title=texts["extend"],
                instructions=texts["extend_text"],
            )
        )
    else:
        blocks.append(
            BriefBlock(
                kind="check",
                minutes=check,
                title=texts["check"],
                instructions=texts["check_text"]
                if check_questions
                else texts["check_none"],
            )
        )

    notes = []
    if result["is_simulated"]:
        notes.append(texts["simulated"])
    flagged = [
        skill_name(content, f["skill_id"], lang) for f in result["language_flags"]
    ]
    if flagged:
        notes.append(texts["language"].format(skills=", ".join(flagged)))
    unverified = [skill_name(content, s, lang) for s in result["unverified"]]
    if unverified:
        notes.append(texts["unverified"].format(skills=", ".join(unverified)))
    if result.get("floor_reached"):
        notes.append(texts["floor"].format(band=result["floor_band"]))
    if result.get("stopped_reason") == "wrong_streak":
        notes.append(texts["streak"])

    focus = [SkillRef(skill_id=s["skill_id"], name=s["name"]) for s in focus_steps]
    later = [
        SkillRef(skill_id=s["skill_id"], name=s["name"])
        for s in plan[len(focus_steps) :]
    ]
    misconceptions = [
        (misconception_summary(content, m, lang), count)
        for m, count in result["misconception_counts"].items()
    ]
    note = brief_note(
        ExplanationInput(
            lang=lang,
            root_causes=[skill_name(content, s, lang) for s in result["root_causes"]],
            plan=[
                (s["name"], s["reason"]["code"], s["suggested_practice"]) for s in plan
            ],
            misconceptions=sorted(misconceptions, key=lambda pair: -pair[1]),
            unverified=unverified,
            questions_asked=result["questions_asked"],
            language_flag_skills=flagged,
        ),
        minutes,
        [ref.name for ref in focus],
    )
    used_lang = lang if lang in TEXTS else "en"
    return SessionBriefResponse(
        session_id=session.id,
        student_alias=student.alias,
        is_simulated=result["is_simulated"],
        lang=used_lang,
        translation="source" if used_lang == "en" else "machine",
        region=region,
        minutes=minutes,
        focus=focus,
        later=later,
        blocks=blocks,
        check_questions=check_questions,
        notes=notes,
        coach_note=Explanation(text=note.text, source=note.source),
    )
