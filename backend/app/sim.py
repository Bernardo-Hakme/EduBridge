"""Simulation harness: run the real engine against synthetic learners.

Usage (from ``backend/``)::

    python -m app.sim --n 500 --seed 1

SIMULATED, not results with children. The numbers describe how the engine's
rules behave on a simple statistical model of learners; they say nothing about
real children.

Learner model:
    * Age band uniform in 1-5.
    * An ability ``p`` uniform in [0.5, 1.0]. Walking the skill graph in
      topological order, a skill is mastered with probability ``p`` if all of
      its prerequisites are mastered, otherwise it is not. The mastery set is
      therefore closed under prerequisites.
    * Mastered skill: correct with probability 0.9 (slip rate 10%).
      Unmastered skill: correct with probability 1/3 (guess rate).
      A wrong answer picks one of the wrong options uniformly.

Metrics (over in-scope skills, i.e. active skills up to the age band):
    * questions asked: mean and 90th percentile (nearest rank);
    * root-cause precision and recall against the true frontier (unmastered
      skills whose direct prerequisites are all mastered), micro-averaged;
    * misdiagnosed skills per learner: final state contradicts the truth
      (``mastered``/``inferred_mastered`` but not mastered, or
      ``gap``/``blocked`` but mastered). ``unknown`` is counted separately.
"""

import argparse
import math
import random
from dataclasses import dataclass, field
from statistics import mean

from app.content.loader import Content, get_content
from app.content.models import ItemDef
from app.engine.adaptive import (
    RULES_V1,
    DiagnosticRun,
    EngineRules,
    SkillStatus,
    rules_for,
)
from app.engine.graph import SkillGraph

LABEL = "SIMULATED, not results with children"
GUESS_RATE = 1 / 3
SLIP_RATE = 0.10
ABILITY_RANGE = (0.5, 1.0)
# Populations: (age bands, ability range). "older" models older learners with
# interrupted schooling: age bands 4-5 and many gaps.
POPULATIONS = {
    "default": ((1, 2, 3, 4, 5), ABILITY_RANGE),
    "older": ((4, 5), (0.3, 0.8)),
}
DEFAULT_MAX_QUESTIONS = 24


@dataclass
class SyntheticLearner:
    """A learner with a known true mastery set (closed under prerequisites)."""

    mastered: frozenset[str]
    rng: random.Random
    guess_rate: float = GUESS_RATE
    slip_rate: float = SLIP_RATE

    @classmethod
    def sample(
        cls, graph: SkillGraph, rng: random.Random, ability: float
    ) -> "SyntheticLearner":
        """Draw a mastery set: each skill whose prerequisites are mastered is
        mastered with probability ``ability``."""
        mastered: set[str] = set()
        for skill_id in graph.order:
            prereqs_mastered = all(p in mastered for p in graph.prerequisites(skill_id))
            if prereqs_mastered and rng.random() < ability:
                mastered.add(skill_id)
        return cls(frozenset(mastered), rng)

    def answer(self, item: ItemDef) -> str:
        """Return the chosen option ID (slip on mastered, guess on unmastered)."""
        p_correct = (
            1 - self.slip_rate if item.skill in self.mastered else self.guess_rate
        )
        if self.rng.random() < p_correct:
            return item.correct_option_id
        wrong = [opt.id for opt in item.options if opt.id != item.correct_option_id]
        return self.rng.choice(wrong)


def true_frontier(
    graph: SkillGraph, mastered: frozenset[str], scope: set[str]
) -> set[str]:
    """Return in-scope unmastered skills whose direct prerequisites are mastered."""
    return {
        skill_id
        for skill_id in scope
        if skill_id not in mastered
        and all(p in mastered for p in graph.prerequisites(skill_id))
    }


@dataclass
class LearnerOutcome:
    """Per-learner simulation result."""

    questions: int
    hit_max: bool
    predicted_roots: set[str]
    true_roots: set[str]
    misdiagnosed: int
    undecided: int


