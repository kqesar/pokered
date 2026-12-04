#!/usr/bin/env python3
"""Views of the follower Pokémon (gfx/follower_views/<name>.png), B6.8 and B6.8b.

The follower shows a view per direction (docs/follower.md): front (going down), back (going
up) and side (facing left; mirrored by the engine for right), each a 16x16 picture in 2
frames stacked (16x32, 4 shades, like the party menu icons in gfx/icons/mon/). The three are
stacked in one 16x96 PNG, front first: 24 tiles, 384 bytes once built, in the order the engine
copies them to VRAM bank 1 (tiles 0-7 front, 8-15 back, 16-23 side). Drawn with the species'
palette (data/pokemon/follower_palettes.asm: light, dark, and the black outline), like the icon.

Source: `graphics/pokemon/<name>/overworld.png` of pokeemerald-expansion, 6 frames of 32x32
(Steelix: 64x64; Kadabra has 8, the extra ones come after the 6): down 0-1, up 2-3, left 4-5
(palette index 0 is transparent); credits in docs/follower.md. Reduction, per view:
- the sprite is scaled uniformly to fit the icon's height and the 16 columns, within 30 % of the
  scale of the species' tightest view (SCALE_SPREAD) so that its size does not change much between
  directions, and it stands on the icon's ground line, centred on the icon's box;
- each output pixel takes the nearest of the species' three colours (light, dark, black) to
  the source pixels under it, in RGB: the shades are those of the palette table, never a
  luminance guess (the icon's light shade is not always the brighter colour). A pixel that is
  mostly outline is black; the silhouette's edge is black, as for every icon;
- the two frames are the two source frames, on the same grid; when they reduce to the same
  picture, frame 2 is frame 1 one pixel higher (the hop), (its top row stays empty).

A view listed in RETOUCH uses its hand-made grid instead (16 rows: frame 1, frame 2 is the
hop; 32 rows: both frames), or the party menu icon as it is (value ICON: its front view, hand-drawn,
is better than any reduction). Shades: '.' white (transparent), '-' light, '+' dark, '#' black.

The script also writes the files that put the views in the ROM:
- gfx/follower_views.asm: the INCBINs, in sections of SECTION_VIEWS species (pinned in
  layout.link, banks $40-$44, the new half of the 2 MB ROM);
- data/pokemon/follower_view_pointers.asm: one entry per species (Pokédex order).

Usage: follower_views.py [--upstream DIR] [--sheet FILE] [--dump] [--batch N | name ...]
  --upstream  a pokeemerald-expansion checkout (graphics/pokemon/*/overworld.png);
              default: $POKEEMERALD_EXPANSION
  --sheet     a review sheet: per species the source down / left / up, then front, side and
              back (2 frames each), x4 on the grass colour in the table's colours
  --dump      print the grids of the automatic views (to start a hand retouch from them)
  --batch N   the species of batch N (1-4); name ... : these species
  Without --batch or names, only the ROM files are rewritten (from the PNGs already there).
"""
import argparse
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gfx/follower_views"
SHADES = {".": 255, " ": 255, "-": 170, "+": 85, "#": 0}
LETTER = {255: ".", 170: "-", 85: "+", 0: "#"}
GRASS = (120, 200, 90)
SECTION_VIEWS = 42  # species per ROM section: 42 * 384 bytes = 15.75 KiB, one bank, see write_asm
VIEWS = ("front", "back", "side")
FIRST_FRAME = {"front": 0, "back": 2, "side": 4}  # in the source sheet; each view has 2 frames

