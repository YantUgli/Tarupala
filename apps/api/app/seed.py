"""Load the demo cooperative from SPEC_DIR/fixtures: master data, history replay and records (A02 + A03).

    uv run python -m app.seed                                  # T = now
    uv run python -m app.seed --at 2026-12-16T08:55:00+07:00   # fixed T (tests, rehearsals)

For an empty database (no demo_mode or admin session needed). Same loader as resetDemo
(app/services/demo.py), so a fresh database is already in the demo starting state. Not run when the api starts.
"""

import argparse
import logging
import sys
from datetime import datetime

from app.config import get_settings
from app.db import get_sessionmaker
from app.logging_setup import setup_logging
from app.services.demo import load_demo_cooperative
from app.services.seed import SeedRefused
from app.spec import load_demo_fixture
from app.timeutil import utc_now

logger = logging.getLogger("app.seed")


def parse_at(value: str) -> datetime:
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise argparse.ArgumentTypeError("--at needs a timezone offset, e.g. 2026-12-16T08:55:00+07:00")
    return moment


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.seed", description=__doc__.splitlines()[0])
    parser.add_argument("--at", type=parse_at, default=None, help="load time T (ISO 8601 with offset)")
    args = parser.parse_args(argv)

    setup_logging()
    now = args.at or utc_now()
    settings = get_settings()
    try:
        with get_sessionmaker()() as session, session.begin():
            data = load_demo_fixture()
            load_demo_cooperative(session, data, now, settings)
    except SeedRefused as exc:
        logger.error("pemuatan ditolak", extra={"reason": str(exc)})
        return 2
    print(f"OK  data induk + riwayat {data['cooperative']['name']} dimuat untuk T = {now.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
