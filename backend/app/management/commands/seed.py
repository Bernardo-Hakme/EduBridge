"""``manage.py seed [--reset]``: the fictional demo cohort (see ``app.seed``)."""

from django.core.management.base import BaseCommand

from app.seed import run, summary


class Command(BaseCommand):
    """Create tables if needed, seed the demo cohort and print a summary."""

    help = "Seed fictional demo data."

    def add_arguments(self, parser) -> None:
        """Add ``--reset``."""
        parser.add_argument(
            "--reset", action="store_true", help="delete the local SQLite file first"
        )

    def handle(self, *args, **options) -> None:
        """Run the seed and print the same summary as before."""
        self.stdout.write(summary(run(reset=options["reset"])))
