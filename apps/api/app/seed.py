"""Load the demo cooperative's master data from SPEC_DIR/fixtures (A02).

    uv run python -m app.seed                                  # T = now
    uv run python -m app.seed --at 2026-12-16T08:55:00+07:00   # fixed T (tests, rehearsals)

Not run automatically when the api starts; re-loading during a demo is resetDemo (A03).
"""

import argparse
import logging
import sys
from datetime import datetime

from app.config import get_settings
from app.db import get_sessionmaker
from app.logging_setup import setup_logging
from app.services.seed import SeedRefused, load_master_data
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
            master = load_master_data(session, load_demo_fixture(), now, settings)
    except SeedRefused as exc:
        logger.error("pemuatan ditolak", extra={"reason": str(exc)})
        return 2
    print(f"OK  data induk {master.cooperative['name']} dimuat untuk T = {now.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
