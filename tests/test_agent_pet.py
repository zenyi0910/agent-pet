import json
import threading
import time
import urllib.request

import pytest

from agent_pet.core import (PetState, StateStore, frame_for, normalize_state)
from agent_pet.server import make_server


def test_normalize_and_aliases():
    assert normalize_state("working") == "working"
    assert normalize_state(" Needs You ") == "waiting"
    assert normalize_state("quota") == "sleeping"
    assert normalize_state("celebrate") == "done"
    with pytest.raises(ValueError):
        normalize_state("dancing")


def test_done_falls_back_to_idle():
    pet = PetState(state="done", since=time.time() - 100)
    assert pet.effective() == "idle"
    fresh = PetState(state="done", since=time.time())
    assert fresh.effective() == "done"


def test_stale_working_falls_back():
    pet = PetState(state="working", since=time.time() - 99999)
    assert pet.effective() == "idle"


def test_store_roundtrip(tmp_path):
    store = StateStore(tmp_path / "state.json")
    store.write("waiting", "approve?", source="test")
    pet = store.read()
    assert pet.state == "waiting" and pet.message == "approve?"
    store.write("quota")
    assert store.read().state == "sleeping"


def test_store_corrupt_file_is_idle(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("not json")
    assert StateStore(path).read().state == "idle"


def test_frames_differ_per_state():
    assert frame_for("working", 0.3).keyboard
    assert frame_for("waiting", 0.3).bubble == "!"
    assert frame_for("done", 0.3).confetti
    assert frame_for("sleeping", 0.3).eyes == "closed"
    # typing paws alternate
    a = frame_for("working", 0.10)
    b = frame_for("working", 0.10 + 3.14159 / 14)
    assert (a.paw_left > a.paw_right) != (b.paw_left > b.paw_right)


def test_http_roundtrip(tmp_path):
    store = StateStore(tmp_path / "state.json")
    server = make_server(store, port=0)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/state",
            data=json.dumps({"state": "needs_you", "message": "ok?"}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=3) as resp:
            body = json.loads(resp.read())
        assert body["ok"] and body["state"] == "waiting"
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/state", timeout=3) as resp:
            assert json.loads(resp.read())["effective_state"] == "waiting"
        bad = urllib.request.Request(
            f"http://127.0.0.1:{port}/state",
            data=b'{"state":"nope"}', method="POST")
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(bad, timeout=3)
        assert err.value.code == 400
    finally:
        server.shutdown()


def test_sprites_present_and_done_reuses_waiting():
    from agent_pet.app import SPRITE_FOR, sprite_dir
    assert SPRITE_FOR["done"] == "waiting"
    folder = sprite_dir()
    assert folder is not None
    for name in ("idle", "working", "waiting", "sleeping"):
        data = (folder / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 10_000
