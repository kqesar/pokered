"""Lot 16b (docs/johto-postgame.md): Yellow's overworld sheet with the feathers of Lugia and Ho-Oh on her hat (the manga's Johto look).

gfx/sprites/yellow_feathers.png = gfx/sprites/yellow.png plus a small plume on the right of the crown in each of the six frames: a dark
outline with a light and a dark shade inside (the silver of Lugia, the red of Ho-Oh read as the two shades the sprite has). The pixels are
placed relative to the first row of the crown of each frame (the standing frames start at row 0, the walking ones one row lower).

usage: python3 tools/gx/gen_yellow_feathers.py        (rewrites the png; a test compares the committed one with this script's output)
"""
import pathlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIGHT, DARK, BLACK = 170, 85, 0
# (dx, dy from the crown's first row) -> shade; the crown's first row spans x 6-9 in every frame
PLUME = {(11, 0): BLACK, (12, 0): BLACK, (13, 0): BLACK, (12, 1): LIGHT, (13, 1): BLACK, (11, -1): None}
PLUME = {k: v for k, v in PLUME.items() if v is not None}


def build():
    im = Image.open(ROOT / "gfx/sprites/yellow.png").convert("L").copy()
    for f in range(im.size[1] // 16):
        top = next(y for y in range(16) if any(im.getpixel((x, f * 16 + y)) == BLACK for x in range(16)))
        for (x, dy), v in PLUME.items():
            y = top + dy
            if 0 <= y < 16:
                im.putpixel((x, f * 16 + y), v)
    return im


if __name__ == "__main__":
    build().save(ROOT / "gfx/sprites/yellow_feathers.png")
