"""Run the parity scenario in a fresh process against one backend.

Usage (from ``backend/``)::

    python -m tests.parity.run --variant dist --out /tmp/dist.json.gz
    python -m tests.parity.run --variant nodist --compare

``--compare`` checks the run against the golden transcript recorded from the
original FastAPI backend (before the Django migration) and exits non-zero on
any difference. ``--record`` overwrites the golden transcript with the
current backend's behavior; only do that for a deliberate API change, and
review the difference first.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from tests.parity.harness import (
    GOLDEN_DIR,
    PARITY_ENV,
    Clock,
    Recorder,
    differences,
    dump_database,
    install_determinism,
    load_transcript,
    make_stub_dist,
    save_transcript,
)


def _django_backend():
    import httpx
    from django.core.wsgi import get_wsgi_application

    from app.db import bootstrap_database
    from app.seed import seed_demo_data

    bootstrap_database(verbosity=0)
    client = httpx.Client(
        transport=httpx.WSGITransport(app=get_wsgi_application()),
        base_url="http://testserver",
    )
    return client, seed_demo_data


def run(variant: str) -> dict[str, Any]:
    workdir = Path(tempfile.mkdtemp(prefix="edubridge-parity-"))
    database = workdir / "parity.db"
    os.environ.update(PARITY_ENV)
    os.environ["DATABASE_URL"] = f"sqlite:///{database}"
    dist = make_stub_dist(workdir) if variant == "dist" else None
    os.environ["FRONTEND_DIST"] = str(dist) if dist else "/nonexistent-dist"

    os.environ["DJANGO_SETTINGS_MODULE"] = "edubridge.settings.test"
    import django

    django.setup()
    clock = Clock()
    install_determinism(clock)
    client, seed = _django_backend()

    from tests.parity import scenario

    recorder = Recorder(client, clock)
    scenario.run(recorder, seed, with_dist=dist is not None)
    return {
        "variant": variant,
        "exchanges": recorder.exchanges,
        "database": dump_database(database),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", choices=["dist", "nodist"], required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()

    transcript = run(args.variant)
    golden = GOLDEN_DIR / f"{args.variant}.json.gz"
    if args.out:
        save_transcript(args.out, transcript)
    if args.record:
        save_transcript(golden, transcript)
        print(f"recorded {len(transcript['exchanges'])} exchanges to {golden}")
    if args.compare:
        problems = list(differences(load_transcript(golden), transcript))
        for line in problems[:40]:
            print(line)
        if problems:
            print(f"{len(problems)} difference(s)")
            return 1
        print(
            f"parity ok: {len(transcript['exchanges'])} exchanges, database identical"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
