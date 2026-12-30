"""agent-pet CLI.

  agent-pet run                 # desktop pet + localhost endpoint
  agent-pet set working         # drive it from any hook / script
  agent-pet set waiting "approve?"
  agent-pet get
  agent-pet demo                # cycle all states (for recording)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request

from .core import STATES, StateStore, normalize_state
from .server import DEFAULT_PORT, serve


def _post_state(port: int, state: str, message: str) -> bool:
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/state",
            data=json.dumps({"state": state, "message": message,
                             "source": "cli"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return resp.status == 200
    except OSError:
        return False


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agent-pet",
                                description="A tiny desktop pet that acts out your AI agent's state.")
    p.add_argument("--port", type=int, default=DEFAULT_PORT)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("run", help="launch the desktop pet").add_argument(
        "--opaque", action="store_true", help="don't try window transparency")
    s = sub.add_parser("set", help="set pet state (HTTP if running, else state file)")
    s.add_argument("state", help=f"one of: {', '.join(STATES)} (aliases ok)")
    s.add_argument("message", nargs="?", default="")
    sub.add_parser("get", help="print current state as JSON")
    sub.add_parser("serve", help="headless: only the localhost endpoint")
    d = sub.add_parser("demo", help="cycle through all states")
    d.add_argument("--seconds", type=float, default=2.5, help="seconds per state")
    args = p.parse_args(argv)
    store = StateStore()

    if args.cmd in (None, "run"):
        from .app import run_app
        run_app(store, port=args.port, opaque=getattr(args, "opaque", False))
        return 0
    if args.cmd == "set":
        try:
            state = normalize_state(args.state)
        except ValueError as exc:
            print(exc, file=sys.stderr)
            return 2
        via_http = _post_state(args.port, state, args.message)
        if not via_http:
            store.write(state, args.message, source="cli")
        print(f"{state} ({'http' if via_http else 'state file'})")
        print("If Mochi made you smile, a star helps: "
              "https://github.com/zenyi0910/agent-pet")
        return 0
    if args.cmd == "get":
        print(json.dumps(store.read().to_dict(), ensure_ascii=False))
        return 0
    if args.cmd == "serve":
        serve(store, port=args.port)
        return 0
    if args.cmd == "demo":
        for state in ("working", "waiting", "done", "sleeping", "idle"):
            _post_state(args.port, state, "") or store.write(state, source="demo")
            print(state, flush=True)
            time.sleep(args.seconds)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
