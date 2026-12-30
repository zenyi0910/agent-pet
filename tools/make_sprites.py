"""Slice the 2x2 sprite sheet into transparent PNGs (dev only, needs Pillow+numpy+scipy).

Usage: python3 tools/make_sprites.py path/to/sheet.webp
Layout: idle | working / waiting | sleeping. Background removal is a
border-connected flood fill on near-white/low-saturation pixels, so the
cream-coloured body (enclosed by its outline) is preserved.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

OUT = Path(__file__).resolve().parent.parent / "assets" / "sprites"
NAMES = ["idle", "working", "waiting", "sleeping"]


def remove_background(img: Image.Image) -> Image.Image:
    arr = np.asarray(img.convert("RGB")).astype(np.int16)
    lo, hi = arr.min(axis=2), arr.max(axis=2)
    candidate = (lo > 195) & ((hi - lo) < 28)  # white bg + soft shadow + AA halo
    labels, _ = ndimage.label(candidate)
    border = np.unique(np.concatenate(
        [labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, border[border != 0])
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha = ndimage.gaussian_filter(alpha.astype(np.float32), 0.8)
    alpha = np.clip(alpha * 1.15, 0, 255).astype(np.uint8)
    out = np.dstack([np.asarray(img.convert("RGB")), alpha])
    return Image.fromarray(out, "RGBA")


def main(sheet_path: str) -> None:
    sheet = Image.open(sheet_path).convert("RGB")
    w, h = sheet.size
    OUT.mkdir(parents=True, exist_ok=True)
    boxes = [(0, 0, w // 2, h // 2), (w // 2, 0, w, h // 2),
             (0, h // 2, w // 2, h), (w // 2, h // 2, w, h)]
    for name, box in zip(NAMES, boxes):
        sprite = remove_background(sheet.crop(box))
        bbox = sprite.getchannel("A").point(lambda a: 255 if a > 10 else 0).getbbox()
        sprite = sprite.crop(bbox)
        pad = 16
        canvas = Image.new("RGBA", (sprite.width + pad * 2, sprite.height + pad * 2))
        canvas.alpha_composite(sprite, (pad, pad))
        canvas.thumbnail((512, 512), Image.LANCZOS)
        canvas.save(OUT / f"{name}.png", optimize=True)
        print(name, canvas.size)


if __name__ == "__main__":
    main(sys.argv[1])
