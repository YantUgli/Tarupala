"""`python -m simulator`: sends for TRP-SIM-02..04 until stopped (SIGTERM/SIGINT)."""

import logging
import os
import signal
import sys
import threading

from simulator.core import Config, ConfigError, Sender, SimDevice, run


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )
    log = logging.getLogger("simulator")
    try:
        config = Config.from_env(os.environ)
    except ConfigError as exc:
        log.error("refusing to start: %s", exc)
        return 2

    stop = threading.Event()

    def _stop(signum: int, _frame: object) -> None:
        log.info("stopping on %s", signal.Signals(signum).name)
        stop.set()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    devices = [SimDevice(device_id, key) for device_id, key in config.devices]
    log.info(
        "start devices=%s url=%s max_interval_s=%g",
        ",".join(d.device_id for d in devices),
        config.ingest_url,
        config.max_interval_s,
    )
    run(devices, Sender(config.ingest_url, config.max_interval_s), stop)
    return 0


if __name__ == "__main__":
    sys.exit(main())
