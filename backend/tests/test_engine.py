"""Adaptive engine: graph helpers, each rule, planner and a full session."""

import inspect
from collections.abc import Callable
from types import SimpleNamespace

import pytest

from app.content.loader import Content, load_content, parse_content
from app.content.models import ItemDef, ResourceDef
from app.engine.adaptive import (
    RULES_V1,
    RULES_V2,
    RULES_V2_0,
    DiagnosticRun,
    SkillStatus,
    replay,
    rules_for,
    start_band_for,
)
from app.engine.graph import GraphError, SkillGraph
from app.engine.planner import build_plan, resources_for

Learner = Callable[[ItemDef], bool]
FIXTURE_META = {"languages": ["en", "de", "uk"], "required_languages": ["en"]}

# --- Fixture content: A -> B -> C -> D -> E and A -> F ------------------------
#   keystones: A, C, D (three items each); B, E, F have one item.

SKILLS = {
    # id: (prereqs, band, keystone)
    "A": ([], 1, True),
    "B": (["A"], 1, False),
    "C": (["B"], 1, True),
    "D": (["C"], 2, True),
    "E": (["D"], 2, False),
    "F": (["A"], 2, False),
}


def _item(item_id: str, skill: str, n: int, **extra) -> dict:
    options = [
        {"id": f"{item_id}-o0", "text_i18n": {"en": str(n)}, "misconception": None},
        {"id": f"{item_id}-o1", "text_i18n": {"en": str(n + 1)}, "misconception": "M1"},
        {"id": f"{item_id}-o2", "text_i18n": {"en": str(n + 2)}, "misconception": None},
    ]
    item = {
        "id": item_id,
        "skill": skill,
        "type": "mc",
        "stem_i18n": {"en": f"{item_id} = ?"},
        "options": options,
        "correct_option_id": f"{item_id}-o0",
        "difficulty": 1,
        "anchor": False,
        "band": 1,
        "language_load": "none",
        "needs_translation": False,
    }
    item.update(extra)
    return item


def _content(
    keystone_items: int = 3,
    extra_items: list[dict] | None = None,
    other_items: int = 1,
) -> Content:
    skills = [
        {
            "id": skill_id,
            "name_i18n": {"en": f"Skill {skill_id}"},
            "strand": "number",
            "nl_domain": "Getallen",
            "year_intro": band * 2,
            "prereqs": prereqs,
            "keystone": keystone,
            "band": band,
            "tier": "mvp",
            "active": True,
        }
        for skill_id, (prereqs, band, keystone) in SKILLS.items()
    ]
    items = []
    for skill_id, (_, _, keystone) in SKILLS.items():
        for n in range(keystone_items if keystone else other_items):
            items.append(_item(f"Q{skill_id}{n}", skill_id, 10 * n))
    items.extend(extra_items or [])
    return parse_content(
        {"content_version": "", "meta": FIXTURE_META, "skills": skills},
        {"items": items},
        {
            "misconceptions": [
                {
                    "id": "M1",
                    "description": "Test misconception",
                    "learner_i18n": {"en": "Learner tip", "de": "Tipp"},
                    "tutor_i18n": {"en": "Tutor note", "de": "Hinweis"},
                    "i18n_review": {"en": "machine", "de": "machine"},
                }
            ]
        },
        {
            "resources": [
                {
                    "skill_id": "C",
                    "title": "C practice (en)",
                    "url": "https://example.org/c-en",
                    "language": "en",
                    "format": "worksheet",
                    "license": "CC BY 4.0",
                    "verified": True,
                    "last_checked": "2026-11-28",
                    "checked_by": "test",
                },
                {
                    "skill_id": "C",
                    "title": "C practice (de)",
                    "url": "https://example.org/c-de",
                    "language": "de",
                    "format": "worksheet",
                    "license": "CC BY 4.0",
                    "verified": True,
                    "last_checked": "2026-11-28",
                    "checked_by": "test",
                },
                {"skill_id": "C", "url": None, "todo": "unverified idea"},
            ]
        },
        check_version=False,
        enforce_keystone_items=keystone_items >= 2,
    )


