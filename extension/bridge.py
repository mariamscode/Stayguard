"""Receive one open-tab snapshot and store it for the Streamlit app.

Run from the repo root:

    .\\.venv\\Scripts\\python extension\\bridge.py
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stayguard.snapshot import prepare_snapshot

INBOX = ROOT / "runs" / "inbox" / "latest.json"
HOST = "127.0.0.1"
PORT = 8510


def save_snapshot(payload: dict, dest: Path = INBOX) -> Path:
    prepared = prepare_snapshot(payload if isinstance(payload, dict) else {})
    prepared["url"] = str((payload or {}).get("url") or "")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(prepared, ensure_ascii=False, indent=2), encoding="utf-8")
    return dest


class SnapshotHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self) -> None:
        if self.path.split("?", 1)[0] != "/snapshot":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            payload = {}
        save_snapshot(payload)
        body = b'{"ok": true}'
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), SnapshotHandler)
    print(f"StayGuard bridge on http://{HOST}:{PORT}/snapshot")
    server.serve_forever()


if __name__ == "__main__":
    main()
