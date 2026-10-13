#!/usr/bin/env python3
"""Per-species party menu icons (16x16, 2 frames stacked = 16x32, 4 shades) into
gfx/icons/mon/<species>.png.

Sources: Polished Crystal gfx/icons/<name>.png (already 16x32 2-bit), and
pokeemerald graphics/pokemon/<name>/icon.png (32x64, 2 frames of 32x32) for the
Gen 3 species, cropped to their content then shrunk to 16x16 keeping outlines
(each output pixel takes the darkest shade it covers).

Usage: convert_icons.py <icon dir> <icon_list.txt>   (lines: dexnum CONST pcname)
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SHADES = [255, 170, 85, 0]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def gen3_icon(path):
    img = Image.open(path)
    pal = img.getpalette()[:48]
    pal = [tuple(pal[i:i + 3]) for i in range(0, 48, 3)]
    data = img.get_flattened_data()
    used = sorted({p for p in data if p != 0}, key=lambda p: lum(pal[p]))
    # darkest third -> black, then dark, then light; near-white -> white
    shade = {}
    for k, p in enumerate(used):
        if lum(pal[p]) >= 235:
            shade[p] = 0
        else:
            shade[p] = 3 - min(2, k * 3 // max(1, len(used)))
    # bounding box shared by both 32x32 frames, then shrink it to fit 16x16
    xs, ys = [], []
    for i, p in enumerate(data):
        if p:
            xs.append(i % 32)
            ys.append((i // 32) % 32)
    x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
    f = 16 / max(x1 - x0, y1 - y0, 16)
    ow, oh = round((x1 - x0) * f), round((y1 - y0) * f)
    out = Image.new("L", (16, 32), 255)
    for frame in (0, 1):
        for y in range(oh):
            for x in range(ow):
                sx0, sx1 = x0 + int(x / f), x0 + max(int(x / f) + 1, int((x + 1) / f))
                sy0, sy1 = y0 + int(y / f), y0 + max(int(y / f) + 1, int((y + 1) / f))
                s = 0
                for sy in range(sy0, min(sy1, y1)):
                    for sx in range(sx0, min(sx1, x1)):
                        p = data[(frame * 32 + sy) * 32 + sx]
                        if p:
                            s = max(s, shade[p])
                out.putpixel(((16 - ow) // 2 + x, frame * 16 + 16 - oh + y), SHADES[s])
    return out


def main():
    src, listing = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir = ROOT / "gfx/icons/mon"
    out_dir.mkdir(exist_ok=True)
    for line in listing.read_text().splitlines():
        _, const, pcname = line.split()
        gen3 = src / f"gen3_{const.lower()}.png"
        if gen3.exists():
            img = gen3_icon(gen3)
        else:
            img = Image.open(src / f"{pcname}.png").convert("L")
            img = img.point(lambda v: min(SHADES, key=lambda s: abs(s - v)))
        assert img.size == (16, 32), (const, img.size)
        img.save(out_dir / f"{const.lower()}.png")


if __name__ == "__main__":
    main()
