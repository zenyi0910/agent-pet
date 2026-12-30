"""Localhost-only HTTP endpoint so agent hooks can drive the pet.

  curl -X POST localhost:8765/state -d '{"state":"working"}'
  curl localhost:8765/state

Binds 127.0.0.1 only. No network beyond your machine, reads no code.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import StateStore, normalize_state

DEFAULT_PORT = 8765


def make_server(store: StateStore, port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # keep the terminal quiet
            pass

        def _send(self, code: int, payload: dict):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/state", "/health", "/"):
                self._send(200, {"ok": True, **store.read().to_dict()})
            else:
                self._send(404, {"ok": False, "error": "not found"})

        def do_POST(self):
            if self.path != "/state":
                self._send(404, {"ok": False, "error": "not found"})
                return
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 8192)
                data = json.loads(self.rfile.read(length) or b"{}")
                pet = store.write(
                    normalize_state(data.get("state", "")),
                    message=str(data.get("message", "")),
                    source=str(data.get("source", "http")),
                )
            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                self._send(400, {"ok": False, "error": str(exc)})
                return
            self._send(200, {"ok": True, **pet.to_dict()})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(store: StateStore, port: int = DEFAULT_PORT) -> None:
    server = make_server(store, port)
    print(f"agent-pet listening on http://127.0.0.1:{port}/state (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
