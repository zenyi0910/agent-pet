"""Draw Mochi, the original agent-pet character, with PIL (demo GIF / sprites).

Mochi is an original round mochi blob with a sprout — no third-party IP.
The desktop app draws the same poses with tkinter canvas shapes.
"""
from __future__ import annotations

import math

from .core import Frame, frame_for

BODY = (255, 250, 240, 255)
OUTLINE = (90, 70, 60, 255)
BLUSH = (255, 170, 170, 255)
LEAF = (110, 200, 120, 255)
DARK = (60, 45, 40, 255)


def draw_pet(draw, cx: float, cy: float, size: float, f: Frame, t: float = 0.0):
    """Draw Mochi centred at (cx, cy); `size` is body radius."""
    r = size
    by = cy + f.bob * (size / 60.0)
    h = r * f.squash
    # feet
    for dx in (-0.45, 0.45):
        draw.ellipse([cx + dx * r - r * 0.22, by + h * 0.82,
                      cx + dx * r + r * 0.22, by + h * 1.02],
                     fill=BODY, outline=OUTLINE, width=max(2, int(r * 0.05)))
    # body
    draw.ellipse([cx - r, by - h, cx + r, by + h],
                 fill=BODY, outline=OUTLINE, width=max(2, int(r * 0.05)))
    # sprout
    sx, sy = cx, by - h
    draw.line([sx, sy, sx, sy - r * 0.28], fill=OUTLINE, width=max(2, int(r * 0.05)))
    draw.ellipse([sx - r * 0.34, sy - r * 0.52, sx, sy - r * 0.24], fill=LEAF, outline=OUTLINE)
    draw.ellipse([sx, sy - r * 0.58, sx + r * 0.34, sy - r * 0.30], fill=LEAF, outline=OUTLINE)
    # blush
    for dx in (-0.62, 0.62):
        draw.ellipse([cx + dx * r - r * 0.16, by + r * 0.08,
                      cx + dx * r + r * 0.16, by + r * 0.28], fill=BLUSH)
    # eyes
    for dx in (-0.34, 0.34):
        ex, ey = cx + dx * r, by - r * 0.12
        if f.eyes in ("blink", "closed"):
            draw.arc([ex - r * 0.13, ey - r * 0.10, ex + r * 0.13, ey + r * 0.12],
                     0, 180, fill=DARK, width=max(2, int(r * 0.05)))
        elif f.eyes == "happy":
            draw.arc([ex - r * 0.13, ey - r * 0.02, ex + r * 0.13, ey + r * 0.20],
                     180, 360, fill=DARK, width=max(2, int(r * 0.05)))
        else:
            er = r * (0.13 if f.eyes == "wide" else 0.10)
            draw.ellipse([ex - er, ey - er * 1.25, ex + er, ey + er * 1.25], fill=DARK)
            draw.ellipse([ex - er * 0.35, ey - er * 0.8, ex + er * 0.25, ey - er * 0.2],
                         fill=(255, 255, 255, 255))
    # mouth
    mx, my = cx, by + r * 0.22
    if f.mouth == "open":
        draw.ellipse([mx - r * 0.13, my - r * 0.05, mx + r * 0.13, my + r * 0.24],
                     fill=(170, 80, 80, 255), outline=OUTLINE)
    elif f.mouth == "small_o":
        draw.ellipse([mx - r * 0.07, my, mx + r * 0.07, my + r * 0.14],
                     outline=DARK, width=max(2, int(r * 0.04)))
    elif f.mouth == "flat":
        draw.line([mx - r * 0.10, my + r * 0.06, mx + r * 0.10, my + r * 0.06],
                  fill=DARK, width=max(2, int(r * 0.04)))
    else:
        draw.arc([mx - r * 0.16, my - r * 0.10, mx + r * 0.16, my + r * 0.14],
                 15, 165, fill=DARK, width=max(2, int(r * 0.05)))
    # paws (raise 0..1 lifts them up/out)
    for side, raise_ in ((-1, f.paw_left), (1, f.paw_right)):
        px = cx + side * r * (0.92 + raise_ * 0.25)
        py = by + r * (0.45 - raise_ * 1.05)
        pr = r * 0.24
        draw.ellipse([px - pr, py - pr, px + pr, py + pr],
                     fill=BODY, outline=OUTLINE, width=max(2, int(r * 0.05)))
    # keyboard for working
    if f.keyboard:
        kx, ky, kw, kh = cx - r * 1.05, by + h * 0.95, r * 2.1, r * 0.42
        draw.rounded_rectangle([kx, ky, kx + kw, ky + kh], radius=r * 0.1,
                               fill=(70, 70, 90, 255), outline=OUTLINE)
        for row in range(2):
            for col in range(7):
                x = kx + kw * (0.06 + col * 0.135)
                y = ky + kh * (0.15 + row * 0.45)
                draw.rounded_rectangle([x, y, x + kw * 0.10, y + kh * 0.32],
                                       radius=2, fill=(220, 220, 235, 255))
    # confetti for done
    if f.confetti:
        colors = [(255, 120, 150), (120, 200, 255), (255, 210, 90), (140, 230, 150)]
        for i in range(22):
            ang = i * 2.39996
            dist = r * (1.25 + 0.35 * math.sin(t * 3 + i))
            x, y = cx + math.cos(ang) * dist, by - r * 0.4 + math.sin(ang) * dist * 0.75
            s = r * 0.07
            draw.rectangle([x - s, y - s / 2, x + s, y + s / 2],
                           fill=colors[i % 4] + (255,))
    # speech bubble text
    if f.bubble:
        bx, byy = cx + r * 1.15, by - h * 1.05
        draw.ellipse([bx - r * 0.42, byy - r * 0.34, bx + r * 0.42, byy + r * 0.34],
                     fill=(255, 255, 255, 255), outline=OUTLINE, width=max(2, int(r * 0.04)))
        try:
            from PIL import ImageFont
            font = ImageFont.load_default(size=int(r * 0.42))
        except Exception:
            font = None
        draw.text((bx, byy), f.bubble, fill=DARK, font=font, anchor="mm")


def render_frame(state: str, t: float, size: int = 320, bg=(0, 0, 0, 0)):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), bg)
    draw_pet(ImageDraw.Draw(img), size / 2, size * 0.54, size * 0.27,
             frame_for(state, t), t)
    return img
