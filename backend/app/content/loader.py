"""Load and validate the version-controlled content files.

Purpose:
    Read ``skills.json``, ``items.json``, ``misconceptions.json`` and
    ``resources.json`` from the content directory, check every cross-record rule
    and expose an immutable :class:`Content` object. Startup calls
    :func:`get_content`, so invalid content stops the application with a list of
    every problem found.

Errors:
    :class:`ContentError` lists all violated rules at once.
"""

import hashlib
import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.content.models import (
    ItemDef,
    MisconceptionDef,
    ResourceDef,
    SkillDef,
)
from app.engine.graph import GraphError, topological_order

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "data"
CONTENT_FILES = ("skills.json", "items.json", "misconceptions.json")
REGION_PATTERN = re.compile(r"[A-Z]{2}")
VERSION_PATTERN = re.compile(r"^(\d+\.\d+\.\d+)\+([0-9a-f]{12})$")
GENERATOR_PROBE_SEEDS = range(10)

ItemFactory = Callable[[int], ItemDef]


class ContentError(ValueError):
    """Raised when content files are missing, malformed or inconsistent."""


@dataclass(frozen=True)
class Content:
    """Validated content with lookup indexes.

    Attributes:
        version: ``content_version`` from skills.json (semver + content hash).
        languages: Languages that content may be served in; ``en`` first.
        required_languages: Languages every active skill and item must have.
        meta: Free-form metadata from skills.json (bands, design notes).
        skills: All skills in file order, active and inactive.
        items: All static items in file order.
        misconceptions: Misconceptions by ID.
        resources: Resource entries, verified and TODO.
        generators: Item factories by skill ID (``seed -> ItemDef``).
    """

    version: str
    languages: tuple[str, ...]
    required_languages: tuple[str, ...]
    meta: dict[str, Any]
    skills: tuple[SkillDef, ...]
    items: tuple[ItemDef, ...]
    misconceptions: dict[str, MisconceptionDef]
    resources: tuple[ResourceDef, ...]
    generators: Mapping[str, ItemFactory] = field(default_factory=dict)
    skill_by_id: dict[str, SkillDef] = field(init=False)
    item_by_id: dict[str, ItemDef] = field(init=False)
    items_by_skill: dict[str, tuple[ItemDef, ...]] = field(init=False)

    def __post_init__(self) -> None:
        """Build lookup indexes after construction."""
        by_skill: dict[str, list[ItemDef]] = {}
        for item in self.items:
            by_skill.setdefault(item.skill, []).append(item)
        object.__setattr__(self, "skill_by_id", {s.id: s for s in self.skills})
        object.__setattr__(self, "item_by_id", {i.id: i for i in self.items})
        object.__setattr__(
            self,
            "items_by_skill",
            {skill: tuple(items) for skill, items in by_skill.items()},
        )

    def active_skills(self) -> list[SkillDef]:
        """Return active skills in file order."""
        return [skill for skill in self.skills if skill.active]

    def active_items(self) -> list[ItemDef]:
        """Return static items whose skill is active, in file order."""
        return [item for item in self.items if self.skill_by_id[item.skill].active]


