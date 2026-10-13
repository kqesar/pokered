#!/usr/bin/env python3
"""Colored preview sheet of GX sprites (front + back) with their GBC palettes.
Usage: preview_sprites.py <palettes.json> <out.png> name [name...]"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
pals = json.loads(Path(sys.argv[1]).read_text())
names = sys.argv[3:]
S = 4
cell = 56 * S + 10
sheet = Image.new("RGB", (len(names) * cell, 2 * cell + 30), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    light, dark = pals[n]
    c5 = lambda c: tuple(v * 255 // 31 for v in c)
    lut = {255: (255, 255, 255), 170: c5(light), 85: c5(dark), 0: (0, 0, 0)}
    for row, path in enumerate([f"gfx/pokemon/gsfront/{n}.png", f"gfx/pokemon/gsback/{n}b.png"]):
        f = Image.open(ROOT / path).convert("L")
        rgb = Image.new("RGB", f.size)
        rgb.putdata([lut[min(lut, key=lambda k: abs(k - v))] for v in f.get_flattened_data()])
        rgb = rgb.resize((f.width * S, f.height * S), Image.NEAREST)
        sheet.paste(rgb, (i * cell + 5 + (56 * S - rgb.width) // 2, row * cell + (56 * S - rgb.height)))
    d.text((i * cell + 5, 2 * cell + 5), n, fill=(0, 0, 0))
sheet.save(sys.argv[2])