def _run(
    learner: Learner, age_band: int = 3, max_questions: int = 24, content=None
) -> DiagnosticRun:
    run = DiagnosticRun(content or _content(), age_band, "session-1", max_questions)
    while (item := run.next_item()) is not None:
        correct = learner(item)
        wrong = next(o for o in item.options if o.id != item.correct_option_id)
        run.record(item, correct, None if correct else wrong.misconception)
    return run


def _knows(*skills: str) -> Learner:
    return lambda item: item.skill in skills


def _status(run: DiagnosticRun, final: bool = True) -> dict[str, str]:
    return {k: v.status.value for k, v in run.assessments(final=final).items()}


def _asked(run: DiagnosticRun) -> list[str]:
    return [evidence.skill_id for evidence in run.evidence]


# --- 1. Graph helpers -----


def test_graph_order_prerequisites_dependents_and_depth() -> None:
    graph = SkillGraph({key: value[0] for key, value in SKILLS.items()})
    assert graph.order == ("A", "B", "C", "D", "E", "F")
    assert graph.prerequisites("D") == ("C",)
    assert graph.prerequisites("D", transitive=True) == ("A", "B", "C")
    assert graph.dependents("A") == ("B", "F")
    assert graph.dependents("B", transitive=True) == ("C", "D", "E")
    assert graph.depth == {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4, "F": 1}


def test_graph_order_respects_prerequisites_not_file_order() -> None:
    graph = SkillGraph({"late": ["early"], "early": [], "other": []})
    assert graph.order == ("early", "late", "other")


def test_graph_depth_is_longest_chain() -> None:
    graph = SkillGraph({"a": [], "b": ["a"], "c": ["a", "b"]})
    assert graph.depth["c"] == 2


def test_graph_rejects_cycles_and_unknown_nodes() -> None:
    with pytest.raises(GraphError, match="Cycle"):
        SkillGraph({"a": ["b"], "b": ["a"]})
    with pytest.raises(GraphError, match="Unknown prerequisite"):
        SkillGraph({"a": ["zzz"]})


def test_real_graph_helpers() -> None:
    graph = SkillGraph.from_skills(load_content().active_skills())
    assert len(graph.order) == 23
    assert graph.prerequisites("F04") == ("N14", "F02")
    assert "N01" in graph.prerequisites("R02", transitive=True)
    assert graph.depth["N01"] == 0 and graph.depth["R02"] == 8


# --- 2. Start -----


@pytest.mark.parametrize(("age", "start"), [(1, 1), (2, 1), (3, 2), (4, 3), (5, 4)])
def test_start_band_is_one_below_age_band(age: int, start: int) -> None:
    assert start_band_for(age) == start


def test_first_probe_is_median_depth_keystone_of_start_band() -> None:
    assert DiagnosticRun(_content(), 2, "s", 24).first_probe() == "A"  # A, C -> lower
    assert DiagnosticRun(_content(), 3, "s", 24).first_probe() == "D"


@pytest.mark.parametrize(
    ("age", "probe"), [(1, "N04"), (2, "N04"), (3, "F02"), (4, "F05")]
)
def test_real_first_probes(age: int, probe: str) -> None:
    assert DiagnosticRun(load_content(), age, "s", 24).first_probe() == probe


def test_first_probe_falls_back_to_lower_band() -> None:
    # Band 4 has no active skills, so age band 5 starts at the band-3 median.
    assert DiagnosticRun(load_content(), 5, "s", 24).first_probe() == "F05"


def test_first_question_is_the_first_probe() -> None:
    run = DiagnosticRun(_content(), 3, "s", 24)
    assert run.next_item().skill == "D"


# --- 3. Evidence per skill -----


def test_non_keystone_is_decided_by_one_item() -> None:
    run = _run(_knows("A", "B", "C", "D", "F"), age_band=3)
    states = run.assessments(final=True)
    assert states["E"].status is SkillStatus.GAP
    assert states["E"].confidence == 0.6 and states["E"].n_items == 1
    assert states["F"].status is SkillStatus.MASTERED and states["F"].confidence == 0.6


def test_keystone_two_of_two_is_mastered() -> None:
    run = _run(_knows(*SKILLS), age_band=3)
    state = run.assessments(final=True)["D"]
    assert (state.status, state.confidence, state.n_items) == (
        SkillStatus.MASTERED,
        0.9,
        2,
    )


