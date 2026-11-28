"""Content loader validation rules and checks on the real content files."""

import copy
import json
from pathlib import Path

import pytest

from app.content.loader import (
    ContentError,
    content_hash,
    load_content,
    parse_content,
    read_documents,
)
from app.content.models import ItemDef

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MVP_SKILLS = (
    {f"N{i:02d}" for i in range(1, 11)}
    | {"N14"}
    | {f"F{i:02d}" for i in range(1, 9)}
    | {"R01", "R02", "A01", "P01"}
)


def _option(item_id: str, k: int, text: str, misconception: str | None = None):
    return {
        "id": f"{item_id}-o{k}",
        "text_i18n": {"en": text, "de": text},
        "misconception": misconception,
    }


def _item(item_id: str, skill: str, stem: str, **extra):
    item = {
        "id": item_id,
        "skill": skill,
        "type": "mc",
        "stem_i18n": {"en": stem, "de": stem},
        "options": [
            _option(item_id, 0, "1"),
            _option(item_id, 1, "2", "M1"),
            _option(item_id, 2, "3"),
        ],
        "correct_option_id": f"{item_id}-o0",
        "difficulty": 1,
        "anchor": True,
        "band": 1,
        "language_load": "none",
        "needs_translation": False,
    }
    item.update(extra)
    return item


def _skill(skill_id: str, prereqs: list[str], year: int = 1, **extra):
    skill = {
        "id": skill_id,
        "name_i18n": {"en": f"Skill {skill_id}", "de": f"Fertigkeit {skill_id}"},
        "strand": "number",
        "nl_domain": "Getallen",
        "year_intro": year,
        "prereqs": prereqs,
        "keystone": False,
        "band": 1,
        "tier": "mvp",
        "active": True,
    }
    skill.update(extra)
    return skill


def _docs() -> dict:
    """A small valid content set: A -> B (keystone with two items)."""
    return {
        "skills": {
            "content_version": "0.0.1+000000000000",
            "meta": {"languages": ["en", "de"], "required_languages": ["en", "de"]},
            "skills": [
                _skill("A", []),
                _skill("B", ["A"], year=2, keystone=True),
            ],
        },
        "items": {
            "items": [
                _item("QA", "A", "1 + 0 = ?"),
                _item("QB1", "B", "2 - 1 = ?"),
                _item("QB2", "B", "3 - 2 = ?"),
            ]
        },
        "misconceptions": {
            "misconceptions": [
                {
                    "id": "M1",
                    "description": "Test",
                    "learner_i18n": {"en": "Watch out.", "de": "Pass auf."},
                    "tutor_i18n": {"en": "Try this.", "de": "Versuchen Sie das."},
                }
            ]
        },
        "resources": {"resources": []},
    }


def _parse(docs: dict, **kwargs):
    kwargs.setdefault("check_version", False)
    kwargs.setdefault("enforce_keystone_items", True)
    return parse_content(
        docs["skills"],
        docs["items"],
        docs["misconceptions"],
        docs["resources"],
        **kwargs,
    )


def _expect_error(docs: dict, pattern: str, **kwargs) -> None:
    with pytest.raises(ContentError, match=pattern):
        _parse(docs, **kwargs)


def test_fixture_is_valid() -> None:
    content = _parse(_docs())
    assert [skill.id for skill in content.active_skills()] == ["A", "B"]


def test_cycle_is_rejected() -> None:
    docs = _docs()
    docs["skills"]["skills"][0]["prereqs"] = ["B"]
    docs["skills"]["skills"][0]["year_intro"] = 2
    _expect_error(docs, "Cycle among: A, B")


def test_unknown_prerequisite_is_rejected() -> None:
    docs = _docs()
    docs["skills"]["skills"][1]["prereqs"] = ["A", "Z"]
    _expect_error(docs, "unknown prerequisite Z")


def test_prerequisite_introduced_later_is_rejected() -> None:
    docs = _docs()
    docs["skills"]["skills"][0]["year_intro"] = 3
    _expect_error(docs, "prerequisite A is introduced later")


def test_active_set_must_be_closed_under_prerequisites() -> None:
    docs = _docs()
    docs["skills"]["skills"][0]["active"] = False
    _expect_error(docs, "B is active but prerequisite A is not")


def test_unknown_misconception_is_rejected() -> None:
    docs = _docs()
    docs["items"]["items"][0]["options"][1]["misconception"] = "NOPE"
    _expect_error(docs, "unknown misconception NOPE")


def test_used_misconception_needs_learner_and_tutor_texts() -> None:
    docs = _docs()
    del docs["misconceptions"]["misconceptions"][0]["tutor_i18n"]["de"]
    _expect_error(docs, "misconception M1 tutor text: missing 'de' text")


def test_unused_misconception_needs_no_texts() -> None:
    docs = _docs()
    docs["misconceptions"]["misconceptions"].append({"id": "M2", "description": "x"})
    assert "M2" in _parse(docs).misconceptions