# Batches of the review (docs/follower.md): the 193 species, ~50 at a time.
BATCH_1 = """bulbasaur ivysaur venusaur charmander charmeleon charizard squirtle wartortle blastoise
pikachu raichu eevee vaporeon jolteon flareon pidgey pidgeotto pidgeot rattata raticate
caterpie metapod butterfree weedle kakuna beedrill nidoran_f nidorina nidoqueen
nidoran_m nidorino nidoking clefairy jigglypuff snorlax mew mewtwo""".split()
BATCH_2 = """spearow fearow ekans arbok sandshrew sandslash clefable vulpix ninetales wigglytuff
zubat golbat oddish gloom vileplume paras parasect venonat venomoth diglett dugtrio meowth persian
psyduck golduck mankey primeape growlithe arcanine poliwag poliwhirl poliwrath abra kadabra
alakazam machop machoke machamp bellsprout weepinbell victreebel tentacool tentacruel geodude
graveler golem ponyta rapidash slowpoke slowbro""".split()
BATCH_3 = """magnemite magneton farfetchd doduo dodrio seel dewgong grimer muk shellder cloyster gastly
haunter gengar onix drowzee hypno krabby kingler voltorb electrode exeggcute exeggutor cubone marowak
hitmonlee hitmonchan lickitung koffing weezing rhyhorn rhydon chansey tangela kangaskhan horsea
seadra goldeen seaking staryu starmie mr_mime scyther jynx electabuzz magmar pinsir tauros magikarp
gyarados""".split()
BATCH_4 = """lapras ditto porygon omanyte omastar kabuto kabutops aerodactyl articuno zapdos moltres dratini
dragonair dragonite steelix pichu cleffa igglybuff crobat bellossom politoed espeon umbreon slowking
scizor kingdra porygon2 tyrogue hitmontop smoochum elekid magby blissey larvitar pupitar tyranitar
aron lairon aggron bagon shelgon salamence mime_jr happiny munchlax magnezone lickilicky rhyperior
tangrowth electivire magmortar leafeon glaceon porygon_z sylveon annihilape""".split()
BATCHES = [BATCH_1, BATCH_2, BATCH_3, BATCH_4]
ALL = BATCH_1 + BATCH_2 + BATCH_3 + BATCH_4

