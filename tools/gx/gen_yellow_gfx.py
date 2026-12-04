#!/usr/bin/env python3
"""Draws the two graphics of Yellow ("JAUNE", the straw-hat healer of the manga Pokémon: La Grande Aventure), docs/yellow.md.

No official sprite of her exists. The battle picture is an edit of art the game already has; the overworld sprite is drawn
by hand (design reference: Skeizerr's manga-faithful overworld sprite, credited in the README and CREDITS_FR):
  gfx/trainers/yellow.png  battle picture (56x56, 4 shades): the Gen 2 BUG CATCHER (gfx/gstrainers/bugcatcher.png, the
                           boy in the wide straw hat) without the net and the cage, holding a fishing rod (her weapon in
                           the manga) with its line and bobber
  gfx/sprites/yellow.png   overworld sheet (16x96: stand down / up / left, then the three walking frames), hand-drawn: a
                           straw hat with a 16-pixel brim and a band, a baggy tunic, bare legs
Run from the repository root; the PNGs are committed, the build turns them into .pic / .2bpp."""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
W, L, D, B = 255, 170, 85, 0  # white (transparent in a sprite), light, dark, black


def line(img, p, q, color):
    """Bresenham line from p to q."""
    (x0, y0), (x1, y1) = p, q
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        img.putpixel((x0, y0), color)
        if (x0, y0) == (x1, y1):
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def trainer_pic():
    img = Image.open(ROOT / "gfx/gstrainers/bugcatcher.png").convert("L")
    # the net, its handle and the bug cage out (the raised fist ends at x = 37)
    for y in range(0, 56):
        for x in range(38, 56):
            img.putpixel((x, y), W)
    for y in range(43, 56):  # the cage stood under the left hand
        for x in range(28, 46):
            img.putpixel((x, y), W)
    # the rod, from the fist to the upper right; the line hangs from its tip, a bobber at the end
    line(img, (37, 23), (52, 9), B)
    line(img, (38, 23), (53, 9), D)  # a second, lighter pixel row gives the rod some body
    line(img, (53, 10), (53, 41), D)
    for dx, dy, c in ((-1, 0, W), (0, 0, B), (1, 0, B), (2, 0, W)):
        img.putpixel((52 + dx, 42 + dy), c)
    rows = (".##.", "#DD#", "#LL#", ".##.")
    cols = {".": W, "#": B, "D": D, "L": L}
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            img.putpixel((51 + i, 42 + j + (1 if j else 0)), cols[ch])
    return img


# The overworld sprite is drawn by hand, pixel by pixel, in the Gen 1/2 overworld style (16x16, 4 shades: '.' transparent,
# 'o' light, '#' dark, '@' black). The silhouette is what tells her from the player at a glance: a straw hat whose brim
# spans the whole 16 pixels (the player's cap is 12 wide), a round crown and a band (the green of Skeizerr's version,
# the colour of the manga's hat band), a baggy tunic and bare legs. Her object palette is the green one: the light shade
# is the straw / skin orange, the dark one the green of the band and the tunic.
# The walking frames are the standing ones with the head one pixel lower (as in every overworld sprite); the engine
# flips the one walking frame of each direction to alternate the steps.
HAT = [
    "......@@@@......",
    "....@@oooo@@....",
    "...@oooooooo@...",
    "..@##########@..",
    ".@@oooooooooo@@.",
    "@@oooooooooooo@@",
    ".@@@@@@@@@@@@@@.",
]
BLANK = "." * 16

DOWN_STAND = HAT + [
    "...@oooooooo@...",
    "...@oo@oo@oo@...",
    "....@oooooo@....",
    "..@@@@@@@@@@@@..",
    ".@oo@######@oo@.",
    ".@oo@######@oo@.",
    "...@@######@@...",
    "....@oo@@oo@....",
    "....@@@..@@@....",
]

UP_STAND = HAT + [
    "...@oooooooo@...",
    "...@oooooooo@...",
    "....@oooooo@....",
    "..@@@@@@@@@@@@..",
    ".@oo@######@oo@.",
    ".@oo@######@oo@.",
    "...@@######@@...",
    "....@oo@@oo@....",
    "....@@@..@@@....",
]

LEFT_STAND = HAT + [
    "...@oooooooo@...",
    "..@oo@oooooo@...",
    "...@oooooooo@...",
    "....@@@@@@@@....",
    "....@oo#####@...",
    "....@oo#####@...",
    "....@@@#####@...",
    ".....@oo@oo@....",
    ".....@@@@@@.....",
]

DOWN_WALK = [BLANK] + DOWN_STAND[0:10] + [
    "..@@@@@@@@@@@@..",
    ".@oo@######@oo@.",
    "...@@######@@...",
    "...@oo@@@@oo@...",
    "...@@@@...@@....",
]

UP_WALK = [BLANK] + UP_STAND[0:10] + [
    "..@@@@@@@@@@@@..",
    ".@oo@######@oo@.",
    "...@@######@@...",
    "...@oo@@@@oo@...",
    "...@@@@...@@....",
]

LEFT_WALK = [BLANK] + LEFT_STAND[0:10] + [
    "....@@@@@@@@....",
    "....@oo#####@...",
    "....@@@#####@@..",
    "...@oo@@@@@oo@..",
    "...@@@@..@@@....",
]

OVERWORLD_FRAMES = (DOWN_STAND, UP_STAND, LEFT_STAND, DOWN_WALK, UP_WALK, LEFT_WALK)
SHADES = {".": W, "o": L, "#": D, "@": B}


def sprite_sheet():
    """The overworld sheet, 16x96: stand down / up / left, then the three walking frames."""
    out = Image.new("L", (16, 16 * len(OVERWORLD_FRAMES)), W)
    for f, rows in enumerate(OVERWORLD_FRAMES):
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), f"frame {f} is not 16x16"
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                out.putpixel((x, f * 16 + y), SHADES[ch])
    return out


def main(out=None):
    """Writes the two PNGs under `out` (default: the repository)."""
    out = Path(out) if out else ROOT
    for rel, img in (("gfx/trainers/yellow.png", trainer_pic()), ("gfx/sprites/yellow.png", sprite_sheet())):
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        img.save(out / rel)
        print(out / rel)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
