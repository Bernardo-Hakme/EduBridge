"""SecondChance adaptive diagnostic engine.

Purpose:
    Decide which skill and item to serve next and what each skill's state is,
    from the evidence gathered so far. The engine is pure: a
    :class:`DiagnosticRun` is rebuilt from stored answers on every request, so
    the same answers always give the same states and the same next item.

Rules (see docs/ADAPTIVE_ENGINE.md for the worked example):
    1. ``start_band = max(1, age_band - 1)``; the first probe is the active
       keystone with the median depth in the start band. Skills up to the
       learner's age band are in scope.
    2. Items are never repeated. A non-keystone is decided by one item
       (confidence 0.6). A keystone needs two: 2/2 mastered (0.9), 0/2 gap
       (0.9), 1/2 gets a third item if one is available (majority decides,
       0.7), otherwise gap (0.5).
    3. A mastered keystone makes its untested transitive prerequisites
       ``inferred_mastered``. A gap makes its untested dependents ``blocked``
       and its unknown prerequisites are probed, deepest (highest depth) first.
    4. Response times are stored by the caller but never used here.
    5. Stop when no in-scope unknown skill remains, or after ``max_questions``.

Errors:
    ``ValueError`` for evidence about unknown or inactive skills.
"""

import hashlib
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.content.loader import Content
from app.content.models import LANGUAGE_LOAD_RANK, ItemDef
from app.content.registry import build_item, parse_generated_id
from app.engine import ENGINE_VERSION
from app.engine.graph import SkillGraph
from app.engine.planner import order_gaps

NON_KEYSTONE_CONFIDENCE = 0.6
KEYSTONE_UNANIMOUS_CONFIDENCE = 0.9
KEYSTONE_MAJORITY_CONFIDENCE = 0.7
KEYSTONE_SPLIT_CONFIDENCE = 0.5
GENERATOR_SEED_ATTEMPTS = 20
SEED_MODULUS = 2**31 - 1


class SkillStatus(StrEnum):
    """State of one skill in one session."""

    UNKNOWN = "unknown"
    MASTERED = "mastered"
    GAP = "gap"
    INFERRED_MASTERED = "inferred_mastered"
    BLOCKED = "blocked"


KNOWN_MASTERED = (SkillStatus.MASTERED, SkillStatus.INFERRED_MASTERED)


@dataclass(frozen=True)
class Evidence:
    """One scored answer. ``item`` is the item as it was served."""

    item: ItemDef
    correct: bool
    misconception_id: str | None = None

    @property
    def skill_id(self) -> str:
        """Return the skill the item tests."""
        return self.item.skill


