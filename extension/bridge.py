"""Local inbox for the browser extension.

The extension reads the already open page and POSTs it here.
StayGuard does not fetch Booking or Airbnb itself.
Run: python extension/bridge.py
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from stayguard.cases import INBOX_PATH  # noqa: E402

HOST = "127.0.0.1"
PORT = 8510
MAX_BODY = 1_000_000


class InboxHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path != "/health":
            self._send(404, {"ok": False, "error": "not found"})
            return
        self._send(200, {"ok": True})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/snapshot":
            self._send(404, {"ok": False, "error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0 or length > MAX_BODY:
            self._send(400, {"ok": False, "error": "body is empty or too large"})
            return
        try:
            snapshot = json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            self._send(400, {"ok": False, "error": "invalid JSON"})
            return
        if not isinstance(snapshot, dict):
            self._send(400, {"ok": False, "error": "snapshot must be an object"})
            return
        kept = {
            "page_url": str(snapshot.get("page_url") or ""),
            "title": str(snapshot.get("title") or ""),
            "text": str(snapshot.get("text") or "")[:12000],
            "phone": str(snapshot.get("phone") or ""),
            "image_urls": [str(url) for url in (snapshot.get("image_urls") or [])][:8],
        }
        INBOX_PATH.parent.mkdir(parents=True, exist_ok=True)
        INBOX_PATH.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
        self._send(200, {"ok": True, "saved": str(INBOX_PATH)})

    def log_message(self, fmt: str, *args) -> None:
        print(f"[stayguard-inbox] {self.address_string()} {fmt % args}")


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), InboxHandler)
    print(f"StayGuard inbox on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
