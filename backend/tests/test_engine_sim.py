"""Simulation harness: loose sanity checks only (SIMULATED, not real children)."""

import json
import random

from sqlmodel import Session, select

from app.content.loader import load_content
from app.db import create_db_and_tables, engine
from app.engine.graph import SkillGraph
from app.models import Cohort, Student, TestSession
from app.seed import DEMO_JOIN_CODE, DEMO_STUDENTS, seed_demo_data
from app.sim import (
    LABEL,
    SimulationReport,
    SyntheticLearner,
    run_simulation,
    simulate_learner,
)


def test_questions_never_exceed_the_budget() -> None:
    report = run_simulation(n=60, seed=3, max_questions=10)
    assert max(report.questions) <= 10


def test_same_seed_gives_same_report() -> None:
    first = run_simulation(n=40, seed=7)
    second = run_simulation(n=40, seed=7)
    assert first.summary() == second.summary()
    assert first.render() == second.render()


def test_report_is_labelled_as_simulated() -> None:
    lines = run_simulation(n=5, seed=1).render().splitlines()
    assert lines[0] == LABEL and lines[-1] == LABEL


def test_synthetic_mastery_is_closed_under_prerequisites() -> None:
    graph = SkillGraph.from_skills(load_content().active_skills())
    for index in range(50):
        learner = SyntheticLearner.sample(graph, random.Random(index), 0.8)
        for skill_id in learner.mastered:
            assert (
                set(graph.prerequisites(skill_id, transitive=True)) <= learner.mastered
            )


def test_noise_free_learner_is_diagnosed_exactly() -> None:
    """Sanity check of the metric code: no guessing and no slips."""
    content = load_content()
    graph = SkillGraph.from_skills(content.active_skills())
    report = SimulationReport(n=30, seed=0, max_questions=200)
    for index in range(30):
        rng = random.Random(index)
        learner = SyntheticLearner.sample(graph, rng, rng.uniform(0.5, 1.0))
        learner.guess_rate = learner.slip_rate = 0.0
        _, outcome = simulate_learner(content, learner, 3, f"exact-{index}", 200)
        report.outcomes.append(outcome)
    summary = report.summary()
    assert summary["misdiagnosed_mean"] == 0
    assert summary["root_cause_precision"] == 1.0
    assert summary["root_cause_recall"] == 1.0


def test_seed_creates_one_simulated_session_per_demo_student() -> None:
    create_db_and_tables()
    with Session(engine) as db:
        seed_demo_data(db)
        seed_demo_data(db)
        cohort = db.exec(select(Cohort).where(Cohort.join_code == DEMO_JOIN_CODE)).one()
        students = db.exec(select(Student).where(Student.cohort_id == cohort.id)).all()
        assert len(students) == len(DEMO_STUDENTS)
        for student in students:
            sessions = db.exec(
                select(TestSession).where(TestSession.student_id == student.id)
            ).all()
            assert [s.status for s in sessions] == ["finished"]
            result = json.loads(sessions[0].result_json)
            assert result["is_simulated"] is True
            assert sessions[0].question_count == result["questions_asked"]
