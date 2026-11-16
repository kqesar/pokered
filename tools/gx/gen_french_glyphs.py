#!/usr/bin/env python3
"""Draw the French glyphs into gfx/gs/font.png and the Pokedex unit tiles.

Run once (the PNGs are committed); idempotent. The code points are listed in
constants/charmap.asm ("French glyphs"). Accented letters are the GS letter plus
an accent, elisions are a narrow letter plus an apostrophe in one 8x8 tile."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "gfx/gs/font.png"
DEX = ROOT / "gfx/pokedex/pokedex.png"

# accents (rows 0-1 above the x-height, ".": blank, "#": ink)
GRAVE = ["....##..", "......##"]                # mirror of the GS acute of "é"
CIRC = ["...#....", "..#.#..."]
TREMA_E = ["..#..#..", "........"]              # the "e" body starts on row 2
TREMA_I = ["........", "..#.#..."]               # the "i" dot row is row 1

# narrow letters (cols 0-4) for the elisions; the apostrophe (cols 6-7) is added below
ELISION = {
    "c'": ["", "", ".####...", "#.......", "#.......", "#.......", ".####...", ""],
    "d'": ["....#...", "....#...", "....#...", ".####...", "#...#...", "#...#...", ".####...", ""],
    "j'": ["", "....#...", "", "....#...", "....#...", "....#...", "....#...", "..##...."],
    "l'": ["...#....", "...#....", "...#....", "...#....", "...#....", "...#....", "...#....", ""],
    "m'": ["", "", "##.##...", "#.#.#...", "#.#.#...", "#.#.#...", "#.#.#...", ""],
    "n'": ["", "", "####....", "#...#...", "#...#...", "#...#...", "#...#...", ""],
    "p'": ["", "", "####....", "#...#...", "#...#...", "####....", "#.......", "#......."],
    "s'": ["", "", ".####...", "#.......", ".####...", "....#...", "####....", ""],
    "t'": ["", "..#.....", "####....", "..#.....", "..#.....", "..#.....", "...##...", ""],
    "u'": ["", "", "#...#...", "#...#...", "#...#...", "#...#...", ".####...", ""],
    "y'": ["", "", "#...#...", "#...#...", "#...#...", ".####...", "....#...", "####...."],
}
# apostrophe: a 2x2 block and a tail falling to the left, like the GS "'"
APOSTROPHE = {0: (6, 7), 1: (6, 7), 2: (7,), 3: (6,)}

PLUS = ["", "...#....", "...#....", ".#####..", "...#....", "...#....", "", ""]

# code -> (base glyph code or None, rows overlaid on it, or the full tile)
LETTERS = {  # accented letters: (code, base letter code, accent rows)
    0xC9: (0xA0, GRAVE),    # à (a)
    0xCA: (0xA4, GRAVE),    # è (e)
    0xCB: (0xB4, GRAVE),    # ù (u)
    0xCC: (0xA2, None),     # ç (c + cedilla)
    0xCD: (0xA0, CIRC),     # â
    0xCE: (0xA4, CIRC),     # ê
    0xCF: (0xA8, CIRC),     # î (i)
    0xD0: (0xAE, CIRC),     # ô (o)
    0xD1: (0xB4, CIRC),     # û
    0xD2: (0xA8, TREMA_I),  # ï
    0xBC: (0xA4, TREMA_E),  # ë
}
ELISION_CODES = {0xD3: "c'", 0xD4: "d'", 0xD5: "j'", 0xD6: "l'", 0xD7: "m'", 0xD8: "n'",
                 0xD9: "p'", 0xDA: "s'", 0xDB: "t'", 0xDC: "u'", 0xEB: "y'"}
PLUS_CODE = 0xBB
# the "owned" Poke Ball of the wild enemy HUD (color/draw_hud_pokeball_gfx.asm, tile $e9)
OWNED_BALL = ["", ".####...", "##.###..", "######..", "#....#..", "#....#..", ".####...", ""]
BALL_CODE = 0xE9


def read(im, code, per_row=16):
    i = code - 0x80
    tx, ty = i % per_row, i // per_row
    return [[im.getpixel((tx * 8 + x, ty * 8 + y)) < 128 for x in range(8)] for y in range(8)]


def write(im, code, rows):
    i = code - 0x80
    tx, ty = i % 16, i // 16
    for y in range(8):
        for x in range(8):
            im.putpixel((tx * 8 + x, ty * 8 + y), 0 if rows[y][x] else 255)


def from_strings(rows):
    rows = [r or "........" for r in rows]
    return [[c == "#" for c in r] for r in rows]


def main():
    im = Image.open(FONT)
    # the letters are read before anything is drawn (bases never move)
    base = {c: read(im, c) for c in {b for b, _ in LETTERS.values()}}
    for code, (b, accent) in LETTERS.items():
        tile = [row[:] for row in base[b]]
        if accent is None:                                  # cedilla under the c
            tile[7][3] = tile[7][4] = True
        else:
            for y, r in enumerate(accent):
                tile[y] = [c == "#" for c in r]
        write(im, code, tile)
    for code, key in ELISION_CODES.items():
        tile = from_strings(ELISION[key])
        for y, xs in APOSTROPHE.items():
            for x in xs:
                tile[y][x] = True
        write(im, code, tile)
    write(im, PLUS_CODE, from_strings(PLUS))
    write(im, BALL_CODE, from_strings(OWNED_BALL))
    im.save(FONT)

    # Pokedex: <M> / <K> / <G> ($60-$62) are the GS letters m, k and the existing g
    dex = Image.open(DEX)
    for i, code in ((0, 0xAC), (1, 0xAA)):                  # tile 0 = m, tile 1 = k
        src = read(im, code)
        for y in range(8):
            for x in range(8):
                dex.putpixel((i * 8 + x, y), 0 if src[y][x] else 255)
    dex.save(DEX)


if __name__ == "__main__":
    main()
