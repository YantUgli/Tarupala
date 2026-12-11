import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class FakeIngest:
    """Ingest stand-in on 127.0.0.1: replies with the queued (status, body) pairs, then repeats the last one."""

    def __init__(self) -> None:
        self.replies: list[tuple[int, dict]] = [(200, {"accepted": True, "duplicate": False, "next_interval_s": 5})]
        self.requests: list[dict] = []
        self.received = threading.Event()
        self.lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(length))
                with fake.lock:
                    fake.requests.append({"headers": dict(self.headers), "body": body, "path": self.path})
                    status, reply = fake.replies.pop(0) if len(fake.replies) > 1 else fake.replies[0]
                data = json.dumps(reply).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                fake.received.set()

            def log_message(self, *args: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/api/v1/ingest"
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)

    def count(self) -> int:
        with self.lock:
            return len(self.requests)


@pytest.fixture
def fake_ingest() -> Iterator[FakeIngest]:
    fake = FakeIngest()
    fake.thread.start()
    yield fake
    fake.server.shutdown()
    fake.server.server_close()
