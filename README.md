# 🐾 agent-pet

**Your coding agent shouldn't work alone.** Mochi is a tiny desktop pet that types along while your AI agent works, jumps and waves when it needs your approval, celebrates when it's done, and naps when your quota runs out.

![demo](assets/demo.gif)

![states](assets/states.png)

Local only. No network beyond `127.0.0.1`. Doesn't read your code. Zero dependencies — pure Python standard library.

## Quick start

```bash
git clone https://github.com/zenyi0910/agent-pet && cd agent-pet
python3 -m agent_pet run
```

(PyPI release planned — then it'll be one `pipx install agent-pet`.)

Drag Mochi anywhere. Right-click (or Esc) to quit.

## Drive it from your agent

Any hook, script, or agent that can run a command or POST localhost can drive Mochi:

```bash
agent-pet set working          # typing along
agent-pet set waiting "approve?"   # jumps + waves
agent-pet set done             # confetti (auto-returns to idle)
agent-pet set sleeping         # quota nap
agent-pet set idle
```

Or plain HTTP:

```bash
curl -X POST localhost:8765/state -d '{"state":"waiting","message":"needs you"}'
curl localhost:8765/state
```

Or just write the state file: `~/.agent-pet/state.json` → `{"state": "working"}`.

### Claude Code hooks

See [`hooks/`](hooks/) for a ready-to-paste `settings.json` snippet: Mochi types on `PreToolUse`, waves on `Notification`, celebrates on `Stop`.

## States

| State | Mochi does | Typical trigger |
|---|---|---|
| `working` | types on a tiny keyboard | agent running tools / thinking |
| `waiting` | jumps, waves, "!" bubble | approval / confirmation needed |
| `done` | confetti celebration (8s → idle) | task finished |
| `sleeping` | quota nap, Zzz | rate limit / quota exhausted |
| `idle` | gentle bobbing, blinks | nothing happening |

Aliases work too: `needs_you`, `quota`, `celebrate`, `typing`, `thinking`…

## Honest limitations

- The desktop window uses tkinter. Transparency is best-effort: Windows uses a transparent colour key, macOS a borderless always-on-top window. If you see a box, run `agent-pet run --opaque`.
- Packaging into a double-click app (PyInstaller) is documented in [`BUILD.md`](BUILD.md) but release binaries aren't published yet — build on your own Mac/Windows.
- One pet, one agent state at a time. Multi-agent pets are on the wishlist — open an issue if you want it.

## Development

```bash
python3 -m pytest tests/        # state logic + HTTP endpoint
python3 -m agent_pet demo       # cycle all states (record this!)
python3 tools/make_demo.py      # regenerate demo.gif / states.png (needs Pillow)
```

Mochi is an original character. The sprite artwork in `assets/sprites/` was AI-generated for this project and background-removed/sliced with `tools/make_sprites.py`; the app prefers these sprites and falls back to a code-drawn Mochi (`agent_pet/render.py`) if they're missing. Drop your own `idle.png` / `working.png` / `waiting.png` / `sleeping.png` into `~/.agent-pet/sprites/` (or point `AGENT_PET_SPRITES` at a folder) to reskin — skins/hats welcome via PR.

## License

MIT. If Mochi made you smile, a ⭐ helps more people find it.
