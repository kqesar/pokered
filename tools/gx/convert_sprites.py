#!/usr/bin/env python3
"""Convert downloaded sprites to this repo's 2-bit grayscale pics and extract
each species' two GBC palette colors.

Sources (one folder per species in <src>):
  - pret/pokecrystal  : front.png (animation strip, colored) + back.png
  - polishedcrystal   : front.png (strip, grayscale) + back.png + normal.pal
  - pret/pokeemerald  : anim_front.png / front.png (64x64, 16 colors) + back.png + normal.pal

Writes gfx/pokemon/gsfront/<name>.png, gfx/pokemon/gsback/<name>b.png and
<src>/palettes.json ({name: [[r,g,b] light, [r,g,b] dark]} in 0-31 units).

Usage: convert_sprites.py <src dir> name [name...]
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SHADES = [255, 170, 85, 0]  # color 0 (white) .. 3 (black), as rgbgfx --colors dmg expects


def lum(c):
    r, g, b = c[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


def read_pc_pal(path):
    """polishedcrystal normal.pal: 'RGB rr, gg, bb' lines (0-31)."""
    cols = []
    for line in path.read_text().splitlines():
        line = line.split(";")[0].strip()
        if line.startswith("RGB"):
            cols.append([int(x) for x in line[3:].replace(",", " ").split()])
    return cols[:2]


def strip_first_frame(img):
    """Top square of an animation strip."""
    w = img.width
    return img.crop((0, 0, w, w))


def gray_from_indexed4(img):
    """A 4-color image (white, light, dark, black) -> shade indexes by luminance.
    Returns (shade image, {shade: rgb})."""
    rgb = img.convert("RGB")
    colors = sorted({c for c in rgb.get_flattened_data()}, key=lum, reverse=True)
    assert len(colors) <= 4, colors
    # map colors to shades keeping order; pad if fewer than 4 colors
    shade_of = {}
    if len(colors) == 4:
        for i, c in enumerate(colors):
            shade_of[c] = i
    else:
        for c in colors:
            shade_of[c] = min(range(4), key=lambda s: abs(SHADES[s] - lum(c)))
    out = Image.new("L", rgb.size)
    out.putdata([SHADES[shade_of[c]] for c in rgb.get_flattened_data()])
    rep = {s: c for c, s in shade_of.items()}
    return out, rep


# Gen 3 sprites: hand-made mapping of each GBA palette index to a Game Boy shade
# (0 white, 1 light, 2 dark, 3 black) and the two GBC colors (0-31 units).
# GBA palettes give every index a role (outline, shadow, base, highlight), so a
# per-index mapping keeps outlines black and colors coherent, where an automatic
# luminance split mixes them up.
STEEL = {1: 3, 5: 3, 15: 3, 2: 2, 3: 2, 6: 2, 7: 2, 11: 2, 12: 2, 14: 2,
         4: 1, 8: 1, 9: 1, 10: 0}
GEN3 = {
    # colors taken from the GBA palettes (5-bit), so they match Gen 3
    "aron":      (STEEL, [27, 25, 25], [15, 14, 14]),
    "lairon":    (STEEL, [27, 25, 25], [15, 14, 14]),
    "aggron":    (STEEL, [27, 25, 25], [15, 14, 14]),
    "bagon":     ({1: 3, 15: 3, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 8: 1, 9: 1, 10: 0, 11: 0},
                  [21, 20, 23], [15, 15, 27]),
    "shelgon":   ({1: 3, 2: 3, 3: 3, 8: 3, 15: 3, 6: 2, 9: 2, 10: 1, 14: 1, 12: 1, 13: 1, 11: 0},
                  [27, 27, 25], [18, 17, 22]),
    "salamence": ({1: 3, 2: 3, 5: 3, 9: 3, 15: 3, 6: 2, 7: 2, 8: 2, 3: 1, 4: 1,
                   10: 0, 11: 0, 12: 0},
                  [15, 15, 27], [25, 13, 9]),
}


def shrink_keep_outlines(img, mapping, box, size, bg_index):
    """Downscale the bounding box to fit size x size: each output pixel takes the
    darkest shade among the source pixels it covers, so 1-px outlines survive.
    Bottom-centered."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    f = size / max(bw, bh)
    ow, oh = max(1, round(bw * f)), max(1, round(bh * f))
    w = img.width
    data = img.get_flattened_data()
    out = Image.new("L", (size, size), SHADES[0])
    ox, oy = (size - ow) // 2, size - oh
    for y in range(oh):
        for x in range(ow):
            sx0, sx1 = x0 + int(x / f), x0 + max(int(x / f) + 1, int((x + 1) / f))
            sy0, sy1 = y0 + int(y / f), y0 + max(int(y / f) + 1, int((y + 1) / f))
            shade = 0
            for sy in range(sy0, min(sy1, y1)):
                for sx in range(sx0, min(sx1, x1)):
                    p = data[sy * w + sx]
                    if p != bg_index:
                        shade = max(shade, mapping[p])
            out.putpixel((ox + x, oy + y), SHADES[shade])
    return out