@dataclass(frozen=True)
class SkillAssessment:
    """Engine view of one skill: status, confidence and evidence counts."""

    skill_id: str
    status: SkillStatus
    confidence: float
    source: str  # "tested" or "inferred"
    n_items: int = 0
    n_correct: int = 0

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-ready dictionary."""
        return {
            "status": self.status.value,
            "confidence": self.confidence,
            "source": self.source,
            "n_items": self.n_items,
            "n_correct": self.n_correct,
        }


def start_band_for(age_band: int) -> int:
    """Return the band the diagnostic starts in: one below the age band."""
    return max(1, age_band - 1)


def derive_seed(*parts: object) -> int:
    """Return a deterministic non-negative seed from ``parts``."""
    text = ":".join(str(part) for part in parts)
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:12], 16) % SEED_MODULUS


def resolve_item(content: Content, item_id: str) -> ItemDef | None:
    """Return the static or generated item with ``item_id``, or ``None``."""
    item = content.item_by_id.get(item_id)
    if item is not None:
        return item
    parsed = parse_generated_id(item_id)
    if parsed is None or parsed[0] not in content.generators:
        return None
    return build_item(*parsed)


@dataclass
class DiagnosticRun:
    """The adaptive state of one session.

    Args:
        content: Validated content.
        age_band: Learner's age band (1-5). Decides start band and scope.
        session_key: Stable key (the session ID) that seeds generated items.
        max_questions: Hard question budget.
    """

    content: Content
    age_band: int
    session_key: str
    max_questions: int
    evidence: list[Evidence] = field(default_factory=list)
    graph: SkillGraph = field(init=False)

    def __post_init__(self) -> None:
        """Build the active-skill graph and check the age band."""
        if not 1 <= self.age_band <= 5:
            raise ValueError(f"age_band must be 1-5, got {self.age_band}")
        self.graph = SkillGraph.from_skills(self.content.active_skills())

    @property
    def start_band(self) -> int:
        """Band of the first probe."""
        return start_band_for(self.age_band)

    @property
    def scope_band(self) -> int:
        """Highest band that is assessed: the learner's age band."""
        return self.age_band

    @property
    def questions_asked(self) -> int:
        """Number of scored answers."""
        return len(self.evidence)

    # --- Evidence -------------------------------------------------------------

    def record(
        self, item: ItemDef, correct: bool, misconception_id: str | None = None
    ) -> None:
        """Add one scored answer.

        Raises:
            ValueError: If the item's skill is not an active skill.
        """
        if item.skill not in self.graph:
            raise ValueError(f"{item.id} tests inactive or unknown skill {item.skill}")
        self.evidence.append(Evidence(item, correct, misconception_id))

    def _served_signatures(self) -> set[tuple[str, tuple[str, ...]]]:
        return {evidence.item.signature() for evidence in self.evidence}

    def _outcomes(self) -> dict[str, list[bool]]:
        outcomes: dict[str, list[bool]] = {}
        for evidence in self.evidence:
            outcomes.setdefault(evidence.skill_id, []).append(evidence.correct)
        return outcomes

    # --- Item selection -------------------------------------------------------

    def item_for(self, skill_id: str) -> ItemDef | None:
        """Return the next unserved item for ``skill_id``, or ``None``.

        Static items come first, language-light first (then anchors, then
        easier). Generated items follow, seeded from the session and position.
        """
        served = self._served_signatures()
        static = [
            item
            for item in self.content.items_by_skill.get(skill_id, ())
            if item.signature() not in served
        ]
        if static:
            return min(
                static,
                key=lambda item: (
                    LANGUAGE_LOAD_RANK[item.language_load],
                    not item.anchor,
                    item.difficulty,
                ),
            )
        if skill_id not in self.content.generators:
            return None
        seq = self.questions_asked + 1
        for attempt in range(GENERATOR_SEED_ATTEMPTS):
            seed = derive_seed(self.session_key, seq, skill_id, attempt)
            item = build_item(skill_id, seed)
            if item.signature() not in served:
                return item
        return None

    def _has_item(self, skill_id: str) -> bool:
        return self.item_for(skill_id) is not None

    # --- States ---------------------------------------------------------------

    def _decide(
        self, skill_id: str, outcomes: list[bool], final: bool
    ) -> SkillAssessment | None:
        """Return the tested assessment, or ``None`` while more items are due."""
        n_items, n_correct = len(outcomes), sum(outcomes)

        def tested(status: SkillStatus, confidence: float) -> SkillAssessment:
            return SkillAssessment(
                skill_id, status, confidence, "tested", n_items, n_correct
            )

        if not self.content.skill_by_id[skill_id].keystone:
            status = SkillStatus.MASTERED if outcomes[0] else SkillStatus.GAP
            return tested(status, NON_KEYSTONE_CONFIDENCE)
        if n_items >= 3:
            status = SkillStatus.MASTERED if n_correct >= 2 else SkillStatus.GAP
            return tested(status, KEYSTONE_MAJORITY_CONFIDENCE)
        if n_items == 2:
            if n_correct == 2:
                return tested(SkillStatus.MASTERED, KEYSTONE_UNANIMOUS_CONFIDENCE)
            if n_correct == 0:
                return tested(SkillStatus.GAP, KEYSTONE_UNANIMOUS_CONFIDENCE)
            if final or not self._has_item(skill_id):
                return tested(SkillStatus.GAP, KEYSTONE_SPLIT_CONFIDENCE)
            return None
        if final:  # one keystone item is not enough evidence either way
            return tested(SkillStatus.UNKNOWN, 0.0)
        return None

    def assessments(self, final: bool = False) -> dict[str, SkillAssessment]:
        """Return the state of every active skill.

        Args:
            final: Treat the run as stopped: undecided keystones are settled
                (1/2 becomes a 0.5 gap, 1/1 stays unknown).

        Returns:
            dict[str, SkillAssessment]: By skill ID, in topological order.
        """
        states = {
            skill_id: SkillAssessment(skill_id, SkillStatus.UNKNOWN, 0.0, "inferred")
            for skill_id in self.graph.order
        }
        outcomes = self._outcomes()
        for skill_id, results in outcomes.items():
            decided = self._decide(skill_id, results, final)
            states[skill_id] = decided or SkillAssessment(
                skill_id,
                SkillStatus.UNKNOWN,
                0.0,
                "tested",
                len(results),
                sum(results),
            )
        for skill_id in self.graph.order:
            state = states[skill_id]
            if state.status is SkillStatus.MASTERED and self._is_keystone(skill_id):
                for prereq in self.graph.prerequisites(skill_id, transitive=True):
                    if prereq in outcomes:
                        continue
                    current = states[prereq]
                    confidence = max(current.confidence, state.confidence)
                    states[prereq] = SkillAssessment(
                        prereq, SkillStatus.INFERRED_MASTERED, confidence, "inferred"
                    )
        for skill_id in self.graph.order:
            if states[skill_id].status is not SkillStatus.GAP:
                continue
            for dependent in self.graph.dependents(skill_id, transitive=True):
                if dependent in outcomes:
                    continue
                if states[dependent].status is SkillStatus.UNKNOWN:
                    states[dependent] = SkillAssessment(
                        dependent, SkillStatus.BLOCKED, 0.0, "inferred"
                    )
        return states

    def _is_keystone(self, skill_id: str) -> bool:
        return self.content.skill_by_id[skill_id].keystone

    # --- Next skill -----------------------------------------------------------

    def first_probe(self) -> str | None:
        """Return the active keystone with the median depth in the start band.

        Keystones are sorted by (depth, topological order) and the lower median
        is taken. If the start band has no active keystone, lower bands are
        tried in turn.
        """
        for band in range(self.start_band, 0, -1):
            keystones = sorted(
                (
                    skill_id
                    for skill_id in self.graph.order
                    if self._is_keystone(skill_id)
                    and self.content.skill_by_id[skill_id].band == band
                ),
                key=lambda skill_id: (
                    self.graph.depth[skill_id],
                    self.graph.index[skill_id],
                ),
            )
            if keystones:
                return keystones[(len(keystones) - 1) // 2]
        return None

    def _pending_skill(self, states: dict[str, SkillAssessment]) -> str | None:
        """Return the skill whose evidence is still incomplete, if any."""
        if not self.evidence:
            return None
        last = self.evidence[-1].skill_id
        if states[last].status is SkillStatus.UNKNOWN and states[last].n_items:
            return last
        return None

    def next_skill(self) -> str | None:
        """Return the skill to probe next, or ``None`` when the run is over."""
        if self.questions_asked >= self.max_questions:
            return None
        states = self.assessments()
        pending = self._pending_skill(states)
        if pending is not None:
            return pending
        if not self.evidence:
            first = self.first_probe()
            if first is not None and self._has_item(first):
                return first

        def unknown(skill_id: str) -> bool:
            return states[skill_id].status is SkillStatus.UNKNOWN

        gaps = [s for s in self.graph.order if states[s].status is SkillStatus.GAP]
        gap_driven = {
            prereq
            for gap in gaps
            for prereq in self.graph.prerequisites(gap, transitive=True)
            if unknown(prereq)
        }
        for skill_id in sorted(
            gap_driven,
            key=lambda s: (
                -self.graph.depth[s],
                not self._is_keystone(s),
                self.graph.index[s],
            ),
        ):
            if self._has_item(skill_id):
                return skill_id

        in_scope = [
            skill_id
            for skill_id in self.graph.order
            if unknown(skill_id)
            and self.content.skill_by_id[skill_id].band <= self.scope_band
        ]
        for skill_id in sorted(
            in_scope,
            key=lambda s: (
                not self._is_keystone(s),
                -self.graph.depth[s],
                self.graph.index[s],
            ),
        ):
            if self._has_item(skill_id):
                return skill_id
        return None

    def next_item(self) -> ItemDef | None:
        """Return the next item to serve, or ``None`` when the run is over."""
        skill_id = self.next_skill()
        return None if skill_id is None else self.item_for(skill_id)

    @property
    def finished(self) -> bool:
        """Whether no further item will be served."""
        return self.next_skill() is None

    # --- Result ---------------------------------------------------------------

    def result(self, is_simulated: bool = False) -> dict[str, Any]:
        """Return the JSON-ready result stored in ``TestSession.result_json``.

        Args:
            is_simulated: Whether a synthetic learner produced the answers.

        Returns:
            dict[str, Any]: Root causes, ordered gaps with reasons, blocked and
            unverified skills, misconception counts, skill states and versions.
        """
        states = self.assessments(final=True)
        status = {skill_id: state.status for skill_id, state in states.items()}
        gaps = [s for s in self.graph.order if status[s] is SkillStatus.GAP]
        root_causes = [
            gap
            for gap in gaps
            if all(status[p] in KNOWN_MASTERED for p in self.graph.prerequisites(gap))
        ]
        unverified = self.graph.sort(
            prereq
            for gap in gaps
            for prereq in self.graph.prerequisites(gap, transitive=True)
            if status[prereq] is SkillStatus.UNKNOWN
        )
        by_skill: dict[str, Counter[str]] = {}
        for evidence in self.evidence:
            if evidence.misconception_id:
                by_skill.setdefault(evidence.skill_id, Counter())[
                    evidence.misconception_id
                ] += 1
        totals: Counter[str] = Counter()
        for counts in by_skill.values():
            totals.update(counts)
        stopped = (
            "max_questions"
            if self.questions_asked >= self.max_questions
            else "complete"
        )
        return {
            "engine_version": ENGINE_VERSION,
            "content_version": self.content.version,
            "is_simulated": is_simulated,
            "age_band": self.age_band,
            "start_band": self.start_band,
            "scope_band": self.scope_band,
            "max_questions": self.max_questions,
            "questions_asked": self.questions_asked,
            "stopped_reason": stopped,
            "root_causes": root_causes,
            "gaps": order_gaps(self.graph, status, root_causes),
            "blocked": [
                s for s in self.graph.order if status[s] is SkillStatus.BLOCKED
            ],
            "unverified": list(unverified),
            "misconception_counts": dict(sorted(totals.items())),
            "misconceptions_by_skill": {
                skill_id: dict(sorted(counts.items()))
                for skill_id, counts in by_skill.items()
            },
            "language_flags": self.language_flags(),
            "skill_states": {
                skill_id: state.as_dict()
                for skill_id, state in states.items()
                if state.status is not SkillStatus.UNKNOWN or state.n_items
            },
        }

    def language_flags(self) -> list[dict[str, str]]:
        """Return verbal/non-verbal pairs where only the verbal item failed.

        Such a pattern points at reading or language, not the maths skill.
        """
        by_item = {evidence.item.id: evidence for evidence in self.evidence}
        flags = []
        for evidence in self.evidence:
            partner_id = evidence.item.pair
            partner = by_item.get(partner_id) if partner_id else None
            if partner is None or evidence.item.language_load == "none":
                continue
            if (
                partner.item.language_load == "none"
                and partner.correct
                and not evidence.correct
            ):
                flags.append(
                    {
                        "skill_id": evidence.skill_id,
                        "verbal_item_id": evidence.item.id,
                        "nonverbal_item_id": partner.item.id,
                    }
                )
        return flags


def replay(
    content: Content,
    *,
    age_band: int,
    session_key: str,
    max_questions: int,
    answers: Iterable[tuple[str, bool, str | None]],
) -> DiagnosticRun:
    """Rebuild a run from stored ``(item_id, is_correct, misconception_id)`` rows.

    Raises:
        ValueError: If a stored item no longer exists in the content.
    """
    run = DiagnosticRun(content, age_band, session_key, max_questions)
    for item_id, correct, misconception_id in answers:
        item = resolve_item(content, item_id)
        if item is None:
            raise ValueError(f"Item {item_id} is not in content {content.version}")
        run.record(item, correct, misconception_id)
    return run