# Hand-retouched views: a 16x16 grid (frame 1; the script makes frame 2 one pixel higher) or 32 rows
# (both frames), the source of truth for them. RETOUCH_BACK: B6.8; RETOUCH_FRONT / RETOUCH_SIDE: B6.8b.
RETOUCH_BACK = {
    "bulbasaur": """
        ................
        .......##.......
        ..##..#++#..##..
        .#++##----##++#.
        .#++#------#++#.
        .#+++------+++#.
        ..#+--------+#..
        ..#+--------+#..
        ...#+------+#...
        ..#+++----+++#..
        .#++++++++++++#.
        .#++++++++++++#.
        ..#++++++++++#..
        ..#++++++++++#..
        ..#+++####+++#..
        ...###....###...
    """,
    "ivysaur": """
        ................
        ...###....###...
        ..#+++#..#+++#..
        ..#++######++#..
        ..#++#++++#++#..
        ..#+#+--+++#+#..
        .#--#+-++++#--#.
        #---#++++++#---#
        #----#++++#----#
        #----+####+----#
        .#--++++++++--#.
        ..#++++++++++#..
        ..#++++++++++#..
        ..#++++++++++#..
        ..#+++#++#+++#..
        ...###.##.###...
    """,
    "pidgey": """
        ................
        ......#.##......
        .....#+#++#.....
        .....#-+--#.....
        ....#------#....
        ....#------#....
        ....#------#....
        ...##------##...
        ..#+++####+++#..
        .#++++++++++++#.
        .#++++++++++++#.
        .#++++++++++++#.
        .#-++++++++++-#.
        ..#-++----++-#..
        ...#-#-##-#-#...
        ....#.#..#.#....
    """,
    "jigglypuff": """
        ................
        ...#........#...
        ..#-#..##..#-#..
        ..#-+##--##+-#..
        ..#-+---+--+-#..
        ..#----------#..
        ..#----------#..
        .#------------#.
        .#------------#.
        .#------------#.
        .#------------#.
        .#------------#.
        ..#--++++++--#..
        ...#+++--+++#...
        ...#+++##+++#...
        ....###..###....
    """,
    "mew": """
        ................
        ....#....#......
        ...#-####-#.....
        ..#--------#....
        ...#------#.....
        ..#--------#....
        ..#--------#.#..
        ..#--------##+#.
        ...#------#.#+#.
        ..###----####-#.
        .#--++++++--#-#.
        .#----------#-#.
        ..##------###-#.
        ....#----#---#..
        ...#++##++###...
        ....##..##......
    """,
    "caterpie": """
        ................
        .....#....#.....
        ....#+####+#....
        ....#+----+#....
        ...#--------#...
        ..#--------+-#..
        ..#--------+-#..
        ..#--------+-#..
        ...#-------+#...
        ....#++++++#....
        ....#------#....
        ...#--------#...
        ....#-++++-#....
        ....#------#....
        ....#+----+#....
        .....######.....
    """,
    "spearow": """
        ................
        .......##.......
        .....##++##.....
        ....#+#++#+#....
        .....#++++#.....
        ....#++++++#....
        ....#++++++#....
        ...##++++++##...
        ..#--#++++#--#..
        ..#--#++++#--#..
        ..#--#++++#--#..
        ...#-#++++#-#...
        ...#++++++++#...
        ....##----##....
        .....#-##-#.....
        ......#..#......
    """,
    "fearow": """
        ................
        ......####......
        .....#+--+#.....
        .....#++++#.....
        .....#++++#.....
        ...###++++###...
        .##---#++#---##.
        #----##++##----#
        #----##++##----#
        #----#++++#----#
        #+---#++++#---+#
        .#+--#++++#--+#.
        ..#+--------+#..
        ...###----###...
        .....#-##-#.....
        ......#..#......
    """,
    "persian": """
        ................
        ...#......#.....
        ..#+#.##.#+#....
        ..#++#--#++#....
        ...#+----+#.....
        ..#--------#....
        ..#--------#....
        ..#--------+#...
        ...#------##+#..
        ...#++++++#.#-#.
        ..#--------##-#.
        ..#--------##-#.
        ..#----------#..
        ...#------###...
        ..#++---++#.....
        ...#######......
    """,
    "geodude": """
        ................
        ................
        ................
        ................
        ......####......
        .....#----#.....
        ....#-+----#....
        .###-----+--###.
        #--------------#
        #-+--#----#--+-#
        -----#----#-----
        #----#++++#----#
        #+++-######-+++#
        .####......####.
        ................
        ................
    """,
    "primeape": """
        ................
        .....#.##.#.....
        ....#+#++#+#....
        ....#++++++#....
        ....#++++++#....
        ..###++++++###..
        .#--#------#--#.
        .#--#------#--#.
        .#--#------#--#.
        .#--#------#--#.
        .#--#------#--#.
        .#++#------#++#.
        .#++#--##--#++#.
        ..###------###..
        ....#++##++#....
        .....##..##.....
    """,
    "dodrio": """
        ................
        .......#........
        ...#..#+#...#...
        ..#+#.#--#.#+#..
        ..#-##----##-#..
        .#---#----#---#.
        .#---##++##---#.
        .#---##++##---#.
        ..#+###++###+#..
        ..#+++#++#+++#..
        ...#++++++++#...
        ...#++++++++#...
        ...#++++++++#...
        ....#--++--#....
        ....#--##--#....
        .....##..##.....
    """,
    "lapras": """
        ................
        .....#.##.#.....
        ....#+#++#+#....
        ....#++++++#....
        ....#++++++#....
        ....#++++++#....
        ....#+----+#....
        ....#--+---#....
        .###-++--+--###.
        #+++--------+++#
        #+++----+---+++#
        #+++-+----+-+++#
        .###--------###.
        ..#+++-+--+++#..
        ..#+++----+++#..
        ...##########...
    """,
    "steelix": """
        ................
        ....#.####.#....
        ...#+#----#+#...
        ...#+------+#...
        ....#------#....
        ....#------#....
        .....#----#.....
        ....########....
        ...#++-+-+++#...
        ....#++++++#....
        .....######.....
        ....#++-+++#....
        ....#+####+#....
        .....#-+++#.....
        .....#++++#.....
        ......####......
    """,
}

ICON = "icon"  # as the value of a RETOUCH entry: the party menu icon itself (hand-drawn, 2 frames)