def gen3_to_gb(name, img, max_size, back=False, bg_index=0):
    """16-color GBA sprite -> 4-shade sprite. Fits the smallest 40/48/56 canvas
    (backs: always 48). Oversized sprites are cropped, never scaled, so outlines
    stay one pixel wide: fronts keep their bottom, backs keep their top."""
    mapping = GEN3[name][0]
    w, h = img.size
    data = img.get_flattened_data()
    xs = [i % w for i, p in enumerate(data) if p != bg_index]
    ys = [i // w for i, p in enumerate(data) if p != bg_index]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs) + 1, max(ys) + 1
    bw, bh = x1 - x0, y1 - y0
    size = max_size if back else next(s for s in (40, 48, 56) if s >= max(bw, bh) or s == max_size)
    if max(bw, bh) > size:
        return shrink_keep_outlines(img, mapping, (x0, y0, x1, y1), size, bg_index)
    cx = (x0 + x1) // 2
    left = cx - size // 2
    top = y0 if back else y1 - size
    out = Image.new("L", (size, size), SHADES[0])
    for y in range(size):
        for x in range(size):
            sx, sy = left + x, top + y
            if 0 <= sx < w and 0 <= sy < h:
                p = data[sy * w + sx]
                if p != bg_index:
                    out.putpixel((x, y), SHADES[mapping[p]])
    return out


def to5(c):
    return [min(31, round(v * 31 / 255)) for v in c[:3]]


def convert(src, name):
    d = src / name
    front_dst = ROOT / f"gfx/pokemon/gsfront/{name}.png"
    back_dst = ROOT / f"gfx/pokemon/gsback/{name}b.png"
    if (d / "anim_front.png").exists():
        # pokeemerald
        front = Image.open(d / "anim_front.png") if (d / "anim_front.png").exists() \
            else Image.open(d / "front.png")
        front = front.crop((0, 0, 64, 64))
        f = gen3_to_gb(name, front, 56)
        b = gen3_to_gb(name, Image.open(d / "back.png").crop((0, 0, 64, 64)), 48, back=True)
        pal = [GEN3[name][1], GEN3[name][2]]
    else:
        front = strip_first_frame(Image.open(d / "front.png"))
        back = Image.open(d / "back.png")
        if (d / "normal.pal").exists():  # polishedcrystal: grayscale + .pal
            f = front.convert("L")
            f = f.point(lambda v: min(SHADES, key=lambda s: abs(s - v)))
            b = back.convert("L").point(lambda v: min(SHADES, key=lambda s: abs(s - v)))
            pal = read_pc_pal(d / "normal.pal")
        else:  # pokecrystal: colored 4-color pngs
            f, rep = gray_from_indexed4(front)
            b, _ = gray_from_indexed4(back)
            pal = [to5(rep.get(1, (200, 200, 200))), to5(rep.get(2, (100, 100, 100)))]
    for img, dst in ((f, front_dst), (b, back_dst)):
        img.convert("L").save(dst)
    return pal


def main():
    src = Path(sys.argv[1])
    pal_file = src / "palettes.json"
    pals = json.loads(pal_file.read_text()) if pal_file.exists() else {}
    for name in sys.argv[2:]:
        pals[name] = convert(src, name)
        print(name, pals[name])
    pal_file.write_text(json.dumps(pals, indent=1))


if __name__ == "__main__":
    main()
