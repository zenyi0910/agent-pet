# Building a double-click app

agent-pet runs anywhere Python 3.9+ with tkinter exists:

```bash
python3 -m agent_pet run
```

## Standalone binary (PyInstaller, build on the target OS)

PyInstaller cannot cross-compile: build the macOS app on a Mac and the
Windows .exe on Windows.

```bash
pip install pyinstaller
# macOS
pyinstaller --onefile --windowed --name agent-pet agent_pet/__main__.py
# Windows (PowerShell)
pyinstaller --onefile --windowed --name agent-pet agent_pet\__main__.py
```

Notes / honest status:
- Binaries are NOT yet built or tested by the maintainer on macOS/Windows;
  the state logic, CLI and HTTP endpoint are tested headless, the tkinter
  window needs a real desktop check (transparency, always-on-top, drag).
- Unsigned binaries will trigger Gatekeeper / SmartScreen warnings.
- Alternative evaluated: Tauri (small binaries, but needs Rust toolchain +
  webview per OS and can't be verified in a headless Linux VM) and
  Electron (~150MB, too heavy for a pet). Python+tkinter was chosen for
  zero dependencies and one-command install; revisit Tauri if binary
  distribution becomes the bottleneck.
