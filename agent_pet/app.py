"""Desktop pet window (tkinter, stdlib only): always-on-top, draggable.

Transparency: Windows uses -transparentcolor, macOS uses -alpha on a
borderless window. Both are best-effort; if your OS shows a box, run with
--opaque. The state logic itself is platform-independent (see core.py).
"""
from __future__ import annotations

import math
import os
import sys
import threading
import time
from pathlib import Path

from .core import StateStore, frame_for
from .server import DEFAULT_PORT, make_server

SIZE = 220
BG = "#010203"  # unlikely colour used as the transparency key on Windows

# Sprite per state; "done" reuses the waving sprite plus drawn confetti.
SPRITE_FOR = {"idle": "idle", "working": "working", "waiting": "waiting",
              "done": "waiting", "sleeping": "sleeping"}


def sprite_dir() -> Path | None:
    """Locate assets/sprites: env override, repo checkout, or package data."""
    candidates = []
    if os.environ.get("AGENT_PET_SPRITES"):
        candidates.append(Path(os.environ["AGENT_PET_SPRITES"]).expanduser())
    here = Path(__file__).resolve().parent
    candidates += [here.parent / "assets" / "sprites", here / "assets" / "sprites",
                   Path.home() / ".agent-pet" / "sprites"]
    for cand in candidates:
        if all((cand / f"{name}.png").is_file()
               for name in ("idle", "working", "waiting", "sleeping")):
            return cand
    return None


def load_sprites(tk) -> dict:
    """Load PhotoImages scaled to fit SIZE; {} means use code-drawn fallback."""
    folder = sprite_dir()
    if folder is None:
        return {}
    sprites = {}
    try:
        for name in ("idle", "working", "waiting", "sleeping"):
            img = tk.PhotoImage(file=str(folder / f"{name}.png"))
            factor = max(1, round(max(img.width(), img.height()) / (SIZE - 24)))
            if factor > 1:
                img = img.subsample(factor, factor)
            sprites[name] = img
    except Exception:
        return {}
    return sprites