def test_keystone_zero_of_two_is_gap() -> None:
    run = _run(_knows("A", "B", "C"), age_band=3)
    state = run.assessments(final=True)["D"]
    assert (state.status, state.confidence, state.n_items) == (SkillStatus.GAP, 0.9, 2)


def test_keystone_split_gets_a_third_item() -> None:
    answers = iter([True, False, True])
    run = _run(lambda item: next(answers) if item.skill == "D" else True, age_band=3)
    state = run.assessments(final=True)["D"]
    assert (state.status, state.confidence, state.n_items) == (
        SkillStatus.MASTERED,
        0.7,
        3,
    )
    assert _asked(run)[:3] == ["D", "D", "D"]


def test_keystone_split_majority_wrong_is_gap() -> None:
    answers = iter([False, True, False])
    run = _run(lambda item: next(answers) if item.skill == "D" else True, age_band=3)
    state = run.assessments(final=True)["D"]
    assert (state.status, state.confidence) == (SkillStatus.GAP, 0.7)


def test_keystone_split_without_third_item_is_weak_gap() -> None:
    answers = iter([True, False])
    content = _content(keystone_items=2)
    run = _run(
        lambda item: next(answers) if item.skill == "D" else True,
        age_band=3,
        content=content,
    )
    state = run.assessments(final=True)["D"]
    assert (state.status, state.confidence, state.n_items) == (SkillStatus.GAP, 0.5, 2)


def test_items_are_never_repeated() -> None:
    run = _run(lambda item: False, age_band=3)
    ids = [evidence.item.id for evidence in run.evidence]
    signatures = [evidence.item.signature() for evidence in run.evidence]
    assert len(ids) == len(set(ids)) and len(signatures) == len(set(signatures))


def test_language_light_items_are_served_first() -> None:
    verbal = _item("QD-verbal", "D", 90, language_load="high", needs_translation=True)
    run = DiagnosticRun(_content(extra_items=[verbal]), 3, "s", 24)
    served = []
    while (item := run.next_item()) is not None and item.skill == "D":
        served.append(item.language_load)
        run.record(item, len(served) % 2 == 1)  # force a third item
    assert served == ["none", "none", "none"]


# --- 4. Propagation -----


def test_mastered_keystone_infers_transitive_prerequisites() -> None:
    run = DiagnosticRun(_content(), 3, "s", 24)
    for _ in range(2):
        run.record(run.next_item(), True)
    states = run.assessments()
    for skill_id in ("A", "B", "C"):
        assert states[skill_id].status is SkillStatus.INFERRED_MASTERED
        assert states[skill_id].source == "inferred"
        assert states[skill_id].confidence == 0.9


def test_mastered_non_keystone_infers_nothing() -> None:
    run = DiagnosticRun(_content(), 3, "s", 24)
    run.record(run.item_for("B"), True)
    assert run.assessments()["A"].status is SkillStatus.UNKNOWN


def test_gap_blocks_untested_dependents() -> None:
    run = DiagnosticRun(_content(), 2, "s", 24)
    run.record(run.item_for("C"), False)
    run.record(run.item_for("C"), False)
    states = run.assessments()
    assert states["D"].status is SkillStatus.BLOCKED
    assert states["E"].status is SkillStatus.BLOCKED
    assert states["F"].status is SkillStatus.UNKNOWN


def test_gap_probes_deepest_unknown_prerequisite_first() -> None:
    run = _run(_knows("A", "F"), age_band=3)
    # D fails (2 items), then C (depth 2) before B (depth 1) before A.
    assert _asked(run)[:6] == ["D", "D", "C", "C", "B", "A"]


def test_inference_never_overrides_tested_evidence() -> None:
    run = DiagnosticRun(_content(), 3, "s", 24)
    run.record(run.item_for("B"), False)  # B tested as a gap
    for _ in range(2):
        run.record(run.item_for("D"), True)  # D mastered implies B
    assert run.assessments()["B"].status is SkillStatus.GAP


# --- 5. Response time is never used -----


def test_engine_has_no_response_time_input() -> None:
    parameters = inspect.signature(DiagnosticRun.record).parameters
    assert set(parameters) == {"self", "item", "correct", "misconception_id"}