RETOUCH_FRONT = {
    "charmander": ICON,
    "charmeleon": ICON,
    "squirtle": ICON,
    "eevee": ICON,
    "raticate": ICON,
    "nidoran_f": ICON,
    "beedrill": ICON,
    "mew": ICON,
    "spearow": ICON,
    "fearow": ICON,
    "ekans": ICON,
    "arbok": ICON,
    "sandshrew": ICON,
    "clefable": ICON,
    "ninetales": ICON,
    "wigglytuff": ICON,
    "persian": ICON,
    "golduck": ICON,
    "mankey": ICON,
    "primeape": ICON,
    "arcanine": ICON,
    "poliwhirl": ICON,
    "poliwrath": ICON,
    "machop": ICON,
    "victreebel": ICON,
    "graveler": ICON,
    "magneton": ICON,
    "grimer": ICON,
    "muk": ICON,
    "shellder": ICON,
    "cloyster": ICON,
    "gastly": ICON,
    "drowzee": ICON,
    "voltorb": ICON,
    "rhyhorn": ICON,
    "tangela": ICON,
    "scyther": ICON,
    "magikarp": ICON,
    "kabutops": ICON,
    "zapdos": ICON,
    "articuno": ICON,
    "slowking": ICON,
    "porygon2": ICON,
    "smoochum": ICON,
    "hitmontop": ICON,
    "espeon": ICON,
    "politoed": ICON,
    "aron": ICON,
    "aggron": ICON,
    "lairon": ICON,
    "rhyperior": ICON,
    "tyranitar": ICON,
    "sylveon": ICON,
    "happiny": ICON,
    "salamence": ICON,
    "nidorina": ICON,
    "venonat": ICON,
    "oddish": ICON,
}

RETOUCH_SIDE = {
}

RETOUCH = {"front": RETOUCH_FRONT, "back": RETOUCH_BACK, "side": RETOUCH_SIDE}


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


# ------------------------------------------------------------------ sources

def source_frames(upstream, name):
    """The 6 RGBA frames (32x32, 64x64 for Steelix) of the upstream sheet: 0-1 down (front),
    2-3 up (back), 4-5 left (side)."""
    path = Path(upstream) / "graphics/pokemon" / name / "overworld.png"
    pal = Image.open(path)  # indexed: color 0 is the transparent one
    side = pal.size[1]  # 32, or 64 for the biggest species (Steelix)
    assert side in (32, 64) and pal.size[0] >= 6 * side and pal.mode == "P", (path, pal.size, pal.mode)
    mask = Image.new("L", pal.size)
    mask.putdata([0 if i == 0 else 255 for i in pal.get_flattened_data()])
    img = pal.convert("RGBA")
    img.putalpha(mask)
    return [img.crop((side * i, 0, side * i + side, side)) for i in range(6)]


def icon_frame(name):
    """Frame 1 of the icon as rows of shade values (255, 170, 85, 0)."""
    img = Image.open(ROOT / "gfx/icons/mon" / f"{name}.png").convert("L")
    return [[img.getpixel((x, y)) for x in range(16)] for y in range(16)]


def bbox(alpha_rows):
    xs = [x for row in alpha_rows for x, v in enumerate(row) if v]
    ys = [y for y, row in enumerate(alpha_rows) if any(row)]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def alpha_of(frame):
    w, h = frame.size
    return [[1 if frame.getpixel((x, y))[3] >= 128 else 0 for x in range(w)] for y in range(h)]


