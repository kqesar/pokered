#!/usr/bin/env python3
"""Draws the egg graphics (B6.4): gfx/pokemon/front/egg.png (48x48, the egg picture of the
status screen) and gfx/icons/mon/egg.png (16x32, the two party menu frames). Four shades like
every Pokémon picture: 255 background and highlight, 170 shade, 85 spots, 0 outline.
Re-runnable: it writes only those two files.

Usage: gen_egg_gfx.py [--preview sheet.png]"""
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
W, B, D, K = 255, 170, 85, 0  # white, light shade, dark (spots), black


def egg_mask(w, h, cx, cy, rx, ry, pear):
    """Set of (x, y) inside an egg: an ellipse whose lower half is wider (pear > 0)."""
    inside = set()
    for y in range(h):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t) * (1 + pear * t)
        for x in range(w):
            if abs(x + 0.5 - cx) <= half:
                inside.add((x, y))
    return inside


def erode(mask):
    return {(x, y) for (x, y) in mask
            if all(n in mask for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}


def draw_egg(w, h, cx, cy, rx, ry, pear, spots, light_shift, dither):
    """Outline (1 px), white body, a shade crescent on the lower right (the body outside an
    egg shifted by light_shift toward the upper left), spots."""
    img = Image.new("L", (w, h), W)
    body = egg_mask(w, h, cx, cy, rx, ry, pear)
    inner = erode(body)
    lit = egg_mask(w, h, cx + light_shift[0], cy + light_shift[1], rx * 0.98, ry * 0.98, pear)
    for p in body:
        img.putpixel(p, K)
    for (x, y) in inner:
        img.putpixel((x, y), W)
        if (x, y) not in lit:
            img.putpixel((x, y), B)
        elif dither and (x + y) % 2 == 0 and (x - light_shift[0] // 2, y - light_shift[1] // 2) not in lit:
            img.putpixel((x, y), B)
    for sx, sy, sr, sq in spots:
        for (x, y) in inner:
            if ((x + 0.5 - sx) / sr) ** 2 + ((y + 0.5 - sy) / (sr * sq)) ** 2 <= 1:
                img.putpixel((x, y), D)
    return img


def front():
    spots = [(19, 17, 4.2, 0.85), (31, 24, 3.4, 1.0), (21, 33, 3.8, 0.8), (33, 36, 2.4, 1.0),
             (15, 26, 2.0, 1.0), (27, 11, 2.2, 0.9)]
    img = draw_egg(48, 48, 24, 25, 17.5, 22, 0.12, spots, (-5, -5), True)
    # a small highlight on the upper left
    for p in [(15, 9), (16, 8), (17, 8), (14, 10), (14, 11)]:
        img.putpixel(p, W)
    return img


def icon_frame(dy):
    spots = [(6.3, 5.6 + dy, 1.3, 1.0), (9.8, 8.4 + dy, 1.4, 1.0), (6.4, 10.2 + dy, 1.1, 1.0)]
    img = draw_egg(16, 16, 8, 8.0 + dy, 5.6, 6.6, 0.1, spots, (-1.5, -1.5), False)
    return img


def icon():
    out = Image.new("L", (16, 32), W)
    out.paste(icon_frame(-0.0), (0, 0))
    out.paste(icon_frame(1.0), (0, 16))
    return out


def main():
    front().save(ROOT / "gfx/pokemon/front/egg.png")
    icon().save(ROOT / "gfx/icons/mon/egg.png")
    if len(sys.argv) > 2 and sys.argv[1] == "--preview":
        f, i = front(), icon()
        sheet = Image.new("L", (48 * 4 + 16 * 8 + 30, 48 * 4), 200)
        sheet.paste(f.resize((192, 192), Image.NEAREST), (0, 0))
        sheet.paste(i.crop((0, 0, 16, 16)).resize((128, 128), Image.NEAREST), (210, 0))
        sheet.paste(i.crop((0, 16, 16, 32)).resize((128, 128), Image.NEAREST), (350, 0))
        sheet.paste(i.crop((0, 0, 16, 16)), (210, 140))
        sheet.save(sys.argv[2])


if __name__ == "__main__":
    main()