def content_hash(
    skills_doc: Mapping[str, Any],
    items_doc: Mapping[str, Any],
    misconceptions_doc: Mapping[str, Any],
) -> str:
    """Return the 12-hex-digit SHA-256 of the canonical content JSON.

    The ``content_version`` key itself is excluded so the hash can be stored in
    skills.json. ``resources.json`` is excluded on purpose: curating resources
    does not change how a diagnostic behaves.

    Args:
        skills_doc: Parsed skills.json.
        items_doc: Parsed items.json.
        misconceptions_doc: Parsed misconceptions.json.

    Returns:
        str: Lowercase hex digest prefix.
    """
    skills_without_version = {
        key: value for key, value in skills_doc.items() if key != "content_version"
    }
    canonical = json.dumps(
        [skills_without_version, items_doc, misconceptions_doc],
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def read_documents(content_dir: Path) -> dict[str, Any]:
    """Read the raw JSON documents from a content directory.

    Args:
        content_dir: Folder holding the content files.

    Returns:
        dict[str, Any]: Parsed documents keyed by file name.

    Raises:
        ContentError: If a required file is missing or is not valid JSON.
    """
    documents: dict[str, Any] = {}
    for name in (*CONTENT_FILES, "resources.json"):
        path = content_dir / name
        try:
            documents[name] = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise ContentError(f"Missing content file: {path}") from error
        except json.JSONDecodeError as error:
            raise ContentError(f"Invalid JSON in {path}: {error}") from error
    return documents


def load_content(
    content_dir: Path | None = None,
    generators: Mapping[str, ItemFactory] | None = None,
) -> Content:
    """Read and validate all content files.

    Args:
        content_dir: Folder holding the content files; defaults to backend/data.
        generators: Item factories by skill ID; defaults to the registry.

    Returns:
        Content: Validated content.

    Raises:
        ContentError: If any rule is violated.
    """
    documents = read_documents(content_dir or DEFAULT_CONTENT_DIR)
    if generators is None:
        from app.content.registry import item_factories

        generators = item_factories()
    return parse_content(
        documents["skills.json"],
        documents["items.json"],
        documents["misconceptions.json"],
        documents["resources.json"],
        generators=generators,
    )


@cache
def get_content() -> Content:
    """Return the validated content for the configured directory (cached).

    Raises:
        ContentError: If the content is invalid; startup fails loudly.
    """
    from app.config import settings

    return load_content(settings.content_path)


def parse_content(
    skills_doc: Mapping[str, Any],
    items_doc: Mapping[str, Any],
    misconceptions_doc: Mapping[str, Any],
    resources_doc: Mapping[str, Any],
    generators: Mapping[str, ItemFactory] | None = None,
    enforce_keystone_items: bool = True,
    check_version: bool = True,
) -> Content:
    """Validate raw content documents and build a :class:`Content`.

    Args:
        skills_doc: Parsed skills.json.
        items_doc: Parsed items.json.
        misconceptions_doc: Parsed misconceptions.json.
        resources_doc: Parsed resources.json.
        generators: Item factories by skill ID.
        enforce_keystone_items: Check the ">= 2 items per active keystone" rule.
        check_version: Verify that ``content_version`` matches the content hash.

    Returns:
        Content: Validated content.

    Raises:
        ContentError: With one line per violated rule.
    """
    generators = dict(generators or {})
    try:
        skills = [SkillDef.model_validate(raw) for raw in skills_doc["skills"]]
        items = [ItemDef.model_validate(raw) for raw in items_doc["items"]]
        misconceptions = [
            MisconceptionDef.model_validate(raw)
            for raw in misconceptions_doc["misconceptions"]
        ]
        resources = [
            ResourceDef.model_validate(raw) for raw in resources_doc["resources"]
        ]
    except (KeyError, TypeError) as error:
        raise ContentError(
            f"Content file is missing a top-level key: {error}"
        ) from error
    except ValidationError as error:
        raise ContentError(f"Malformed content record:\n{error}") from error

    meta = dict(skills_doc.get("meta", {}))
    languages = tuple(meta.get("languages", ["en"]))
    required = tuple(meta.get("required_languages", ["en"]))
    version = str(skills_doc.get("content_version", ""))

    errors: list[str] = []
    if not languages or languages[0] != "en" or not set(required) <= set(languages):
        errors.append(
            "meta.languages must start with 'en' and include required_languages"
        )
    if check_version:
        errors.extend(
            _check_version(version, skills_doc, items_doc, misconceptions_doc)
        )

    misconception_ids = _unique_ids("misconception", misconceptions, errors)
    skill_by_id = _unique_ids("skill", skills, errors)
    item_by_id = _unique_ids("item", items, errors)

    errors.extend(_check_skills(skills, skill_by_id, languages, required))
    for item in items:
        skill = skill_by_id.get(item.skill)
        if skill is None:
            errors.append(f"item {item.id}: unknown skill {item.skill}")
            continue
        langs_needed = required if skill.active else ("en",)
        errors.extend(_check_item(item, misconception_ids, languages, langs_needed))
    errors.extend(_check_pairs(items, item_by_id))

    used_misconceptions = {
        option.misconception
        for item in items
        if item.skill in skill_by_id and skill_by_id[item.skill].active
        for option in item.options
        if option.misconception
    }
    generated_signatures: dict[str, set[tuple[str, tuple[str, ...]]]] = {}
    for skill_id, factory in generators.items():
        skill = skill_by_id.get(skill_id)
        if skill is None:
            errors.append(f"generator for unknown skill {skill_id}")
            continue
        langs_needed = required if skill.active else ("en",)
        signatures: set[tuple[str, tuple[str, ...]]] = set()
        for seed in GENERATOR_PROBE_SEEDS:
            try:
                generated = factory(seed)
            except Exception as error:  # noqa: BLE001 - report any generator crash
                errors.append(f"generator {skill_id} seed {seed} failed: {error!r}")
                break
            if generated.skill != skill_id:
                errors.append(f"generator {skill_id} produced skill {generated.skill}")
            errors.extend(
                _check_item(generated, misconception_ids, languages, langs_needed)
            )
            signatures.add(generated.signature())
            if skill.active:
                used_misconceptions.update(
                    option.misconception
                    for option in generated.options
                    if option.misconception
                )
        generated_signatures[skill_id] = signatures

    errors.extend(
        _check_coverage(skills, items, generated_signatures, enforce_keystone_items)
    )
    errors.extend(_check_resources(resources, skill_by_id, languages))
    errors.extend(
        _check_explanations(misconception_ids, used_misconceptions, languages, required)
    )

    if errors:
        raise ContentError(
            "Content validation failed:\n" + "\n".join(f"- {line}" for line in errors)
        )
    return Content(
        version=version,
        languages=languages,
        required_languages=required,
        meta=meta,
        skills=tuple(skills),
        items=tuple(items),
        misconceptions=misconception_ids,
        resources=tuple(resources),
        generators=generators,
    )


def _check_version(
    version: str,
    skills_doc: Mapping[str, Any],
    items_doc: Mapping[str, Any],
    misconceptions_doc: Mapping[str, Any],
) -> list[str]:
    """Check the ``<semver>+<hash>`` format and that the hash is current."""
    match = VERSION_PATTERN.match(version)
    if match is None:
        return [f"content_version {version!r} is not '<major.minor.patch>+<hash12>'"]
    expected = content_hash(skills_doc, items_doc, misconceptions_doc)
    if match.group(2) != expected:
        return [
            f"content_version hash {match.group(2)} does not match content "
            f"({expected}); run `python -m app.content.stamp` after editing content"
        ]
    return []


def _unique_ids(kind: str, records: list[Any], errors: list[str]) -> dict[str, Any]:
    """Index records by ``id`` and report duplicates."""
    by_id: dict[str, Any] = {}
    for record in records:
        if record.id in by_id:
            errors.append(f"duplicate {kind} id {record.id}")
        by_id[record.id] = record
    return by_id


def _check_translations(
    label: str,
    texts: Mapping[str, str],
    languages: tuple[str, ...],
    needed: tuple[str, ...],
) -> list[str]:
    """Check that ``texts`` has every needed language and no unknown ones."""
    errors = [
        f"{label}: missing '{lang}' text"
        for lang in needed
        if not texts.get(lang, "").strip()
    ]
    errors.extend(
        f"{label}: unknown language '{lang}'" for lang in texts if lang not in languages
    )
    return errors


def _check_skills(
    skills: list[SkillDef],
    skill_by_id: dict[str, SkillDef],
    languages: tuple[str, ...],
    required: tuple[str, ...],
) -> list[str]:
    """Check graph structure, year ordering, active closure and skill names."""
    errors: list[str] = []
    for skill in skills:
        for prereq_id in skill.prereqs:
            prereq = skill_by_id.get(prereq_id)
            if prereq is None:
                errors.append(f"skill {skill.id}: unknown prerequisite {prereq_id}")
                continue
            if prereq.year_intro > skill.year_intro:
                errors.append(
                    f"skill {skill.id} (year {skill.year_intro}): prerequisite "
                    f"{prereq_id} is introduced later (year {prereq.year_intro})"
                )
            if skill.active and not prereq.active:
                errors.append(
                    f"skill {skill.id} is active but prerequisite {prereq_id} is not"
                )
        needed = required if skill.active else ("en",)
        errors.extend(
            _check_translations(
                f"skill {skill.id} name", skill.name_i18n, languages, needed
            )
        )
        errors.extend(
            f"skill {skill.id}: i18n_review for unknown language '{lang}'"
            for lang in skill.i18n_review
            if lang not in skill.name_i18n
        )
    known_prereqs = {
        skill.id: [req for req in skill.prereqs if req in skill_by_id]
        for skill in skill_by_id.values()
    }
    try:
        topological_order(known_prereqs)
    except GraphError as error:
        errors.append(f"skill graph: {error}")
    return errors


def _check_item(
    item: ItemDef,
    misconception_ids: Mapping[str, MisconceptionDef],
    languages: tuple[str, ...],
    needed: tuple[str, ...],
) -> list[str]:
    """Check one item's options, answer key, misconceptions and translations."""
    from app.content.numbers import parse_number

    errors: list[str] = []
    label = f"item {item.id}"
    if len(item.options) < 2:
        errors.append(f"{label}: needs at least 2 options")
    option_pattern = re.compile(rf"{re.escape(item.id)}-o\d+")
    seen_ids: set[str] = set()
    for option in item.options:
        if not option_pattern.fullmatch(option.id):
            errors.append(f"{label}: option id {option.id} is not '{item.id}-o<k>'")
        if option.id in seen_ids:
            errors.append(f"{label}: duplicate option id {option.id}")
        seen_ids.add(option.id)
        if (
            option.misconception is not None
            and option.misconception not in misconception_ids
        ):
            errors.append(f"{label}: unknown misconception {option.misconception}")
        errors.extend(
            _check_translations(
                f"{label} option {option.id}", option.text_i18n, languages, needed
            )
        )
    correct = item.option(item.correct_option_id)
    if correct is None:
        errors.append(f"{label}: correct_option_id {item.correct_option_id} not found")
    elif correct.misconception is not None:
        errors.append(f"{label}: correct option carries misconception")
    for lang in languages:
        texts = [opt.text_i18n[lang] for opt in item.options if lang in opt.text_i18n]
        if len(texts) != len(set(texts)):
            errors.append(f"{label}: option texts are not distinct in '{lang}'")
    if item.type == "numeric":
        values = [parse_number(opt.text_i18n.get("en", "")) for opt in item.options]
        if any(value is None for value in values):
            errors.append(f"{label}: numeric item options must be numbers")
        elif len(values) != len(set(values)):
            errors.append(f"{label}: numeric option values are not distinct")
    errors.extend(
        _check_translations(f"{label} stem", item.stem_i18n, languages, needed)
    )
    errors.extend(
        f"{label}: i18n_review for unknown language '{lang}'"
        for lang in item.i18n_review
        if lang not in item.stem_i18n
    )
    return errors


def _check_pairs(items: list[ItemDef], item_by_id: dict[str, ItemDef]) -> list[str]:
    """Check that verbal/non-verbal pairs reference each other on the same skill."""
    errors: list[str] = []
    for item in items:
        if item.pair is None:
            continue
        partner = item_by_id.get(item.pair)
        if partner is None:
            errors.append(f"item {item.id}: pair {item.pair} does not exist")
        elif partner.id == item.id:
            errors.append(f"item {item.id}: paired with itself")
        elif partner.pair != item.id:
            errors.append(f"item {item.id}: pair {partner.id} does not point back")
        elif partner.skill != item.skill:
            errors.append(f"item {item.id}: pair {partner.id} tests another skill")
    return errors


def _check_coverage(
    skills: list[SkillDef],
    items: list[ItemDef],
    generated_signatures: Mapping[str, set[tuple[str, tuple[str, ...]]]],
    enforce_keystone_items: bool,
) -> list[str]:
    """Check items per active skill (>= 1) and per active keystone (>= 2)."""
    errors: list[str] = []
    for skill in skills:
        if not skill.active:
            continue
        signatures = {item.signature() for item in items if item.skill == skill.id}
        signatures |= generated_signatures.get(skill.id, set())
        if not signatures:
            errors.append(f"active skill {skill.id} has no items")
        elif enforce_keystone_items and skill.keystone and len(signatures) < 2:
            errors.append(
                f"active keystone {skill.id} has fewer than 2 distinct items "
                "(static items plus generator output)"
            )
    return errors


def _check_explanations(
    misconceptions: Mapping[str, MisconceptionDef],
    used: set[str],
    languages: tuple[str, ...],
    required: tuple[str, ...],
) -> list[str]:
    """Check learner/tutor explanations; misconceptions active content can
    reveal need them in every required language."""
    errors: list[str] = []
    for misconception in misconceptions.values():
        needed = required if misconception.id in used else ()
        for audience in ("learner", "tutor"):
            texts = getattr(misconception, f"{audience}_i18n")
            errors.extend(
                _check_translations(
                    f"misconception {misconception.id} {audience} text",
                    texts,
                    languages,
                    needed,
                )
            )
        errors.extend(
            f"misconception {misconception.id}: i18n_review for unknown language "
            f"'{lang}'"
            for lang in misconception.i18n_review
            if lang not in languages
        )
    return errors


def _check_resources(
    resources: list[ResourceDef],
    skill_by_id: dict[str, SkillDef],
    languages: tuple[str, ...],
) -> list[str]:
    """Check resource references; verified entries need complete metadata."""
    errors: list[str] = []
    for index, resource in enumerate(resources):
        label = f"resource #{index} ({resource.skill_id})"
        if resource.skill_id not in skill_by_id:
            errors.append(f"{label}: unknown skill")
        if resource.url and not resource.url.startswith("https://"):
            errors.append(f"{label}: url must use https")
        if resource.regions is not None and (
            not resource.regions
            or any(not REGION_PATTERN.fullmatch(code) for code in resource.regions)
        ):
            errors.append(
                f"{label}: regions must be uppercase ISO 3166-1 alpha-2 codes or null"
            )
        if resource.language and resource.language not in languages:
            errors.append(f"{label}: unknown language {resource.language}")
        if resource.verified:
            missing = [
                name
                for name in (
                    "title",
                    "url",
                    "language",
                    "format",
                    "license",
                    "last_checked",
                    "checked_by",
                )
                if not getattr(resource, name)
            ]
            if missing:
                errors.append(f"{label}: verified but missing {', '.join(missing)}")
        elif resource.url is None and not resource.todo:
            errors.append(f"{label}: unverified entry without url needs a todo note")
        elif resource.url is not None and not resource.notes:
            errors.append(f"{label}: unverified candidate needs notes on what to check")
    return errors