def union_box(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def table_colors(name):
    """The species' colours {170: light, 85: dark, 0: black} in 0-255 RGB, from the palette table
    (data/pokemon/follower_palettes.asm, the colours the follower and the party icon get)."""
    import gen_follower_palettes as gp  # (it imports this module: not at the top)
    names = {n.upper(): n for n, _ in dex_order()}
    index = next(i for i, c in gp.internal_indexes() if names.get(c) == name)
    vals = gp.read_table()[index]
    return {170: gp.from5(vals[0]), 85: gp.from5(vals[1]), 0: (0, 0, 0)}


# ------------------------------------------------------------------ reduction

def footprint(frame, x0, y0, x1, y1):
    """Pixels of `frame` under the source rectangle [x0,x1) x [y0,y1), with the weight
    of their overlap: [(rgb, weight)] for the opaque ones, and the total area."""
    out, area = [], 0.0
    for sy in range(max(0, int(y0)), min(frame.size[1], int(y1) + 1)):
        for sx in range(max(0, int(x0)), min(frame.size[0], int(x1) + 1)):
            w = (min(x1, sx + 1) - max(x0, sx)) * (min(y1, sy + 1) - max(y0, sy))
            if w <= 0:
                continue
            area += w
            r, g, b, a = frame.getpixel((sx, sy))
            if a >= 128:
                out.append(((r, g, b), w))
    return out, area


OUTLINE_SHARE = 0.6  # a source colour darker than this share of the darker body colour is outline
OUTLINE_LUM = 25  # ... and never brighter than this luminance: the upstream outlines are pure black, a dark body shade (luminance 40-70) is not


def outline_limit(colors):
    return min(OUTLINE_SHARE * min(lum(colors[170]), lum(colors[85])), OUTLINE_LUM)


def nearest(colors, rgb):
    """The shade (170, 85 or 0) of a source colour: black when it is much darker than both body
    colours (the outline, even when the body is a dark colour), else the nearest of the light and
    dark colours in RGB, never a luminance guess."""
    if lum(rgb) <= outline_limit(colors):
        return 0
    return min((170, 85), key=lambda s: sum((a - b) ** 2 for a, b in zip(colors[s], rgb)))


BLACK_SHARE = 0.3  # a pixel is black when this share of its source area is outline


FEATURE_SIZE = 24  # an outline-coloured blob of at most this many source pixels, inside the sprite


def features(frame, colors):
    """The centres of the small dark blobs inside the sprite (eyes, nostrils, a mouth...): [(x, y)]
    in source pixels. A blob that touches the transparent part or the frame is outline, not a feature.
    They are kept as one black pixel even when no output pixel is mostly dark, so a face survives."""
    w, h = frame.size
    limit = outline_limit(colors)
    px = frame.load()
    dark = {(x, y) for y in range(h) for x in range(w) if px[x, y][3] >= 128 and lum(px[x, y][:3]) <= limit}
    seen, out = set(), []
    for start in dark:
        if start in seen:
            continue
        blob, stack, outer = [], [start], False
        seen.add(start)
        while stack:
            x, y = stack.pop()
            blob.append((x, y))
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if not (0 <= nx < w and 0 <= ny < h) or px[nx, ny][3] < 128:
                    outer = True
                elif (nx, ny) in dark and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    stack.append((nx, ny))
        if not outer and len(blob) <= FEATURE_SIZE:
            out.append((sum(x for x, _ in blob) / len(blob), sum(y for _, y in blob) / len(blob)))
    return out


def smooth(grid):
    """Lone light / dark pixels inside a patch of the other shade become that shade (a median
    filter on the body shades only: black, the eyes and the outline, are left alone). The texture of
    a sprite (scales, dither) turns into noise at half size, a flat patch reads better."""
    out = [row[:] for row in grid]
    for y in range(16):
        for x in range(16):
            v = grid[y][x]
            if v not in (85, 170):
                continue
            around = [grid[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                      if (dx or dy) and 0 <= y + dy < 16 and 0 <= x + dx < 16]
            other = 85 if v == 170 else 170
            if sum(1 for a in around if a == other) >= 5 and sum(1 for a in around if a == v) <= 1:
                out[y][x] = other
    grid[:] = out


def reduce_frame(frame, sbox, geom, colors):
    """16x16 rows of shades from one source frame. `geom` = (f, ox, oy, ow, oh): the output
    rectangle of the source box `sbox` (shared by the two frames of a view). A pixel is
    opaque when the source covers half of it; the silhouette's edge is black."""
    f, ox, oy, ow, oh = geom
    w, h = sbox[2] - sbox[0], sbox[3] - sbox[1]
    grid = [[255] * 16 for _ in range(16)]
    for y in range(oh):
        for x in range(ow):
            px, area = footprint(frame, sbox[0] + x * w / ow, sbox[1] + y * h / oh,
                                 sbox[0] + (x + 1) * w / ow, sbox[1] + (y + 1) * h / oh)
            cover = sum(wt for _, wt in px)
            if area <= 0 or cover / area < 0.5:
                continue
            votes = {0: 0.0, 85: 0.0, 170: 0.0}
            for rgb, wt in px:
                votes[nearest(colors, rgb)] += wt
            if votes[0] >= BLACK_SHARE * cover:
                shade = 0
            else:
                shade = 170 if votes[170] >= votes[85] else 85
            grid[oy + y][ox + x] = shade
    smooth(grid)
    for sx, sy in features(frame, colors):
        x = int((sx + 0.5 - sbox[0]) * ow / w)
        y = int((sy + 0.5 - sbox[1]) * oh / h)
        if 0 <= x < ow and 0 <= y < oh and grid[oy + y][ox + x] != 255:
            grid[oy + y][ox + x] = 0
    edge = [(x, y) for y in range(16) for x in range(16) if grid[y][x] != 255 and any(
        not (0 <= x + dx < 16 and 0 <= y + dy < 16) or grid[y + dy][x + dx] == 255
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        grid[y][x] = 0
    return grid


SCALE_SPREAD = 1.3  # a view may be at most this much bigger than the species' smallest-fitting view


def species_geometry(frames, icon):
    """{view: (sbox, geom)}: the source box of each view (both frames) and where it lands in
    the 16x16 grid. A view is scaled to fit the icon's height and the 16 columns, but not to more
    than SCALE_SPREAD times the scale of the species' tightest view, so that its size does not
    change much with the direction (a long tail in the side view would otherwise shrink the
    front); the ground line and the centre are the icon's."""
    ibox = bbox([[1 if v != 255 else 0 for v in row] for row in icon])
    boxes = {v: union_box([bbox(alpha_of(frames[FIRST_FRAME[v] + k])) for k in (0, 1)]) for v in VIEWS}
    th = min(ibox[3] - ibox[1], 15)  # as high as the icon, the top row stays empty
    fit = {v: min(16 / (b[2] - b[0]), th / (b[3] - b[1])) for v, b in boxes.items()}
    out = {}
    for v, b in boxes.items():
        f = min(fit[v], SCALE_SPREAD * min(fit.values()))
        ow, oh = max(1, round((b[2] - b[0]) * f)), max(1, round((b[3] - b[1]) * f))
        ox = max(0, min(16 - ow, round((ibox[0] + ibox[2]) / 2 - ow / 2)))
        oy = max(1, ibox[3] - oh)
        out[v] = (b, (f, ox, oy, ow, oh))
    return out


def hop(grid):
    """The same picture one pixel higher (needs an empty top row)."""
    assert all(v == 255 for v in grid[0])
    return grid[1:] + [[255] * 16]


def auto_views(upstream, name):
    """{view: (frame 1, frame 2)} reduced from the upstream sheet with the species' colours."""
    frames = source_frames(upstream, name)
    colors = table_colors(name)
    geoms = species_geometry(frames, icon_frame(name))
    out = {}
    for v in VIEWS:
        sbox, geom = geoms[v]
        g1 = reduce_frame(frames[FIRST_FRAME[v]], sbox, geom, colors)
        g2 = reduce_frame(frames[FIRST_FRAME[v] + 1], sbox, geom, colors)
        out[v] = (g1, hop(g1) if g2 == g1 else g2)
    return out


# ------------------------------------------------------------------ files

def grid_from_text(text):
    rows = [r.strip() for r in text.strip().splitlines()]
    assert len(rows) in (16, 32) and all(len(r) == 16 for r in rows), rows
    grid = [[SHADES[ch] for ch in row] for row in rows]
    return (grid, hop(grid)) if len(rows) == 16 else (grid[:16], grid[16:])


def grid_to_text(grid):
    return "\n".join("".join(LETTER[v] for v in row) for row in grid)


def icon_frames(name):
    """Both frames of the party menu icon (it faces front, bouncing on frame 2)."""
    img = Image.open(ROOT / "gfx/icons/mon" / f"{name}.png").convert("L")
    return tuple([[img.getpixel((x, 16 * k + y)) for x in range(16)] for y in range(16)] for k in (0, 1))


def retouched(view, name):
    """The hand-made frames of a view: a grid (text), or "icon": the party menu icon as it is."""
    spec = RETOUCH[view][name]
    return icon_frames(name) if spec == ICON else grid_from_text(spec)


def view_grids(upstream, name):
    """{view: (frame 1, frame 2)}: the hand grid when RETOUCH has one, else the reduction."""
    need = [v for v in VIEWS if name not in RETOUCH[v]]
    auto = {}
    if need:
        if not upstream:
            sys.exit(f"{name}: needs --upstream (a pokeemerald-expansion checkout)")
        auto = auto_views(upstream, name)
    return {v: retouched(v, name) if name in RETOUCH[v] else auto[v] for v in VIEWS}


def write_png(name, grids):
    img = Image.new("L", (16, 96), 255)
    for k, v in enumerate(VIEWS):
        for half, grid in enumerate(grids[v]):
            for y, row in enumerate(grid):
                for x, c in enumerate(row):
                    img.putpixel((x, 32 * k + 16 * half + y), c)
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{name}.png")


def read_png_views(path):
    """{view: (frame 1, frame 2)} from a 16x96 PNG."""
    img = Image.open(path).convert("L")
    assert img.size == (16, 96), (path, img.size)
    return {v: tuple([[img.getpixel((x, 32 * k + 16 * half + y)) for x in range(16)] for y in range(16)]
                     for half in (0, 1)) for k, v in enumerate(VIEWS)}


def label(name):
    return "".join(p.capitalize() for p in name.split("_"))


def dex_order():
    """Species file names in Pokédex order, and their icon labels, from the icon tables."""
    labels = re.findall(r"dw (\w+)Icon", (ROOT / "data/pokemon/mon_icon_pointers.asm").read_text())
    files = dict(re.findall(r'(\w+)Icon: INCBIN "gfx/icons/mon/(\w+)\.2bpp"',
                            (ROOT / "gfx/mon_icons_gx.asm").read_text()))
    return [(files[lb], lb) for lb in labels]


def write_asm():
    order = dex_order()
    missing = [n for n, _ in order if not (OUT / f"{n}.png").exists()]
    assert not missing, f"no views for {missing}"
    lines = ["; Views of the follower Pokémon: front, back and side, 16x16, 2 frames each (3 x 128",
             "; bytes per species), see docs/follower.md. Generated by tools/gx/follower_views.py from",
             f"; gfx/follower_views/*.png: {SECTION_VIEWS} species per section (pinned in layout.link, banks $40-$44).",
             "; Every section always exists (rgblink refuses a pinned section that does not exist).", ""]
    for i in range(-(-len(order) // SECTION_VIEWS)):
        lines += [f'SECTION "Follower Views {i + 1}", ROMX', ""]
        for n, lb in order[i * SECTION_VIEWS:(i + 1) * SECTION_VIEWS]:
            lines.append(f'{lb}Views: INCBIN "gfx/follower_views/{n}.2bpp"')
        lines.append("")
    (ROOT / "gfx/follower_views.asm").write_text("\n".join(lines).rstrip("\n") + "\n")
    lines = ["; Per-species follower views (front, back, side: 3 x 128 bytes), in Pokédex order.",
             "; Generated by tools/gx/follower_views.py.",
             "FollowerViewPointers:", "\ttable_width 3"]
    for n, lb in order:
        lines += [f"\tdb BANK({lb}Views)", f"\tdw {lb}Views"]
    lines.append("\tassert_table_length NUM_POKEMON")
    (ROOT / "data/pokemon/follower_view_pointers.asm").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------ review sheet

def palette_colors(name):
    """The species' 4 battle-palette colors (white, light, dark, black), from data/pokemon/mon_colors.asm:
    what the icons had before B6.9 (gen_follower_palettes.py compares with them)."""
    ids = [l.split()[1] for l in (ROOT / "constants/pokemon_constants.asm").read_text().splitlines()
           if l.strip().startswith("const ") and "; $" in l and l.split()[1] != "NO_MON"]
    rows = [[int(v) * 8 for v in m.replace(" ", "").split(",")]
            for m in re.findall(r"^\s*RGB ([\d, ]+);", (ROOT / "data/pokemon/mon_colors.asm").read_text(), re.M)]
    norm = lambda s: re.sub(r"[\W_]", "", s.upper())
    p = rows[[norm(i) for i in ids].index(norm(name))]
    return {255: None, 170: tuple(p[0:3]), 85: tuple(p[3:6]), 0: (0, 0, 0)}


def draw_grid(sheet, grid, colors, x0, y0, scale=4):
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            if colors[v]:
                sheet.paste(colors[v], (x0 + x * scale, y0 + y * scale, x0 + (x + 1) * scale, y0 + (y + 1) * scale))


def source_picture(path, k):
    """Frame k of the source in its real colours (x2 on a 64x64 pane; the 64x64 frames x1)."""
    im = Image.open(path)
    side = im.size[1]
    pal = im.getpalette()
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    for y in range(side):
        for x in range(side):
            i = im.getpixel((side * k + x, y))
            if i:
                out.putpixel((x, y), tuple(pal[3 * i:3 * i + 3]) + (255,))
    return out.resize((64, 64), Image.NEAREST) if side == 32 else out


def make_sheet(upstream, names, path, per_row=2):
    """Per species: the source down / left / up (x2, real colours), then front 1 and 2, side 1
    and 2, back 1 and 2 (x4, the table's colours) on the grass colour."""
    pane = 64 + 6
    cell_w, cell_h = 3 * pane + 7 * (64 + 4) + 24, 64 + 16
    rows = (len(names) + per_row - 1) // per_row
    sheet = Image.new("RGB", (cell_w * per_row, cell_h * rows), GRASS)
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        cx, cy = (i % per_row) * cell_w, (i // per_row) * cell_h
        colors = table_colors(name)
        colors[255] = None
        src = Path(upstream) / "graphics/pokemon" / name / "overworld.png"
        for p, k in enumerate((0, 4, 2)):
            pic = source_picture(src, k)
            sheet.paste(pic.convert("RGB"), (cx + 4 + p * pane, cy + 4), pic.split()[3])
        views = read_png_views(OUT / f"{name}.png")
        x = cx + 4 + 3 * pane + 8
        for v in ("front", "side", "back"):
            for g in views[v]:
                draw_grid(sheet, g, colors, x, cy + 4)
                x += 68
        draw_grid(sheet, icon_frames(name)[0], colors, x + 8, cy + 4)  # for comparison: the party menu icon
        d.text((cx + 4, cy + 70), name + ("  [retouched: " + " ".join(v for v in VIEWS if name in RETOUCH[v]) + "]"
                                         if any(name in RETOUCH[v] for v in VIEWS) else ""), fill=(10, 30, 10))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print("sheet", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", default=os.environ.get("POKEEMERALD_EXPANSION"))
    ap.add_argument("--sheet")
    ap.add_argument("--dump", action="store_true", help="print the grids of the automatic views")
    ap.add_argument("--batch", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    names = args.names or (BATCHES[args.batch - 1] if args.batch else [])
    for name in names:
        assert name in ALL, f"{name} is not a species of the batches"
        grids = view_grids(args.upstream, name)
        if args.dump:
            for v in VIEWS:
                print(f'    "{name}": """\n' + "\n".join("        " + r for r in grid_to_text(grids[v][0]).splitlines()) + f'\n    """,  # {v}')
        write_png(name, grids)
        print("wrote", (OUT / f"{name}.png").relative_to(ROOT))
    write_asm()
    if args.sheet:
        if not args.upstream:
            sys.exit("--sheet needs --upstream")
        make_sheet(args.upstream, names, args.sheet)


if __name__ == "__main__":
    main()
