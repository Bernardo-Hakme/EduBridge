"""Idempotent fictional demo data: ``python -m app.seed [--reset]``.

Also available as ``python manage.py seed [--reset]``.

Creates one cohort with join code ``DEMO`` and twelve fictional students
``Demo-01`` ... ``Demo-12``. Each student gets one finished diagnostic whose
answers come from a synthetic learner (``app.sim``) run through the real
engine and session service, so the cohort heatmap shows real engine output on
SIMULATED learners. Results are stored with ``is_simulated: true``.

Running it again adds nothing that already exists. ``--reset`` deletes the
local SQLite file first (demo data only).

No real person is represented. Aliases, age bands and languages are made up.

Model imports are deferred so ``python -m app.seed`` can configure Django
first.
"""

import os
import random
import sys
from dataclasses import dataclass

from django.db import transaction

from app.config import settings
from app.content.loader import Content, get_content
from app.db import sqlite_file
from app.engine.graph import SkillGraph
from app.sim import ABILITY_RANGE, SyntheticLearner

DEMO_JOIN_CODE = "DEMO"
DEMO_COHORT_NAME = "Demo cohort (fictional learners, simulated answers)"
DEMO_REGION = "DE"
# (alias, age band, UI language): fictional, chosen to spread over bands.
DEMO_STUDENTS: tuple[tuple[str, int, str], ...] = (
    ("Demo-01", 1, "en"),
    ("Demo-02", 1, "de"),
    ("Demo-03", 2, "uk"),
    ("Demo-04", 2, "en"),
    ("Demo-05", 2, "de"),
    ("Demo-06", 3, "en"),
    ("Demo-07", 3, "de"),
    ("Demo-08", 3, "uk"),
    ("Demo-09", 3, "en"),
    ("Demo-10", 4, "de"),
    ("Demo-11", 4, "uk"),
    ("Demo-12", 5, "en"),
)


@dataclass
class SeedReport:
    """What one seed run created."""

    cohort_created: bool = False
    students_created: int = 0
    sessions_simulated: int = 0


def seed_demo_data() -> SeedReport:
    """Create the demo cohort and students if they are missing.

    Returns:
        SeedReport: Counts of newly created rows.
    """
    from app.models import Cohort, Student

    report = SeedReport()
    with transaction.atomic():
        cohort = Cohort.objects.filter(join_code=DEMO_JOIN_CODE).first()
        if cohort is None:
            cohort = Cohort(
                name=DEMO_COHORT_NAME, join_code=DEMO_JOIN_CODE, region=DEMO_REGION
            )
            cohort.save(force_insert=True)
            report.cohort_created = True
        existing = set(
            Student.objects.filter(cohort_id=cohort.id).values_list("alias", flat=True)
        )
        for alias, age_band, ui_lang in DEMO_STUDENTS:
            if alias in existing:
                continue
            Student(
                cohort_id=cohort.id, alias=alias, age_band=age_band, ui_lang=ui_lang
            ).save(force_insert=True)
            report.students_created += 1
    content = get_content()
    students = list(Student.objects.filter(cohort_id=cohort.id))
    for student in sorted(students, key=lambda row: row.alias):
        if _has_finished_session(student):
            continue
        simulate_session(content, student)
        report.sessions_simulated += 1
    return report


def _has_finished_session(student) -> bool:
    """Return whether ``student`` already has a finished session."""
    from app.models import TestSession

    return TestSession.objects.filter(student_id=student.id, status="finished").exists()


def simulate_session(content: Content, student):
    """Run one diagnostic for ``student`` with a synthetic learner.

    The learner's true mastery set and answers are seeded from the alias, so
    the demo data is reproducible. Unfinished sessions are marked abandoned.

    Returns:
        TestSession: The finished, simulated session.
    """
    from app.diagnostic import current_item, start_session, submit_answer
    from app.models import TestSession

    with transaction.atomic():
        for stale in TestSession.objects.filter(
            student_id=student.id, status="in_progress"
        ):
            stale.status = "abandoned"
            stale.save()
    rng = random.Random(f"demo:{student.alias}")
    graph = SkillGraph.from_skills(content.active_skills())
    learner = SyntheticLearner.sample(graph, rng, rng.uniform(*ABILITY_RANGE))
    outcome = start_session(
        content,
        student,
        ui_lang=student.ui_lang,
        max_questions=settings.engine_max_questions,
    )
    session = outcome.session
    while (item := current_item(content, session)) is not None:
        outcome = submit_answer(
            content,
            session,
            student,
            item_id=item.id,
            chosen_option_id=learner.answer(item),
            max_questions=settings.engine_max_questions,
            is_simulated=True,
        )
        session = outcome.session
    return session


def reset_database() -> None:
    """Delete the local SQLite database file (and its WAL side files).

    Raises:
        RuntimeError: If the configured database is not a local SQLite file.
    """
    from django.db import connections

    path = sqlite_file(settings.database_url)
    if path is None:
        raise RuntimeError("--reset only supports a file-backed SQLite database")
    connections.close_all()
    for suffix in ("", "-wal", "-shm"):
        candidate = path.with_name(path.name + suffix)
        candidate.unlink(missing_ok=True)


def run(reset: bool = False) -> SeedReport:
    """Optionally reset, create the tables if needed, then seed.

    Returns:
        SeedReport: What was created.
    """
    from app.db import bootstrap_database

    if reset:
        reset_database()
    bootstrap_database(verbosity=0)
    return seed_demo_data()


def summary(report: SeedReport) -> str:
    """Return the one-line report printed by the seed command."""
    return (
        f"Demo cohort {DEMO_JOIN_CODE}: "
        f"{'created' if report.cohort_created else 'already present'}; "
        f"{report.students_created} fictional student(s) added; "
        f"{report.sessions_simulated} SIMULATED session(s) added."
    )


def main() -> None:
    """``python -m app.seed [--reset]``: same as ``manage.py seed``."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "edubridge.settings.dev")
    from django.core.management import execute_from_command_line

    execute_from_command_line(["manage.py", "seed", *sys.argv[1:]])


if __name__ == "__main__":
    main()
