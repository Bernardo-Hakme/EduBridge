"""Idempotent fictional demo data: ``python -m app.seed [--reset]``.

Creates one cohort with join code ``DEMO`` and twelve fictional students
``Demo-01`` ... ``Demo-12``. Running it again adds nothing that already exists.
``--reset`` deletes the local SQLite file first (demo data only).

No real person is represented. Aliases, age bands and languages are made up.
"""

import argparse
from dataclasses import dataclass

from sqlmodel import Session, select

from app.config import settings
from app.db import create_db_and_tables, engine, sqlite_file
from app.models import Cohort, Student

DEMO_JOIN_CODE = "DEMO"
DEMO_COHORT_NAME = "Demo cohort (fictional learners, simulated answers)"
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


def seed_demo_data(db: Session) -> SeedReport:
    """Create the demo cohort and students if they are missing.

    Args:
        db: Open database session; committed on success.

    Returns:
        SeedReport: Counts of newly created rows.
    """
    report = SeedReport()
    cohort = db.exec(select(Cohort).where(Cohort.join_code == DEMO_JOIN_CODE)).first()
    if cohort is None:
        cohort = Cohort(name=DEMO_COHORT_NAME, join_code=DEMO_JOIN_CODE)
        db.add(cohort)
        db.flush()
        report.cohort_created = True
    existing = set(
        db.exec(select(Student.alias).where(Student.cohort_id == cohort.id)).all()
    )
    for alias, age_band, ui_lang in DEMO_STUDENTS:
        if alias in existing:
            continue
        db.add(
            Student(
                cohort_id=cohort.id, alias=alias, age_band=age_band, ui_lang=ui_lang
            )
        )
        report.students_created += 1
    db.commit()
    return report


def reset_database() -> None:
    """Delete the local SQLite database file (and its WAL side files).

    Raises:
        RuntimeError: If the configured database is not a local SQLite file.
    """
    path = sqlite_file(settings.database_url)
    if path is None:
        raise RuntimeError("--reset only supports a file-backed SQLite database")
    engine.dispose()
    for suffix in ("", "-wal", "-shm"):
        candidate = path.with_name(path.name + suffix)
        candidate.unlink(missing_ok=True)


def main() -> None:
    """Create tables if needed, seed the demo cohort and print a summary."""
    parser = argparse.ArgumentParser(description="Seed fictional demo data.")
    parser.add_argument(
        "--reset", action="store_true", help="delete the local SQLite file first"
    )
    args = parser.parse_args()
    if args.reset:
        reset_database()
    create_db_and_tables()
    with Session(engine) as db:
        report = seed_demo_data(db)
    print(
        f"Demo cohort {DEMO_JOIN_CODE}: "
        f"{'created' if report.cohort_created else 'already present'}; "
        f"{report.students_created} fictional student(s) added."
    )


if __name__ == "__main__":
    main()
