#!/usr/bin/env python3
"""Party menu icons of the six Hoenn species (gfx/icons/mon/<name>.png).

Hand-reduced to 16x16 from the Gen 8 box icons (PokeAPI sprites,
sprites/pokemon/versions/generation-viii/icons/<dex>.png): rows and columns of
the source pixel art were dropped (nearest neighbour keeps the 1-px outlines and
the eyes), then the outline and the details were fixed by hand. The grids below
are the source of truth: edit them, then run this script.

Shades: '.' white (transparent), '-' light, '+' dark, '#' black. In the party
menu, light / dark take the colors of the species' battle palette (e.g. blue
body and red wings for Salamence). Frame 2 is frame 1 one pixel higher (hop),
so every icon leaves its top row empty.

Usage: hoenn_icons.py
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SHADES = {".": 255, " ": 255, "-": 170, "+": 85, "#": 0}

ICONS = {
    "aron": """
        ................
        ................
        ................
        ................
        ....####........
        ...#+.--#..##...
        ..#..----##..#..
        .#..--++-++.-#..
        .#.---++--+---#.
        #+.--++---+-++-#
        #.--+.++--+-++-#
        #.--##.+--+---+#
        #---#+.+-+++++#.
        .#-+-#+-++++#-#.
        ..#---###+-#.##.
        ...###...##.....
    """,
    "lairon": """
        ................
        ................
        ................
        ................
        .......##.##....
        ....###..#..#...
        ...#..-+--+-+#..
        ..#.--+-...-+#..
        .#.-----+-++--#.
        #..--++-.++++++#
        #+.++-.-++++-.#.
        #----##-+++++-#.
        .#--##.-++.--#..
        .#-+---+-+####..
        ..####.#.+#.....
        .......###......
    """,
    "aggron": """
        ................
        ................
        ................
        .###..###.......
        .#..##...##.....
        ..#.-+..+..-#...
        .##..++-..+-.#..
        #...-+#.-+++--#.
        .####++--+++##..
        ...#++-+++++#.##
        ..#.++++++.##+#.
        ..##+##+++++#+#.
        ....#.#++++++++#
        .....#..++++++#.
        ....#-++##+++#..
        ....###...###...
    """,
    "bagon": """
        ................
        .....###........
        .####..+#.......
        #-+...--..#.....
        #-+..+....-#....
        .#-++.++.-#.....
        #---++.#.+.#....
        #-----..++.#....
        #+---++++++-#...
        .#+++++.+++-+#..
        ..##...+++++-#..
        ....#+++--+-+#..
        ....#++.++---+#.
        .....#####+++#..
        ..........#--#..
        ...........##...
    """,
    "shelgon": """
        ................
        .....######.....
        ....#.-..--##...
        ...#--.--....#..
        ..#-..-...---#..
        .#.-.....-....#.
        .#..--.-...--.-#
        .#.-+++-..-..--#
        .#-.#+++..----#.
        .#.+++++------#.
        .#--+++------#..
        ..#+---------#..
        ..#-+#-----#++#.
        ..###.##--#.##..
        .......#--#.....
        ........###.....
    """,
    "salamence": """
        ................
        ................
        ................
        ................
        .....##.........
        .##..#++#####...
        .#-#.#+++++++#..
        .#-+##++++++++#.
        .#-+.--+##++++#.
        #--------##++#+#
        .#...+--+#++#.##
        ..####++--+---+#
        ...#--..------+#
        ..#---#--+--#+-#
        ..###..##--#.##.
        .........#.#....
    """,
}


def grid_image(text):
    rows = [r.strip() for r in text.strip().splitlines()]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    assert set(rows[0]) <= {".", " "}, "the top row must stay empty (frame 2 hop)"
    img = Image.new("L", (16, 16), 255)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            img.putpixel((x, y), SHADES[ch])
    return img


def main():
    for name, text in ICONS.items():
        frame = grid_image(text)
        out = Image.new("L", (16, 32), 255)
        out.paste(frame, (0, 0))
        out.paste(frame.crop((0, 1, 16, 16)), (0, 16))  # frame 2: one pixel up
        path = ROOT / "gfx/icons/mon" / f"{name}.png"
        out.save(path)
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