# --- 6. Stopping -----


def test_stops_when_nothing_in_scope_is_unknown() -> None:
    run = _run(_knows(*SKILLS), age_band=3)
    assert run.next_item() is None
    statuses = _status(run)
    assert SkillStatus.UNKNOWN.value not in statuses.values()
    assert run.result()["stopped_reason"] == "complete"


def test_out_of_scope_skills_are_not_tested() -> None:
    run = _run(_knows(*SKILLS), age_band=1)  # bands above 1 are out of scope
    assert set(_asked(run)) <= {"A", "B", "C"}


def test_stops_at_max_questions() -> None:
    run = _run(lambda item: False, age_band=3, max_questions=3)
    assert run.questions_asked == 3
    assert run.result()["stopped_reason"] == "max_questions"


# --- 7. Root causes -----


def test_root_cause_is_gap_with_mastered_prerequisites() -> None:
    run = _run(_knows("A", "B", "F"), age_band=3)
    result = run.result()
    assert result["root_causes"] == ["C"]
    assert [step["skill_id"] for step in result["gaps"]] == ["C", "D"]
    assert result["blocked"] == ["E"]
    assert result["unverified"] == []


def test_early_stop_lists_unknown_prerequisites_as_unverified() -> None:
    run = _run(lambda item: False, age_band=3, max_questions=2)
    result = run.result()
    assert result["root_causes"] == []
    assert result["unverified"] == ["A", "B", "C"]
    assert result["gaps"][0]["reason"] == {
        "code": "unverified_prerequisites",
        "skill_ids": ["A", "B", "C"],
    }


def test_single_keystone_item_at_stop_stays_unknown() -> None:
    run = _run(lambda item: True, age_band=3, max_questions=1)
    state = run.assessments(final=True)["D"]
    assert (state.status, state.n_items) == (SkillStatus.UNKNOWN, 1)


# --- 8. Planner -----


def test_plan_orders_root_causes_first_with_reasons_and_resources() -> None:
    content = _content()
    run = _run(_knows("A", "B", "F"), age_band=3, content=content)
    plan = build_plan(content, run.result(), "de")
    assert [step["skill_id"] for step in plan] == ["C", "D"]
    assert plan[0]["reason"]["code"] == "root_cause"
    assert plan[1]["reason"] == {"code": "blocked_by", "skill_ids": ["C"]}
    assert plan[1]["reason_text"] == "Blockiert durch Skill C."
    assert [r["title"] for r in plan[0]["resources"]] == ["C practice (de)"]
    assert plan[0]["observed_misconceptions"] == [
        {
            "id": "M1",
            "description": "Hinweis",  # translated summary, not the English text
            "count": 2,
            "tutor_explanation": "Hinweis",
            "explanation_lang": "de",
            "translation": "machine",
        }
    ]
    assert plan[0]["suggested_practice"] > 0
    assert plan[1]["resources"] == []


def test_plan_resources_fall_back_to_english_and_skip_unverified() -> None:
    content = _content()
    run = _run(_knows("A", "B", "F"), age_band=3, content=content)
    plan = build_plan(content, run.result(), "uk")
    assert [r["title"] for r in plan[0]["resources"]] == ["C practice (en)"]
    assert all("todo" not in r for r in plan[0]["resources"])


# --- 9. Result and determinism -----


def test_result_contains_required_fields() -> None:
    result = _run(_knows("A", "B"), age_band=3).result(is_simulated=True)
    for key in (
        "root_causes",
        "gaps",
        "blocked",
        "unverified",
        "misconception_counts",
        "questions_asked",
        "content_version",
        "engine_version",
        "is_simulated",
    ):
        assert key in result
    assert result["is_simulated"] is True
    assert result["engine_version"] == RULES_V1.version


def test_replay_reproduces_the_run() -> None:
    content = load_content()
    original = _run(_knows("N01", "N02", "N03", "N05"), age_band=3, content=content)
    rows = [(e.item.id, e.correct, e.misconception_id) for e in original.evidence]
    rebuilt = replay(
        content, age_band=3, session_key="session-1", max_questions=24, answers=rows
    )
    assert rebuilt.result() == original.result()


