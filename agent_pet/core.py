"""Core state logic for agent-pet. Pure stdlib, fully testable headless."""
from __future__ import annotations

import json
import math
import os
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

STATES = ("idle", "working", "waiting", "done", "sleeping")

# Friendly aliases so hooks from different agents can use their own words.
ALIASES = {
    "idle": "idle", "ready": "idle", "rest": "idle",
    "working": "working", "typing": "working", "thinking": "working",
    "running": "working", "busy": "working", "coding": "working",
    "waiting": "waiting", "needs_you": "waiting", "needs-you": "waiting",
    "approval": "waiting", "confirm": "waiting", "blocked": "waiting",
    "done": "done", "complete": "done", "completed": "done",
    "success": "done", "finished": "done", "celebrate": "done",
    "sleeping": "sleeping", "sleep": "sleeping", "quota": "sleeping",
    "quota_out": "sleeping", "rate_limited": "sleeping", "nap": "sleeping",
}

# "done" is a celebration, not a resting state: fall back to idle.
DONE_TTL_SECONDS = 8.0
# If an agent dies mid-task, don't type forever.
WORKING_TTL_SECONDS = 30 * 60.0


def normalize_state(raw: str) -> str:
    key = str(raw).strip().lower().replace(" ", "_")
    if key in ALIASES:
        return ALIASES[key]
    raise ValueError(
        f"unknown state {raw!r}; expected one of {', '.join(STATES)} "
        f"(aliases: {', '.join(sorted(ALIASES))})"
    )


@dataclass
class PetState:
    state: str = "idle"
    message: str = ""
    since: float = field(default_factory=time.time)
    source: str = ""

    def effective(self, now: float | None = None) -> str:
        """State after applying TTL fallbacks (done->idle, stale working->idle)."""
        now = time.time() if now is None else now
        age = now - self.since
        if self.state == "done" and age > DONE_TTL_SECONDS:
            return "idle"
        if self.state == "working" and age > WORKING_TTL_SECONDS:
            return "idle"
        return self.state

    def to_dict(self, now: float | None = None) -> dict:
        d = asdict(self)
        d["effective_state"] = self.effective(now)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "PetState":
        return cls(
            state=normalize_state(d.get("state", "idle")),
            message=str(d.get("message", ""))[:200],
            since=float(d.get("since", time.time())),
            source=str(d.get("source", ""))[:64],
        )


def default_state_path() -> Path:
    env = os.environ.get("AGENT_PET_STATE")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".agent-pet" / "state.json"


class StateStore:
    """JSON state file shared by CLI, HTTP server, hooks and the desktop pet."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else default_state_path()

    def read(self) -> PetState:
        try:
            return PetState.from_dict(json.loads(self.path.read_text("utf-8")))
        except (OSError, ValueError, TypeError):
            return PetState()

    def write(self, state: str, message: str = "", source: str = "") -> PetState:
        pet = PetState(state=normalize_state(state), message=message[:200],
                       since=time.time(), source=source[:64])
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic replace so the pet never reads a half-written file.
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(asdict(pet), fh, ensure_ascii=False)
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return pet


@dataclass
class Frame:
    """Pose parameters for one animation frame; renderers (tk/PIL) consume this."""
    bob: float = 0.0          # vertical offset px (negative = up)
    squash: float = 1.0       # body height scale
    paw_left: float = 0.0     # paw raise 0..1
    paw_right: float = 0.0
    eyes: str = "open"        # open | blink | happy | closed | wide
    mouth: str = "smile"      # smile | open | small_o | flat
    bubble: str = ""          # "", "!", "♪", "Zzz", "..."
    confetti: bool = False
    keyboard: bool = False


def frame_for(state: str, t: float) -> Frame:
    """Deterministic animation pose for `state` at time `t` seconds."""
    state = normalize_state(state)
    if state == "idle":
        blink = (t % 3.2) > 3.05
        return Frame(bob=math.sin(t * 2.0) * 2.0,
                     eyes="blink" if blink else "open", mouth="smile")
    if state == "working":
        # Alternating paws = typing along with your agent.
        phase = math.sin(t * 14.0)
        return Frame(bob=abs(math.sin(t * 7.0)) * -2.0, squash=0.98,
                     paw_left=max(0.0, phase), paw_right=max(0.0, -phase),
                     eyes="open", mouth="small_o", bubble="...",
                     keyboard=True)
    if state == "waiting":
        jump = abs(math.sin(t * 5.0))
        return Frame(bob=-jump * 14.0, squash=1.0 + jump * 0.05,
                     paw_right=0.6 + 0.4 * math.sin(t * 10.0),
                     eyes="wide", mouth="open", bubble="!")
    if state == "done":
        jump = abs(math.sin(t * 6.0))
        return Frame(bob=-jump * 10.0, paw_left=1.0, paw_right=1.0,
                     eyes="happy", mouth="open", bubble="OK", confetti=True)
    # sleeping: slow breathing, quota nap
    breath = math.sin(t * 1.4)
    return Frame(bob=breath * 1.5, squash=0.94 + breath * 0.02,
                 eyes="closed", mouth="flat", bubble="Zzz")