def test_real_explanations_are_labelled_ai_drafts() -> None:
    content = load_content(DATA_DIR)
    explained = [m for m in content.misconceptions.values() if m.learner_i18n]
    assert len(explained) >= 28
    for misconception in explained:
        assert set(misconception.learner_i18n) == {"en", "de", "uk"}
        assert set(misconception.tutor_i18n) == {"en", "de", "uk"}
        assert set(misconception.i18n_review.values()) == {"machine"}


def test_correct_option_must_not_carry_misconception() -> None:
    docs = _docs()
    docs["items"]["items"][0]["options"][0]["misconception"] = "M1"
    _expect_error(docs, "correct option carries misconception")


def test_option_texts_must_be_distinct() -> None:
    docs = _docs()
    docs["items"]["items"][0]["options"][2]["text_i18n"]["en"] = "1"
    _expect_error(docs, "option texts are not distinct in 'en'")


def test_option_texts_must_be_distinct_per_language() -> None:
    docs = _docs()
    docs["items"]["items"][0]["options"][2]["text_i18n"]["de"] = "1"
    _expect_error(docs, "option texts are not distinct in 'de'")


def test_missing_correct_option_is_rejected() -> None:
    docs = _docs()
    docs["items"]["items"][0]["correct_option_id"] = "QA-o9"
    _expect_error(docs, "correct_option_id QA-o9 not found")


def test_active_skill_needs_an_item() -> None:
    docs = _docs()
    docs["items"]["items"] = docs["items"]["items"][1:]
    _expect_error(docs, "active skill A has no items")


def test_active_keystone_needs_two_distinct_items() -> None:
    docs = _docs()
    docs["items"]["items"] = docs["items"]["items"][:2]
    _expect_error(docs, "active keystone B has fewer than 2 distinct items")


def test_identical_items_do_not_count_twice_for_keystone() -> None:
    docs = _docs()
    docs["items"]["items"][2]["stem_i18n"] = dict(
        docs["items"]["items"][1]["stem_i18n"]
    )
    _expect_error(docs, "active keystone B has fewer than 2 distinct items")


def test_generator_counts_toward_keystone_items() -> None:
    docs = _docs()
    docs["items"]["items"] = docs["items"]["items"][:2]

    def factory(seed: int) -> ItemDef:
        return ItemDef.model_validate(
            _item(f"G-B-{seed}", "B", f"{seed} + 1 = ?", anchor=False, seed=seed)
        )

    content = _parse(docs, generators={"B": factory})
    assert "B" in content.generators


def test_generator_output_is_validated() -> None:
    docs = _docs()

    def factory(seed: int) -> ItemDef:
        raw = _item(f"G-B-{seed}", "B", f"{seed} + 1 = ?", seed=seed)
        raw["options"][0]["misconception"] = "M1"
        return ItemDef.model_validate(raw)

    _expect_error(
        docs,
        "item G-B-0: correct option carries misconception",
        generators={"B": factory},
    )


def test_pair_must_resolve_in_both_directions() -> None:
    docs = _docs()
    docs["items"]["items"][1]["pair"] = "QB2"
    _expect_error(docs, "pair QB2 does not point back")


def test_pair_must_exist() -> None:
    docs = _docs()
    docs["items"]["items"][1]["pair"] = "QX"
    _expect_error(docs, "pair QX does not exist")


def test_valid_pair_is_accepted() -> None:
    docs = _docs()
    docs["items"]["items"][1]["pair"] = "QB2"
    docs["items"]["items"][2]["pair"] = "QB1"
    assert _parse(docs).item_by_id["QB1"].pair == "QB2"


def test_active_items_need_required_languages() -> None:
    docs = _docs()
    del docs["items"]["items"][0]["stem_i18n"]["de"]
    _expect_error(docs, "item QA stem: missing 'de' text")


def test_inactive_items_only_need_english() -> None:
    docs = _docs()
    docs["skills"]["skills"].append(_skill("C", ["B"], year=3, active=False))
    item = _item("QC", "C", "4 - 1 = ?")
    item["stem_i18n"] = {"en": "4 - 1 = ?"}
    for option in item["options"]:
        option["text_i18n"] = {"en": option["text_i18n"]["en"]}
    docs["items"]["items"].append(item)
    assert not _parse(docs).skill_by_id["C"].active


def test_unknown_keys_are_rejected() -> None:
    docs = _docs()
    docs["items"]["items"][0]["answer"] = "1"
    _expect_error(docs, "Malformed content record")


def test_verified_resource_needs_metadata() -> None:
    docs = _docs()
    docs["resources"]["resources"] = [{"skill_id": "A", "verified": True}]
    _expect_error(
        docs,
        "verified but missing title, url, language, format, license, "
        "last_checked, checked_by",
    )


def test_unverified_candidate_needs_notes_and_https() -> None:
    docs = _docs()
    docs["resources"]["resources"] = [{"skill_id": "A", "url": "https://x.org/a"}]
    _expect_error(docs, "unverified candidate needs notes")
    docs["resources"]["resources"] = [
        {"skill_id": "A", "url": "http://x.org/a", "notes": "check level"}
    ]
    _expect_error(docs, "url must use https")


