"""Recovery planning: order gap skills and attach evidence and resources.

Purpose:
    :func:`order_gaps` orders the gap skills of a finished run (root causes
    first, then the remaining gaps in topological order) and records why each
    one is in the plan. :func:`build_plan` turns that stored order into
    tutor-facing steps with skill names, observed misconceptions, verified
    resources and a suggested practice count.

    ``SUGGESTED_PRACTICE`` is a placeholder heuristic, not an evidence-based
    dosage; a teacher should adjust it.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Any

from app.content.loader import Content
from app.content.models import INTERNAL_RESOURCE_FIELDS, ResourceDef
from app.engine.graph import SkillGraph

ROOT_CAUSE = "root_cause"
BLOCKED_BY = "blocked_by"
UNVERIFIED = "unverified_prerequisites"
SUGGESTED_PRACTICE = {ROOT_CAUSE: 6, BLOCKED_BY: 4, UNVERIFIED: 4}

REASON_TEMPLATES = {
    "en": {
        ROOT_CAUSE: "Root cause: all prerequisites are mastered.",
        BLOCKED_BY: "Blocked by {skills}.",
        UNVERIFIED: "Prerequisites not checked yet: {skills}.",
    },
    "de": {
        ROOT_CAUSE: "Ursache: alle Voraussetzungen sind beherrscht.",
        BLOCKED_BY: "Blockiert durch {skills}.",
        UNVERIFIED: "Noch nicht geprüfte Voraussetzungen: {skills}.",
    },
    "uk": {
        ROOT_CAUSE: "Першопричина: усі попередні вміння засвоєно.",
        BLOCKED_BY: "Заблоковано через {skills}.",
        UNVERIFIED: "Ще не перевірені попередні вміння: {skills}.",
    },
}


def order_gaps(
    graph: SkillGraph, status: Mapping[str, str], root_causes: Sequence[str]
) -> list[dict[str, Any]]:
    """Order gap skills for recovery and give the reason for each.

    Args:
        graph: Graph of the active skills.
        status: Final status value per skill.
        root_causes: Gap skills whose prerequisites are all (inferred) mastered.

    Returns:
        list[dict]: ``{"skill_id", "reason": {"code", "skill_ids"}}`` with root
        causes first, then the other gaps; every prerequisite gap comes before
        its dependents.
    """
    gaps = [skill_id for skill_id in graph.order if status[skill_id] == "gap"]
    roots = [gap for gap in gaps if gap in set(root_causes)]
    ordered = roots + [gap for gap in gaps if gap not in roots]
    steps = []
    for skill_id in ordered:
        prereqs = graph.prerequisites(skill_id, transitive=True)
        below = [p for p in prereqs if status[p] == "gap"]
        if skill_id in roots:
            reason = {"code": ROOT_CAUSE, "skill_ids": []}
        elif below:
            reason = {"code": BLOCKED_BY, "skill_ids": below}
        else:
            unknown = [p for p in prereqs if status[p] == "unknown"]
            reason = {"code": UNVERIFIED, "skill_ids": unknown}
        steps.append({"skill_id": skill_id, "reason": reason})
    return steps


def resources_for(
    content: Content,
    skill_id: str,
    lang: str,
    region: str | None = None,
    audience: str | None = None,
) -> list[ResourceDef]:
    """Return verified resources for a skill, best match first.

    Language comes first: resources in ``lang``, or English only if there are
    none in ``lang``. Within that language, resources made for ``region`` come
    before universal ones (``regions`` is ``None``); resources tagged for other
    countries are dropped when ``region`` is known. Unverified entries are
    never returned.

    Args:
        content: Validated content.
        skill_id: Skill to find resources for.
        lang: Preferred language.
        region: ISO 3166-1 alpha-2 country of the cohort, if known.
        audience: ``learner`` or ``tutor`` to filter; ``None`` returns both.
            Resources without an audience count as ``learner``.

    Returns:
        list[ResourceDef]: Ranked resources (stable within a rank).
    """
    candidates = [
        r
        for r in content.resources
        if r.skill_id == skill_id
        and r.verified
        and (audience is None or (r.audience or "learner") == audience)
        and (region is None or r.regions is None or region in r.regions)
    ]
    in_language = [r for r in candidates if r.language == lang]
    chosen = in_language or [r for r in candidates if r.language == "en"]

    def rank(resource: ResourceDef) -> int:
        if region is not None and resource.regions and region in resource.regions:
            return 0
        return 1

    return sorted(chosen, key=rank)


def skill_name(content: Content, skill_id: str, lang: str) -> str:
    """Return the skill name in ``lang``, falling back to English."""
    names = content.skill_by_id[skill_id].name_i18n
    return names.get(lang) or names["en"]


def reason_text(content: Content, reason: Mapping[str, Any], lang: str) -> str:
    """Render a plan reason in ``lang`` (English if no template exists)."""
    templates = REASON_TEMPLATES.get(lang, REASON_TEMPLATES["en"])
    names = ", ".join(skill_name(content, s, lang) for s in reason["skill_ids"])
    return templates[reason["code"]].format(skills=names)


def explanation(
    content: Content, misconception_id: str, audience: str, lang: str
) -> tuple[str, str, str] | None:
    """Return ``(text, language used, translation label)`` or ``None``.

    ``audience`` is ``learner`` or ``tutor``. Falls back to English. All
    current texts, English included, are AI drafts labelled ``machine``.
    """
    misconception = content.misconceptions[misconception_id]
    texts = getattr(misconception, f"{audience}_i18n")
    if not texts.get("en"):
        return None
    used = lang if texts.get(lang) else "en"
    return texts[used], used, misconception.i18n_review.get(used, "machine")


def misconception_summary(content: Content, misconception_id: str, lang: str) -> str:
    """One short sentence naming a mistake, in ``lang`` where possible.

    Uses the first sentence of the tutor explanation (translated), else the
    English ``description``. The trailing full stop is removed so callers can
    append a count.
    """
    text = explanation(content, misconception_id, "tutor", lang)
    if text is not None:
        first = re.split(r"(?<=[.!?])\s", text[0], maxsplit=1)[0]
    else:
        first = content.misconceptions[misconception_id].description
    return first.strip().rstrip(".")


def observed_misconception(
    content: Content, misconception_id: str, count: int, lang: str
) -> dict[str, Any]:
    """Return a tutor-facing misconception entry with its explanation.

    ``description`` is the short summary in ``lang`` where a translation
    exists (see :func:`misconception_summary`), English otherwise.
    """
    tutor_text = explanation(content, misconception_id, "tutor", lang)
    return {
        "id": misconception_id,
        "description": misconception_summary(content, misconception_id, lang),
        "count": count,
        "tutor_explanation": tutor_text[0] if tutor_text else None,
        "explanation_lang": tutor_text[1] if tutor_text else None,
        "translation": tutor_text[2] if tutor_text else None,
    }


def build_plan(
    content: Content,
    result: Mapping[str, Any],
    lang: str,
    learner_lang: str | None = None,
    region: str | None = None,
) -> list[dict[str, Any]]:
    """Return tutor-facing plan steps for a stored engine result.

    Args:
        content: Validated content.
        result: ``TestSession.result_json`` as a dictionary.
        lang: Tutor's language: names, reasons and tutor resources.
        learner_lang: Session language for learner resources (default ``lang``).
        region: Cohort country used to prefer local resources.

    Returns:
        list[dict]: One step per gap with ``step``, ``skill_id``, ``name``,
        ``reason``, ``reason_text``, ``observed_misconceptions``,
        ``resources`` and ``suggested_practice``.
    """
    plan = []
    by_skill = result.get("misconceptions_by_skill", {})
    for number, entry in enumerate(result["gaps"], start=1):
        skill_id, reason = entry["skill_id"], entry["reason"]
        plan.append(
            {
                "step": number,
                "skill_id": skill_id,
                "name": skill_name(content, skill_id, lang),
                "reason": reason,
                "reason_text": reason_text(content, reason, lang),
                "observed_misconceptions": [
                    observed_misconception(content, misconception_id, count, lang)
                    for misconception_id, count in by_skill.get(skill_id, {}).items()
                ],
                "resources": [
                    resource.model_dump(exclude=INTERNAL_RESOURCE_FIELDS)
                    for resource in [
                        *resources_for(
                            content, skill_id, lang, region, audience="tutor"
                        ),
                        *resources_for(
                            content,
                            skill_id,
                            learner_lang or lang,
                            region,
                            audience="learner",
                        ),
                    ]
                ],
                "suggested_practice": SUGGESTED_PRACTICE[reason["code"]],
            }
        )
    return plan