def test_same_session_key_gives_same_items() -> None:
    content = load_content()
    first = _run(_knows("N01", "N03"), age_band=3, content=content)
    second = _run(_knows("N01", "N03"), age_band=3, content=content)
    assert [e.item.id for e in first.evidence] == [e.item.id for e in second.evidence]


def test_language_flag_when_only_verbal_twin_fails() -> None:
    content = load_content()
    run = _run(
        lambda item: item.id != "Q-P01v",
        age_band=1,
        content=content,
    )
    assert run.result()["language_flags"] == [
        {"skill_id": "P01", "verbal_item_id": "Q-P01v", "nonverbal_item_id": "Q-P01n"}
    ]


# --- Full session on the real content -----


def test_full_session_with_scripted_learner() -> None:
    """A learner who has not mastered division (N06) and everything after it."""
    content = load_content()
    known = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}
    run = _run(_knows(*known), age_band=3, content=content)
    result = run.result()

    assert run.questions_asked <= 24
    assert result["root_causes"] == ["N06"]
    assert [step["skill_id"] for step in result["gaps"]] == ["N06", "F01", "F02"]
    assert result["unverified"] == []
    assert "F05" in result["blocked"] and "N10" in result["blocked"]
    statuses = _status(run)
    for skill_id in known:
        assert statuses[skill_id] in ("mastered", "inferred_mastered")
    plan = build_plan(content, result, "en")
    assert plan[0]["reason_text"].startswith("Root cause")
    # Verified resources only: the signed-off English learner and tutor picks.
    assert sorted((r["audience"], r["language"]) for r in plan[0]["resources"]) == [
        ("learner", "en"),
        ("tutor", "en"),
    ]


# --- Resource ranking by language, region and audience -----


def _resource(title: str, lang: str, regions=None, audience=None) -> ResourceDef:
    return ResourceDef(
        skill_id="C",
        title=title,
        url=f"https://example.org/{title}",
        language=lang,
        format="worksheet",
        license="CC BY 4.0",
        regions=regions,
        audience=audience,
        verified=True,
        last_checked="2026-11-28",
        checked_by="test",
    )


RANKING = SimpleNamespace(
    resources=[
        _resource("de-any", "de"),
        _resource("de-at", "de", ["AT"]),
        _resource("de-de", "de", ["DE"]),
        _resource("en-de", "en", ["DE"]),
        _resource("en-any", "en"),
        _resource("de-tutor", "de", audience="tutor"),
    ]
)


def _titles(resources) -> list[str]:
    return [resource.title for resource in resources]


def test_local_resources_come_first_and_other_countries_are_dropped() -> None:
    ranked = resources_for(RANKING, "C", "de", "DE", audience="learner")
    assert _titles(ranked) == ["de-de", "de-any"]


def test_without_region_all_resources_in_language_are_kept() -> None:
    ranked = resources_for(RANKING, "C", "de", None, audience="learner")
    assert _titles(ranked) == ["de-any", "de-at", "de-de"]


def test_english_fallback_also_prefers_region() -> None:
    ranked = resources_for(RANKING, "C", "uk", "DE", audience="learner")
    assert _titles(ranked) == ["en-de", "en-any"]


def test_audience_filter() -> None:
    assert _titles(resources_for(RANKING, "C", "de", None, audience="tutor")) == [
        "de-tutor"
    ]


def test_plan_uses_tutor_language_for_tutor_and_session_language_for_learner() -> None:
    content = _content()
    run = _run(_knows("A", "B", "F"), age_band=3, content=content)
    object.__setattr__(
        content,
        "resources",
        (
            _resource("tutor-de", "de", audience="tutor"),
            _resource("learner-uk", "uk", audience="learner"),
            _resource("learner-de", "de", audience="learner"),
        ),
    )
    plan = build_plan(content, run.result(), "de", learner_lang="uk", region="DE")
    assert [r["title"] for r in plan[0]["resources"]] == ["tutor-de", "learner-uk"]


# --- Engine v2 -----


def _v2(age_band: int = 3, other_items: int = 3) -> DiagnosticRun:
    return DiagnosticRun(_content(other_items=other_items), age_band, "s", 24, RULES_V2)


