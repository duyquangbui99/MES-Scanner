"""Local research dashboard (D5): what the shadow scanner forecast, how fresh and complete its data is, and progress to the v3 checkpoints.

    uv run python scripts/dashboard.py              # then open http://127.0.0.1:8765
    uv run python scripts/dashboard.py --port 8800
    uv run python scripts/dashboard.py --store PATH # show another shadow log (e.g. a rehearsal on development data)

Serves on 127.0.0.1 only (the address is fixed, not an option) and answers GET only; requests whose Host header is not the local address are
refused, so a web page elsewhere cannot read it through DNS rebinding. Read-only: the facts come from quant/health.py, which opens the
shadow log read-only and writes nothing. No external scripts or fonts: the page is self-contained.

SEALED: the page shows forecasts, intervals, regime, price and data health, never forecast accuracy, calibration, skill, coverage or any
realized outcome. Every fresh session is also one of the sessions pre-registration v3 will be judged on (docs/live_shadow.md).
Research only: no orders, no trade signals.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quant import health as hl  # noqa: E402

HOST = "127.0.0.1"
PAGE = Path(__file__).with_name("dashboard.html")
TTL = 60  # seconds a gathered status is reused


class Cache:
    def __init__(self, gather=hl.gather, ttl: float = TTL):
        self.gather, self.ttl, self.lock = gather, ttl, threading.Lock()
        self.value, self.at = None, 0.0

    def get(self) -> dict:
        with self.lock:
            if self.value is None or time.monotonic() - self.at > self.ttl:
                try:
                    self.value = self.gather()
                except Exception as e:  # noqa: BLE001  the page shows the error rather than going blank
                    self.value = {"error": f"{type(e).__name__}: {e}", "problems": [f"status could not be gathered: {e}"]}
                self.at = time.monotonic()
            return self.value


def handler(cache: Cache):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, kind: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            port = self.server.server_address[1]
            if self.headers.get("Host") not in (f"{HOST}:{port}", f"localhost:{port}"):
                return self._send(403, b"local access only", "text/plain")
            if self.path in ("/", "/index.html"):
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/status":
                return self._send(200, json.dumps(cache.get(), default=str).encode(), "application/json")
            return self._send(404, b"not found", "text/plain")

        def log_message(self, *args) -> None:  # quiet
            pass

    return Handler


def serve(port: int, cache: Cache | None = None) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((HOST, port), handler(cache or Cache()))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--store", type=Path, default=hl.STORE)
    a = ap.parse_args()
    srv = serve(a.port, Cache(lambda: hl.gather(store=a.store)))
    print(f"MES research dashboard on http://{HOST}:{a.port}  (local only, read-only; shadow log {a.store}; Ctrl-C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