def run_app(store: StateStore | None = None, port: int = DEFAULT_PORT,
            opaque: bool = False) -> None:
    import tkinter as tk

    store = store or StateStore()
    # HTTP endpoint in the background so hooks can drive the pet.
    try:
        server = make_server(store, port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    except OSError:
        server = None  # port taken: state file still works

    root = tk.Tk()
    root.title("agent-pet")
    root.geometry(f"{SIZE}x{SIZE}+80+80")
    root.attributes("-topmost", True)
    if not opaque:
        try:
            if sys.platform.startswith("win"):
                root.attributes("-transparentcolor", BG)
            elif sys.platform == "darwin":
                root.attributes("-alpha", 0.98)
            root.overrideredirect(True)
        except tk.TclError:
            pass

    canvas = tk.Canvas(root, width=SIZE, height=SIZE, bg=BG,
                       highlightthickness=0)
    canvas.pack()
    sprites = load_sprites(tk)  # keep refs alive for the window's lifetime

    # Drag to move; right-click / Esc to quit.
    drag = {"x": 0, "y": 0}
    canvas.bind("<ButtonPress-1>", lambda e: drag.update(x=e.x, y=e.y))
    canvas.bind("<B1-Motion>", lambda e: root.geometry(
        f"+{root.winfo_x() + e.x - drag['x']}+{root.winfo_y() + e.y - drag['y']}"))
    canvas.bind("<ButtonPress-3>", lambda e: root.destroy())
    root.bind("<Escape>", lambda e: root.destroy())

    start = time.time()

    def tick():
        t = time.time() - start
        pet = store.read()
        state = pet.effective()
        f = frame_for(state, t)
        canvas.delete("all")
        if sprites:
            img = sprites[SPRITE_FOR[state]]
            canvas.create_image(SIZE / 2, SIZE / 2 + f.bob, image=img)
            if f.confetti:
                colors = ["#ff7896", "#78c8ff", "#ffd25a", "#8ce696"]
                for i in range(26):
                    ang = i * 2.39996
                    dist = SIZE * (0.34 + 0.08 * math.sin(t * 3 + i))
                    x = SIZE / 2 + math.cos(ang) * dist
                    y = SIZE * 0.42 + math.sin(ang) * dist * 0.8
                    s = 5
                    canvas.create_rectangle(x - s, y - s / 2, x + s, y + s / 2,
                                            fill=colors[i % 4], outline="")
            if pet.message:
                canvas.create_text(SIZE / 2, SIZE - 14, text=pet.message[:40],
                                   fill="#3c2d28", font=("Helvetica", 10))
            root.after(50, tick)
            return
        cx, cy, r = SIZE / 2, SIZE * 0.54 + f.bob, SIZE * 0.27
        h = r * f.squash
        outline, body = "#5a463c", "#fffaf0"
        for dx in (-0.45, 0.45):  # feet
            canvas.create_oval(cx + dx * r - r * .22, cy + h * .82,
                               cx + dx * r + r * .22, cy + h * 1.02,
                               fill=body, outline=outline, width=3)
        canvas.create_oval(cx - r, cy - h, cx + r, cy + h,
                           fill=body, outline=outline, width=3)
        # sprout
        canvas.create_line(cx, cy - h, cx, cy - h - r * .28, fill=outline, width=3)
        canvas.create_oval(cx - r * .34, cy - h - r * .52, cx, cy - h - r * .24,
                           fill="#6ec878", outline=outline)
        canvas.create_oval(cx, cy - h - r * .58, cx + r * .34, cy - h - r * .30,
                           fill="#6ec878", outline=outline)
        for dx in (-0.62, 0.62):  # blush
            canvas.create_oval(cx + dx * r - r * .16, cy + r * .08,
                               cx + dx * r + r * .16, cy + r * .28,
                               fill="#ffaaaa", outline="")
        for dx in (-0.34, 0.34):  # eyes
            ex, ey = cx + dx * r, cy - r * .12
            if f.eyes in ("blink", "closed", "happy"):
                canvas.create_arc(ex - r * .13, ey - r * .10, ex + r * .13,
                                  ey + r * .12, start=0 if f.eyes != "happy" else 180,
                                  extent=180, style="arc", outline="#3c2d28", width=3)
            else:
                er = r * (0.13 if f.eyes == "wide" else 0.10)
                canvas.create_oval(ex - er, ey - er * 1.25, ex + er, ey + er * 1.25,
                                   fill="#3c2d28", outline="")
        mx, my = cx, cy + r * .22  # mouth
        if f.mouth == "open":
            canvas.create_oval(mx - r * .13, my - r * .05, mx + r * .13, my + r * .24,
                               fill="#aa5050", outline=outline)
        elif f.mouth in ("small_o", "flat"):
            canvas.create_oval(mx - r * .07, my, mx + r * .07, my + r * .14,
                               outline="#3c2d28", width=2)
        else:
            canvas.create_arc(mx - r * .16, my - r * .10, mx + r * .16, my + r * .14,
                              start=195, extent=150, style="arc",
                              outline="#3c2d28", width=3)
        for side, raise_ in ((-1, f.paw_left), (1, f.paw_right)):  # paws
            px = cx + side * r * (0.92 + raise_ * 0.25)
            py = cy + r * (0.45 - raise_ * 1.05)
            pr = r * 0.24
            canvas.create_oval(px - pr, py - pr, px + pr, py + pr,
                               fill=body, outline=outline, width=3)
        if f.keyboard:
            kx, ky, kw, kh = cx - r * 1.05, cy + h * .95, r * 2.1, r * .42
            canvas.create_rectangle(kx, ky, kx + kw, ky + kh,
                                    fill="#46465a", outline=outline)
            for row in range(2):
                for col in range(7):
                    x = kx + kw * (0.06 + col * 0.135)
                    y = ky + kh * (0.15 + row * 0.45)
                    canvas.create_rectangle(x, y, x + kw * .10, y + kh * .32,
                                            fill="#dcdceb", outline="")
        if f.confetti:
            colors = ["#ff7896", "#78c8ff", "#ffd25a", "#8ce696"]
            for i in range(22):
                ang = i * 2.39996
                dist = r * (1.25 + 0.35 * math.sin(t * 3 + i))
                x, y = cx + math.cos(ang) * dist, cy - r * .4 + math.sin(ang) * dist * .75
                s = r * 0.07
                canvas.create_rectangle(x - s, y - s / 2, x + s, y + s / 2,
                                        fill=colors[i % 4], outline="")
        if f.bubble:
            bx, by = cx + r * 1.15, cy - h * 1.05
            canvas.create_oval(bx - r * .42, by - r * .34, bx + r * .42, by + r * .34,
                               fill="white", outline=outline, width=2)
            canvas.create_text(bx, by, text=f.bubble, fill="#3c2d28",
                               font=("Helvetica", int(r * 0.38), "bold"))
        if pet.message:
            canvas.create_text(SIZE / 2, SIZE - 14, text=pet.message[:40],
                               fill="#3c2d28", font=("Helvetica", 10))
        root.after(50, tick)  # ~20 fps, negligible CPU

    tick()
    root.mainloop()
