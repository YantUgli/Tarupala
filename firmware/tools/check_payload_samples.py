"""Validate the sample payloads written by `pio test -e native`.

Usage (from firmware/):
    uv run --quiet --no-project --with jsonschema --with rfc3339-validator \
        python tools/check_payload_samples.py ../contracts/device-payload.schema.json .pio/test-out
"""

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

# Samples the native tests must produce, and what each one has to show.
EXPECTED = {
    "full.json": {"sensors": ["ir1", "btn1", "us1"], "time_ok": True},
    "no_us1.json": {"sensors": ["ir1", "btn1"], "time_ok": True},
    "no_clock.json": {"sensors": ["ir1", "btn1", "us1"], "time_ok": False},
}


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    schema = json.loads(Path(sys.argv[1]).read_text())
    out_dir = Path(sys.argv[2])
    validator = Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)

    failed = False
    for name, expect in EXPECTED.items():
        path = out_dir / name
        if not path.exists():
            print(f"GAGAL {name}: berkas tidak ada (jalankan pio test -e native dulu)")
            failed = True
            continue
        payload = json.loads(path.read_text())
        errors = [f"{'/'.join(map(str, e.path)) or '(akar)'}: {e.message}" for e in validator.iter_errors(payload)]
        sensors = [r["sensor"] for r in payload.get("readings", [])]
        if sensors != expect["sensors"]:
            errors.append(f"sensor {sensors} != {expect['sensors']}")
        if payload.get("time_ok") is not expect["time_ok"]:
            errors.append(f"time_ok {payload.get('time_ok')} != {expect['time_ok']}")
        if payload.get("time_ok") is False and payload.get("sent_at") is not None:
            errors.append("sent_at harus null bila time_ok false")
        if errors:
            failed = True
            for err in errors:
                print(f"GAGAL {name}: {err}")
        else:
            print(f"OK  {name}")
    if failed:
        return 1
    print(f"OK  payload firmware: {len(EXPECTED)} contoh sah terhadap {Path(sys.argv[1]).name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
