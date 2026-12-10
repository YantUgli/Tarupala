import json
import os
import signal
import subprocess
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]


def test_worker_starts_logs_ready_as_json_and_stops_on_sigterm():
    proc = subprocess.Popen(
        [sys.executable, "-m", "app.worker"],
        cwd=API_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "APP_ENV": "dev", "WA_SENDER": "preview"},
    )
    try:
        lines = [json.loads(proc.stdout.readline()) for _ in range(2)]  # every stdout line is JSON
        ready = next(line for line in lines if line["msg"] == "worker siap")
        assert ready["level"] == "info"
        assert ready["app_env"] == "dev"
        proc.send_signal(signal.SIGTERM)
        assert proc.wait(timeout=10) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
