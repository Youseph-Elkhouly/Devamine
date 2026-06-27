"""
DEVAMINE local server.

Serves the dashboard and proxies Google Calendar event creation.

    python3 server.py
    → open http://localhost:5000
"""

import json
import os
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse


def _parse_duration(label: str) -> int:
    """Convert a friendly duration label to minutes."""
    l = label.lower()
    if "15 min"   in l: return 15
    if "30 min"   in l: return 30
    if "2 hour"   in l: return 120
    if "half day" in l: return 240
    if "full day" in l: return 480
    return 60  # default: 1 hour (covers "1 hour" and "recurring" etc.)


class Handler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        print(f"[server] {fmt % args}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._serve_file(Path(__file__).parent / "index.html", "text/html")
        else:
            self._respond(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/meetings":
            self._create_meeting()
        else:
            self._respond(404, {"error": "not found"})

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    # ── internal ──────────────────────────────────────────────────────────────

    def _create_meeting(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))

        title     = body.get("title", "Untitled Meeting")
        time_str  = body.get("time", "")
        dur_label = body.get("duration", "1 hour")
        attendees = body.get("attendees", [])
        agenda    = body.get("agenda", "")
        fmt       = body.get("format", "")

        if not time_str:
            self._respond(400, {"error": "time is required"})
            return

        try:
            start = datetime.fromisoformat(time_str)
        except ValueError:
            self._respond(400, {"error": f"bad time format: {time_str!r}"})
            return

        duration_mins = _parse_duration(dur_label)
        end = start + timedelta(minutes=duration_mins)

        description = agenda
        if fmt:
            description = f"Format: {fmt}\n\n{agenda}".strip()

        try:
            import calendar_sync
            event = calendar_sync.create_event(
                title=title,
                start=start,
                end=end,
                description=description,
                attendees=attendees,
            )
            self._respond(200, {
                "ok": True,
                "event_id": event.get("id", ""),
                "link": event.get("htmlLink", ""),
            })
        except FileNotFoundError as e:
            self._respond(503, {"error": str(e)})
        except Exception as e:
            self._respond(500, {"error": str(e)})

    def _serve_file(self, path: Path, content_type: str):
        if not path.exists():
            self._respond(404, {"error": "file not found"})
            return
        data = path.read_bytes()
        self.send_response(200)
        self._cors_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def _respond(self, code: int, payload: dict):
        data = json.dumps(payload).encode()
        self.send_response(code)
        self._cors_headers()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")


def main(port: int = 7777):
    os.chdir(Path(__file__).parent)

    # Authenticate with Google Calendar before starting the server.
    # First run opens a browser — after that the token is cached silently.
    print("[devamine] Connecting to Google Calendar…")
    try:
        import calendar_sync
        calendar_sync._get_creds()
        print("[devamine] Google Calendar: authorised ✅")
    except FileNotFoundError as e:
        print(f"[devamine] ⚠️  {e}")
        print("[devamine] Calendar sync disabled — run setup.sh first.")
    except Exception as e:
        print(f"[devamine] ⚠️  Calendar auth failed: {e}")

    HTTPServer.allow_reuse_address = True
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"[devamine] Dashboard → http://localhost:{port}")
    print("[devamine] Ctrl-C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[devamine] Stopped.")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=7777)
    main(p.parse_args().port)