@dataclass
class SimulationReport:
    """Aggregated simulation metrics."""

    n: int
    seed: int
    max_questions: int
    outcomes: list[LearnerOutcome] = field(default_factory=list)
    guess_rate: float = GUESS_RATE
    slip_rate: float = SLIP_RATE
    engine_version: str = RULES_V1.version
    population: str = "default"

    @property
    def questions(self) -> list[int]:
        return [outcome.questions for outcome in self.outcomes]

    def summary(self) -> dict[str, float]:
        """Return the headline metrics."""
        questions = sorted(self.questions)
        p90 = questions[max(0, math.ceil(0.9 * len(questions)) - 1)]
        tp = sum(len(o.predicted_roots & o.true_roots) for o in self.outcomes)
        predicted = sum(len(o.predicted_roots) for o in self.outcomes)
        true = sum(len(o.true_roots) for o in self.outcomes)
        return {
            "questions_mean": mean(questions),
            "questions_p90": p90,
            "questions_max": questions[-1],
            "hit_max_share": mean(o.hit_max for o in self.outcomes),
            "root_cause_precision": tp / predicted if predicted else float("nan"),
            "root_cause_recall": tp / true if true else float("nan"),
            "predicted_root_causes": predicted,
            "true_frontier_skills": true,
            "learners_without_frontier": sum(not o.true_roots for o in self.outcomes),
            "misdiagnosed_mean": mean(o.misdiagnosed for o in self.outcomes),
            "undecided_mean": mean(o.undecided for o in self.outcomes),
        }

    def render(self) -> str:
        """Return the human-readable report, labelled as simulated."""
        s = self.summary()
        lines = [
            LABEL,
            f"learners: {self.n} (seed {self.seed}, "
            f"max_questions {self.max_questions}, "
            f"guess rate {self.guess_rate:.3f}, slip rate {self.slip_rate:.2f}, "
            f"population {self.population}: age bands "
            f"{POPULATIONS[self.population][0]}, ability ~ "
            f"U{POPULATIONS[self.population][1]}, engine {self.engine_version})",
            f"questions asked: mean {s['questions_mean']:.2f}, "
            f"p90 {s['questions_p90']}, max {s['questions_max']}",
            f"runs stopped early (budget or wrong streak): {s['hit_max_share']:.1%}",
            f"root-cause precision: {s['root_cause_precision']:.3f} "
            f"({s['predicted_root_causes']} predicted)",
            f"root-cause recall: {s['root_cause_recall']:.3f} "
            f"({s['true_frontier_skills']} true frontier skills; "
            f"{s['learners_without_frontier']} learners had none in scope)",
            "misdiagnosed in-scope skills per learner: mean "
            f"{s['misdiagnosed_mean']:.2f}",
            f"undecided (unknown) in-scope skills per learner: mean "
            f"{s['undecided_mean']:.2f}",
            LABEL,
        ]
        return "\n".join(lines)


def simulate_learner(
    content: Content,
    learner: SyntheticLearner,
    age_band: int,
    session_key: str,
    max_questions: int,
    rules: EngineRules = RULES_V1,
) -> tuple[DiagnosticRun, LearnerOutcome]:
    """Run one diagnostic for ``learner`` and score it against the truth."""
    run = DiagnosticRun(content, age_band, session_key, max_questions, rules)
    while (item := run.next_item()) is not None:
        chosen = item.option(learner.answer(item))
        correct = chosen.id == item.correct_option_id
        run.record(item, correct, None if correct else chosen.misconception)
    result = run.result(is_simulated=True)
    states = run.assessments(final=True)
    scope = {
        skill.id for skill in content.active_skills() if skill.band <= run.scope_band
    }
    misdiagnosed = undecided = 0
    for skill_id in scope:
        status = states[skill_id].status
        truly = skill_id in learner.mastered
        if status is SkillStatus.UNKNOWN:
            undecided += 1
        elif (status in (SkillStatus.MASTERED, SkillStatus.INFERRED_MASTERED)) != truly:
            misdiagnosed += 1
    outcome = LearnerOutcome(
        questions=run.questions_asked,
        hit_max=result["stopped_reason"] != "complete",
        predicted_roots=set(result["root_causes"]),
        true_roots=true_frontier(run.graph, learner.mastered, scope),
        misdiagnosed=misdiagnosed,
        undecided=undecided,
    )
    return run, outcome


def run_simulation(
    n: int,
    seed: int,
    max_questions: int = DEFAULT_MAX_QUESTIONS,
    content: Content | None = None,
    guess_rate: float = GUESS_RATE,
    slip_rate: float = SLIP_RATE,
    engine: str = "v1",
    population: str = "default",
) -> SimulationReport:
    """Simulate ``n`` learners deterministically from ``seed``.

    ``guess_rate`` and ``slip_rate`` default to the specified 1/3 and 10%;
    other values are for sensitivity checks only.
    """
    content = content or get_content()
    graph = SkillGraph.from_skills(content.active_skills())
    report = SimulationReport(
        n=n,
        seed=seed,
        max_questions=max_questions,
        guess_rate=guess_rate,
        slip_rate=slip_rate,
        engine_version=rules_for(engine).version,
        population=population,
    )
    age_bands, ability_range = POPULATIONS[population]
    for index in range(n):
        rng = random.Random(f"sim:{seed}:{index}")
        age_band = rng.choice(age_bands)
        ability = rng.uniform(*ability_range)
        learner = SyntheticLearner.sample(graph, rng, ability)
        learner.guess_rate, learner.slip_rate = guess_rate, slip_rate
        _, outcome = simulate_learner(
            content,
            learner,
            age_band,
            f"sim-{seed}-{index}",
            max_questions,
            rules_for(engine),
        )
        report.outcomes.append(outcome)
    return report


def main() -> None:
    """Parse arguments, run the simulation and print the labelled report."""
    parser = argparse.ArgumentParser(description=f"Engine simulation ({LABEL}).")
    parser.add_argument("--n", type=int, default=500, help="number of learners")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--max-questions", type=int, default=DEFAULT_MAX_QUESTIONS)
    parser.add_argument(
        "--guess-rate", type=float, default=GUESS_RATE, help="sensitivity checks only"
    )
    parser.add_argument(
        "--slip-rate", type=float, default=SLIP_RATE, help="sensitivity checks only"
    )
    parser.add_argument("--engine", choices=["v1", "v2"], default="v2")
    parser.add_argument("--population", choices=list(POPULATIONS), default="default")
    args = parser.parse_args()
    report = run_simulation(
        args.n,
        args.seed,
        args.max_questions,
        guess_rate=args.guess_rate,
        slip_rate=args.slip_rate,
        engine=args.engine,
        population=args.population,
    )
    print(report.render())


if __name__ == "__main__":
    main()
