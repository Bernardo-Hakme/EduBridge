"""``manage.py simulate``: the engine simulation (same as ``python -m app.sim``).

The simulation is pure Python (no database); this command only forwards its
arguments, for example ``manage.py simulate --n 200 --engine v1``.
"""

import sys

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Run ``app.sim.main`` with the remaining command-line arguments."""

    help = "Engine simulation with synthetic learners (SIMULATED, not real children)."

    def run_from_argv(self, argv: list[str]) -> None:
        """Hand every argument after ``simulate`` to ``app.sim``'s parser."""
        from app import sim

        sys.argv = ["python -m app.sim", *argv[2:]]
        sim.main()

    def handle(self, *args, **options) -> None:
        """Run the simulation with default arguments (``call_command`` path)."""
        from app import sim

        sys.argv = ["python -m app.sim"]
        sim.main()