def test_v2_decides_every_skill_with_two_items() -> None:
    run = _v2()
    run.record(run.item_for("B"), True)
    assert run.assessments()["B"].status is SkillStatus.UNKNOWN  # one is not enough
    run.record(run.item_for("B"), True)
    state = run.assessments()["B"]
    assert (state.status, state.confidence, state.n_items) == (
        SkillStatus.MASTERED,
        0.9,
        2,
    )


def test_v2_any_mastered_skill_infers_prerequisites() -> None:
    run = _v2()
    for _ in range(2):
        run.record(run.item_for("B"), True)
    assert run.assessments()["A"].status is SkillStatus.INFERRED_MASTERED


def test_v2_falls_back_to_one_item_when_no_second_exists() -> None:
    run = _v2(other_items=1)
    run.record(run.item_for("B"), False)
    state = run.assessments()["B"]
    assert (state.status, state.confidence) == (SkillStatus.GAP, 0.6)


def test_v2_halves_the_chain_below_a_gap() -> None:
    for rules, expected in ((RULES_V1, "C"), (RULES_V2, "B")):
        run = DiagnosticRun(_content(other_items=3), 3, "s", 24, rules)
        for _ in range(2):
            run.record(run.item_for("D"), False)
        assert run.next_skill() == expected, rules.version


def test_v2_0_floor_stops_descending_two_bands_below_start() -> None:
    v2 = DiagnosticRun(_content(other_items=3), 5, "s", 24, RULES_V2_0)
    assert v2.start_band == 4 and v2.floor_band == 2
    while (item := v2.next_item()) is not None:
        v2.record(item, False)
    result = v2.result()
    assert result["floor_reached"] is True
    assert set(result["unverified"]) == {"A", "B", "C"}
    assert {e.skill_id for e in v2.evidence} <= {"D", "E", "F"}


def test_v2_0_wrong_streak_stops_the_run() -> None:
    run = DiagnosticRun(_content(other_items=3), 3, "s", 24, RULES_V2_0)
    while (item := run.next_item()) is not None:
        run.record(item, False)
    assert run.questions_asked == RULES_V2_0.wrong_streak_stop
    assert run.result()["stopped_reason"] == "wrong_streak"


def test_v1_has_no_floor_or_streak() -> None:
    run = _run(lambda item: False, age_band=3)
    result = run.result()
    assert (
        result["floor_reached"] is False and result["stopped_reason"] != "wrong_streak"
    )


def test_v2_secure_up_to_per_strand() -> None:
    content = load_content()
    known = {"N01", "N02", "N03", "N04", "N05", "N07", "N08", "N09", "A01", "P01"}
    run = DiagnosticRun(content, 3, "secure", 24, RULES_V2)
    while (item := run.next_item()) is not None:
        run.record(item, item.skill in known)
    secure = run.result()["secure_up_to"]
    assert secure["number"]["first_gap"] == "N06"
    assert secure["number"]["secure"] in known
    assert secure["fractions"]["secure"] is None


def test_v2_replay_reproduces_the_run() -> None:
    content = load_content()
    original = DiagnosticRun(content, 4, "replay-v2", 24, RULES_V2)
    known = {"N01", "N02", "N03", "N05"}
    while (item := original.next_item()) is not None:
        original.record(item, item.skill in known)
    rows = [(e.item.id, e.correct, e.misconception_id) for e in original.evidence]
    rebuilt = replay(
        content,
        age_band=4,
        session_key="replay-v2",
        max_questions=24,
        answers=rows,
        rules=RULES_V2,
    )
    assert rebuilt.result() == original.result()
    assert original.result()["engine_version"] == "2.1.0"


def test_v2_1_has_no_floor_or_streak() -> None:
    run = _v2()
    while (item := run.next_item()) is not None:
        run.record(item, False)
    result = run.result()
    assert result["stopped_reason"] != "wrong_streak"
    assert result["floor_reached"] is False and run.floor_band == 1
    assert result["unverified"] == []


def test_rules_lookup() -> None:
    assert rules_for("v2") is RULES_V2 and rules_for("1.0.0") is RULES_V1
    assert rules_for("2.0.0") is RULES_V2_0
    with pytest.raises(ValueError):
        rules_for("v9")
