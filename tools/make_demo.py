"""Generate assets/demo.gif + assets/states.png from sprites (Pillow, dev only).

Falls back to the code-drawn renderer if sprites are missing.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_pet.app import SPRITE_FOR  # noqa: E402
from agent_pet.core import frame_for  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SPRITES = OUT / "sprites"
BG = (245, 247, 252, 255)
SIZE = 360

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

_cache = {}


def sprite(state: str) -> Image.Image:
    name = SPRITE_FOR[state]
    if name not in _cache:
        img = Image.open(SPRITES / f"{name}.png").convert("RGBA")
        img.thumbnail((SIZE - 40, SIZE - 40), Image.LANCZOS)
        _cache[name] = img
    return _cache[name]


def render(state: str, t: float) -> Image.Image:
    if not (SPRITES / "idle.png").is_file():
        from agent_pet.render import render_frame
        return render_frame(state, t, size=SIZE, bg=BG).convert("RGB")
    f = frame_for(state, t)
    canvas = Image.new("RGBA", (SIZE, SIZE), BG)
    img = sprite(state)
    x = (SIZE - img.width) // 2
    y = (SIZE - img.height) // 2 + int(f.bob * 1.6)
    canvas.alpha_composite(img, (x, y))
    if f.confetti:
        draw = ImageDraw.Draw(canvas)
        colors = [(255, 120, 150), (120, 200, 255), (255, 210, 90), (140, 230, 150)]
        for i in range(30):
            ang = i * 2.39996
            dist = SIZE * (0.36 + 0.07 * math.sin(t * 3 + i))
            cx = SIZE / 2 + math.cos(ang) * dist
            cy = SIZE * 0.42 + math.sin(ang) * dist * 0.8
            draw.rectangle([cx - 7, cy - 3, cx + 7, cy + 3], fill=colors[i % 4])
    return canvas.convert("RGB")


# Demo GIF: working -> waiting -> done -> sleeping -> idle.
frames = []
for state, seconds in [("working", 3), ("waiting", 2.5), ("done", 2.5),
                       ("sleeping", 3), ("idle", 2)]:
    for i in range(int(seconds * 10)):
        frames.append(render(state, i / 10).resize((320, 320)).quantize(colors=128, method=Image.MEDIANCUT))
frames[0].save(OUT / "demo.gif", save_all=True, append_images=frames[1:],
               duration=100, loop=0, optimize=True)

# Four-state sheet for README / Threads.
states = [("working", "typing along"), ("waiting", "needs you!"),
          ("done", "all done"), ("sleeping", "quota nap")]
sheet = Image.new("RGB", (SIZE * 4, SIZE + 60), BG[:3])
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.load_default(size=34)
except Exception:
    font = None
for i, (state, label) in enumerate(states):
    sheet.paste(render(state, 0.45), (i * SIZE, 0))
    draw.text((i * SIZE + SIZE // 2, SIZE + 30), label, fill=(60, 45, 40),
              font=font, anchor="mm")
sheet.save(OUT / "states.png")
print("wrote", OUT / "demo.gif", OUT / "states.png")