def test_unverified_resource_without_url_needs_todo() -> None:
    docs = _docs()
    docs["resources"]["resources"] = [{"skill_id": "A", "url": None}]
    _expect_error(docs, "unverified entry without url needs a todo note")


def test_resource_regions_must_be_country_codes() -> None:
    docs = _docs()
    docs["resources"]["resources"] = [
        {"skill_id": "A", "todo": "find one", "regions": ["de"]}
    ]
    _expect_error(docs, "regions must be uppercase ISO 3166-1 alpha-2")


def test_resource_for_unknown_skill_is_rejected() -> None:
    docs = _docs()
    docs["resources"]["resources"] = [{"skill_id": "Z", "todo": "find one"}]
    _expect_error(docs, r"resource #0 \(Z\): unknown skill")


def test_content_version_hash_must_match() -> None:
    docs = _docs()
    _expect_error(docs, "does not match content", check_version=True)
    digest = content_hash(docs["skills"], docs["items"], docs["misconceptions"])
    docs["skills"]["content_version"] = f"0.0.1+{digest}"
    assert _parse(docs, check_version=True).version == f"0.0.1+{digest}"


def test_all_errors_are_reported_together() -> None:
    docs = _docs()
    docs["items"]["items"][0]["options"][1]["misconception"] = "NOPE"
    docs["skills"]["skills"][1]["prereqs"] = ["A", "Z"]
    with pytest.raises(ContentError) as error:
        _parse(docs)
    assert "unknown misconception NOPE" in str(error.value)
    assert "unknown prerequisite Z" in str(error.value)


# --- Real content -----------------------------------------------------------


def test_real_content_loads_with_exactly_the_mvp_skills_active() -> None:
    content = load_content(DATA_DIR)
    assert {skill.id for skill in content.active_skills()} == MVP_SKILLS
    assert len(content.skills) > len(MVP_SKILLS)


def test_real_active_content_is_machine_translated_to_german() -> None:
    content = load_content(DATA_DIR)
    for skill in content.active_skills():
        assert skill.name_i18n["de"]
        assert skill.i18n_review["de"] == "machine"
    for item in content.active_items():
        assert item.stem_i18n["de"]
        assert item.i18n_review["de"] == "machine"
        assert all(option.text_i18n["de"] for option in item.options)


def test_real_items_preserve_seed_answer_keys() -> None:
    seed = json.loads((DATA_DIR / "seed" / "edubridge_math_seed.json").read_text())
    content = load_content(DATA_DIR)
    assert len(content.items) == len(seed["items"])
    for raw in seed["items"]:
        item = content.item_by_id[raw["id"]]
        correct = item.option(item.correct_option_id)
        assert correct.text_i18n["en"] == raw["options"][raw["correct"]]["text"]
        assert sorted(
            (opt.text_i18n["en"], opt.misconception or "") for opt in item.options
        ) == sorted((opt["text"], opt["misconception"] or "") for opt in raw["options"])
        assert item.skill == raw["skill"]
        assert item.pair == raw.get("pair")
        assert item.fluency == raw.get("fluency", False)
        assert item.visual == raw.get("visual")


def test_real_correct_options_are_not_always_first() -> None:
    content = load_content(DATA_DIR)
    positions = {
        [opt.id for opt in item.options].index(item.correct_option_id)
        for item in content.items
    }
    assert len(positions) > 1


def test_fluency_stems_carry_no_time_limit() -> None:
    content = load_content(DATA_DIR)
    for item in content.items:
        if item.fluency:
            assert "second" not in item.stem_i18n["en"]


AUTOMATED_CHECKERS = {"automated-fetch", "claude-browser-review"}


def test_real_resources_are_signed_off_by_a_person_or_unverified() -> None:
    """Only a person may verify a resource; everything else stays a candidate."""
    content = load_content(DATA_DIR)
    assert {r.skill_id for r in content.resources} >= MVP_SKILLS
    for resource in content.resources:
        if resource.verified:
            assert resource.checked_by not in AUTOMATED_CHECKERS, resource.url
            assert resource.last_checked
        if resource.url is None:
            assert resource.todo
        else:
            assert resource.url.startswith("https://") and resource.notes


def test_every_active_skill_has_a_verified_learner_resource() -> None:
    content = load_content(DATA_DIR)
    active = {skill.id for skill in content.skills if skill.active}
    covered = {
        r.skill_id
        for r in content.resources
        if r.verified and (r.audience or "learner") == "learner"
    }
    assert active <= covered


def test_tampered_content_fails_version_check(tmp_path: Path) -> None:
    documents = read_documents(DATA_DIR)
    tampered = copy.deepcopy(documents["items.json"])
    tampered["items"][0]["difficulty"] = 5
    for name, doc in documents.items():
        payload = tampered if name == "items.json" else doc
        (tmp_path / name).write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ContentError, match="does not match content"):
        load_content(tmp_path)
