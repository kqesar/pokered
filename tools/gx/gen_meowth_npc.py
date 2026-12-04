#!/usr/bin/env python3
"""Builds gfx/sprites/meowth.png, the overworld NPC sprite of Meowth (Jessie and James, B10.3).

Meowth stands on two legs, like the one of the anime: the follower views (gfx/follower_views/meowth.png, docs/follower.md)
are a quadruped from the side, so this sheet is drawn by hand here. No upright Meowth exists in the Gen 1-3 sprites of
pokeyellow, pokecrystal, pokered-template or polishedcrystal (their Meowths are the quadruped battle pics, party icons and
follower art), so there is nothing to borrow: the head (two pointed ears, the coin on the forehead, the cream face)
follows the follower art, the body is new.

An NPC sheet is 6 cells of 16x16: down, up, left standing, then down, up, left walking (right is the mirror of left).
Walking changes the legs and the swing of one arm. The 4 shades are those of the overworld palette (PAL_OW_BROWN):
'.' transparent, '-' light (the cream body), '+' dark (ears, coin, paws, tail), '#' black (outline).

Usage: gen_meowth_npc.py   (rewrites gfx/sprites/meowth.png)
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gfx/sprites/meowth.png"

CELLS = {}

# the front and back: the head (9 rows), then the torso with the arms, the legs apart and the tail curling out on the right
CELLS["down"] = """
..##........##..
..#+#......#+#..
..#++######++#..
..#+--#++#--+#..
..#---#++#---#..
#.#--#-##-#--#.#
.#.#--------#.#.
...#--#--#--#...
....#--##--#.##.
.....#----#.#++#
...#-#----#-##+#
...#-#-##-#-##+#
...#+#----#+#.##
....##----##.##.
....#-#..#-#....
..###+#..#+###..
"""

CELLS["down2"] = """
..##........##..
..#+#......#+#..
..#++######++#..
..#+--#++#--+#..
..#---#++#---#..
#.#--#-##-#--#.#
.#.#--------#.#.
...#--#--#--#...
....#--##--#.##.
.....#----#.#++#
...#-#----#-##+#
...#-#-##-#-##+#
....#+----#+#.##
....##----##.##.
.....#-#.#-#....
...###+#.#+###..
"""

CELLS["up"] = """
..##........##..
..#+#......#+#..
..#++######++#..
..#--------+-#..
..#----------#..
#.#----------#.#
.#.#--------#.#.
...#--------#...
....##----##.##.
.....#----#.#++#
...#-#----#-##+#
...#-#----#-##+#
...#+#----#+#.##
....##----##.##.
....#-#..#-#....
..###+#..#+###..
"""

CELLS["up2"] = """
..##........##..
..#+#......#+#..
..#++######++#..
..#--------+-#..
..#----------#..
#.#----------#.#
.#.#--------#.#.
...#--------#...
....##----##.##.
.....#----#.#++#
...#-#----#-##+#
...#-#----#-##+#
....#+----#+#.##
....##----##.##.
.....#-#.#-#....
...###+#.#+###..
"""

LEFT_TOP = """
................
...##..##.......
..#+#..#+#......
..#++####+#.....
.#--+++++--#....
.#--#------#....
##---------#.##.
.#---#-----#.#+#
..##------##.#+#
"""
CELLS["left"] = LEFT_TOP.strip("\n") + """
...#------#.#+#.
...#-+----#.#+#.
..#+#----#.##+#.
...##---#...###.
....#-#-#.......
....#+#+#.......
...##+#.##......
"""
CELLS["left2"] = LEFT_TOP.strip("\n") + """
...#------#.#+#.
...#-+----#.#+#.
..#+#----#.##+#.
...##---#...###.
....#--##.......
...#+#.#+#......
..##+#..##......
"""

ORDER = ["down", "up", "left", "down2", "up2", "left2"]
SHADE = {".": 255, "-": 170, "+": 85, "#": 0}


def cell_img(name):
    rows = CELLS[name].strip("\n").split("\n")
    assert len(rows) == 16, (name, len(rows))
    im = Image.new("L", (16, 16), 255)
    for y, r in enumerate(rows):
        assert len(r) == 16, (name, y, len(r))
        for x, c in enumerate(r):
            im.putpixel((x, y), SHADE[c])
    return im


def main():
    out = Image.new("L", (16, 96), 255)
    for i, name in enumerate(ORDER):
        out.paste(cell_img(name), (0, i * 16))
    out.save(OUT)


if __name__ == "__main__":
    main()
