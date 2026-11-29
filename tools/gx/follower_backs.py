#!/usr/bin/env python3
"""Back views of the follower Pokémon (gfx/follower_backs/<name>.png), B6.8.

The follower shows its back when it walks up (docs/follower.md). A back view is a
16x16 picture in 2 frames stacked (16x32, 4 shades, like the party menu icons in
gfx/icons/mon/): frame 2 is frame 1 one pixel higher (the hop), so the top row
stays empty. It is drawn with the species' palette, like the icon.

Source: the back-facing frames (frames 2 and 3 of 6) of pokeemerald-expansion
`graphics/pokemon/<name>/overworld.png`, 32x32 per frame (Steelix: 64x64), 6 of them or more (Kadabra has 8; the extra ones come after the 6) (credits: docs/follower.md).
To stay consistent with the icon, the reduction learns from the icon which shade each
source colour has: the front frame is stretched onto the icon's bounding box, and the
mean source colour under each icon shade (light, dark, black) becomes that shade's
centroid; every pixel of the back frame then takes the nearest centroid. The back
sprite is scaled uniformly to the icon's box (nearest shade by area, a black pixel
wins from a third of its area so the outline survives), bottom centred like the icon.

A species listed in RETOUCH uses its hand-made grid instead (frame 1; the script
makes frame 2). The grids are the source of truth for those: edit, then run the
script. Shades: '.' white (transparent), '-' light, '+' dark, '#' black.

The script also writes the two files that put the views in the ROM:
- gfx/follower_backs.asm: the INCBINs, in 4 sections of at most 64 views (pinned in
  layout.link to banks $40-$41, the new half of the 2 MB ROM);
- data/pokemon/follower_back_pointers.asm: one entry per species (Pokédex order),
  its back view, or its icon when it has none.

Usage: follower_backs.py [--upstream DIR] [--sheet FILE] [name ...]
  --upstream  a pokeemerald-expansion checkout (graphics/pokemon/*/overworld.png);
              default: $POKEEMERALD_EXPANSION. Needed for the species without a grid.
  --sheet     a review sheet (back 1, back 2, front, icon, x4 on the grass colour)
  name ...    only these species (default: every species of BACKS)
"""
import argparse
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gfx/follower_backs"
SHADES = {".": 255, " ": 255, "-": 170, "+": 85, "#": 0}
LETTER = {255: ".", 170: "-", 85: "+", 0: "#"}
GRASS = (120, 200, 90)
SECTION_VIEWS = 64  # views per ROM section (8 KiB), see write_asm

# Batches (docs/follower.md): the species that have a back view. Every other species
# uses its icon (the pointer table says so).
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
BACKS = BATCH_1 + BATCH_2 + BATCH_3 + BATCH_4

# Hand-retouched species: frame 1 as a 16x16 grid (see above), the source of truth for them.
RETOUCH = {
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


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


# ------------------------------------------------------------------ sources

def source_frames(upstream, name):
    """The RGBA frames (32x32, 64x64 for Steelix) of the upstream sheet: 0-1 down (front), 2-3 up (back)."""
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


def learn_centroids(front, icon, sbox):
    """Mean source colour under each icon shade (170, 85, 0), the front frame being
    stretched onto the icon's bounding box."""
    ibox = bbox([[1 if v != 255 else 0 for v in row] for row in icon])
    sums = {s: [0.0, 0.0, 0.0, 0.0] for s in (170, 85, 0)}
    fx = (sbox[2] - sbox[0]) / (ibox[2] - ibox[0])
    fy = (sbox[3] - sbox[1]) / (ibox[3] - ibox[1])
    for y in range(ibox[1], ibox[3]):
        for x in range(ibox[0], ibox[2]):
            shade = icon[y][x]
            if shade == 255:
                continue
            px, area = footprint(front, sbox[0] + (x - ibox[0]) * fx, sbox[1] + (y - ibox[1]) * fy,
                                 sbox[0] + (x - ibox[0] + 1) * fx, sbox[1] + (y - ibox[1] + 1) * fy)
            for rgb, w in px:
                acc = sums[shade]
                acc[0] += rgb[0] * w
                acc[1] += rgb[1] * w
                acc[2] += rgb[2] * w
                acc[3] += w
    cents = {s: (a[0] / a[3], a[1] / a[3], a[2] / a[3]) for s, a in sums.items() if a[3] > 0}
    return cents, ibox


def nearest(cents, rgb, shades=(170, 85)):
    return min(shades, key=lambda s: sum((a - b) ** 2 for a, b in zip(cents[s], rgb)))


def reduce_frame(frame, sbox, cents, ibox):
    """16x16 rows of shades from a 32x32 frame whose content is in `sbox`: uniform
    scale into the icon's box, bottom centred on it. A pixel is opaque when the
    source covers half of it; inside, it takes the nearest of the light / dark
    centroids, or black when it is much darker than the dark one; the silhouette's
    edge is black (the outline every icon has)."""
    w, h = sbox[2] - sbox[0], sbox[3] - sbox[1]
    tw, th = 16, min(ibox[3] - ibox[1], 15)  # as high as the icon, up to the full width (the top row stays empty)
    f = min(tw / w, th / h)  # output pixels per source pixel
    ow, oh = max(1, round(w * f)), max(1, round(h * f))
    ox = (ibox[0] + ibox[2]) / 2 - ow / 2
    ox = max(0, min(16 - ow, round(ox)))
    oy = max(1, ibox[3] - oh)
    black_lum = 0.6 * lum(cents[85])
    grid = [[255] * 16 for _ in range(16)]
    for y in range(oh):
        for x in range(ow):
            px, area = footprint(frame, sbox[0] + x * w / ow, sbox[1] + y * h / oh,
                                 sbox[0] + (x + 1) * w / ow, sbox[1] + (y + 1) * h / oh)
            cover = sum(wt for _, wt in px)
            if area <= 0 or cover / area < 0.5:
                continue
            dark = sum(wt for rgb, wt in px if lum(rgb) <= black_lum) / cover
            mean = tuple(sum(rgb[i] * wt for rgb, wt in px) / cover for i in range(3))
            grid[oy + y][ox + x] = 0 if dark >= 0.5 else nearest(cents, mean)
    edge = [(x, y) for y in range(16) for x in range(16) if grid[y][x] != 255 and any(
        not (0 <= x + dx < 16 and 0 <= y + dy < 16) or grid[y + dy][x + dx] == 255
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for x, y in edge:
        grid[y][x] = 0
    return grid


def with_defaults(cents):
    """An icon without a light or a dark shade: grays instead."""
    pool = {170: (200, 200, 200), 85: (110, 110, 110), 0: (20, 20, 20)}
    pool.update(cents)
    return pool


# First frame of each direction in the 6-frame sheet (2 frames each; the left ones are
# mirrored for the right): the view the follower shows is any of these reduced the same way.
FRAME_DOWN, FRAME_UP, FRAME_LEFT = 0, 2, 4


def auto_view(upstream, name, first=FRAME_UP):
    """16x16 shades of frame `first` of the sheet (FRAME_*, + 1 for the second frame), reduced
    with the colours learned from the icon (the front frame): the shades match the icon's
    and the species' palette (data/pokemon/follower_palettes.asm) whatever the direction."""
    frames = source_frames(upstream, name)
    icon = icon_frame(name)
    fbox = bbox(alpha_of(frames[FRAME_DOWN]))
    cents, ibox = learn_centroids(frames[FRAME_DOWN], icon, fbox)
    cents = with_defaults(cents)
    return reduce_frame(frames[first], bbox(alpha_of(frames[first])), cents, ibox), frames


def auto_back(upstream, name):
    return auto_view(upstream, name, FRAME_UP)


# ------------------------------------------------------------------ files

def grid_from_text(text):
    rows = [r.strip() for r in text.strip().splitlines()]
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), rows
    return [[SHADES[ch] for ch in row] for row in rows]


def grid_to_text(grid):
    return "\n".join("".join(LETTER[v] for v in row) for row in grid)


def write_png(name, grid):
    assert all(v == 255 for v in grid[0]), f"{name}: the top row must stay empty (frame 2 hop)"
    img = Image.new("L", (16, 32), 255)
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            img.putpixel((x, y), v)
            if y:
                img.putpixel((x, 16 + y - 1), v)  # frame 2: one pixel up
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{name}.png")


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
    have = [(n, lb) for n, lb in order if (OUT / f"{n}.png").exists()]
    lines = ["; Back views of the follower Pokémon (16x16, 2 frames, 128 bytes each), see",
             "; docs/follower.md. Generated by tools/gx/follower_backs.py from",
             "; gfx/follower_backs/*.png: 64 views per section (pinned in layout.link, banks $40-$41).",
             "; The 4 sections always exist (193 species at most), empty ones included.", ""]
    for i in range(-(-len(order) // SECTION_VIEWS)):
        lines += [f'SECTION "Follower Backs {i + 1}", ROMX', ""]
        for n, lb in have[i * SECTION_VIEWS:(i + 1) * SECTION_VIEWS]:
            lines.append(f'{lb}Back: INCBIN "gfx/follower_backs/{n}.2bpp"')
        lines.append("")
    (ROOT / "gfx/follower_backs.asm").write_text("\n".join(lines).rstrip("\n") + "\n")
    names = {n for n, _ in have}
    lines = ["; Per-species follower back view, in Pokédex order: the view when it has one,",
             "; else the party menu icon (a species without a back view shows its icon going up).",
             "; Generated by tools/gx/follower_backs.py.",
             "FollowerBackPointers:", "\ttable_width 3"]
    for n, lb in order:
        sym = f"{lb}Back" if n in names else f"{lb}Icon"
        lines += [f"\tdb BANK({sym})", f"\tdw {sym}"]
    lines.append("\tassert_table_length NUM_POKEMON")
    (ROOT / "data/pokemon/follower_back_pointers.asm").write_text("\n".join(lines) + "\n")


# ------------------------------------------------------------------ review sheet

def palette_colors(name):
    """The species' 4 colors (white, light, dark, black), as the party menu draws them."""
    txt = (ROOT / "data/pokemon/palettes.asm").read_text()
    pals = re.findall(r"^\s*db (PAL_\w+)", txt.split("ELSE")[0], re.M)
    rgb = {m[1]: [int(v) * 8 for v in m[0].replace(" ", "").split(",")]
           for m in re.findall(r"RGB ([\d, ]+) ; (PAL_\w+)",
                               (ROOT / "data/sgb/sgb_palettes.asm").read_text())}
    d = [n for n, _ in dex_order()].index(name) + 1
    p = rgb[pals[d]]
    return {255: None, 170: tuple(p[3:6]), 85: tuple(p[6:9]), 0: (0, 0, 0)}


def draw_grid(sheet, grid, colors, x0, y0, scale=4):
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            if colors[v]:
                sheet.paste(colors[v], (x0 + x * scale, y0 + y * scale, x0 + (x + 1) * scale, y0 + (y + 1) * scale))


def read_png_frames(path):
    img = Image.open(path).convert("L")
    return ([[img.getpixel((x, y)) for x in range(16)] for y in range(16)],
            [[img.getpixel((x, 16 + y)) for x in range(16)] for y in range(16)])


def front_reduced(upstream, name):
    frames = source_frames(upstream, name)
    icon = icon_frame(name)
    fbox = bbox(alpha_of(frames[0]))
    cents, ibox = learn_centroids(frames[0], icon, fbox)
    cents = with_defaults(cents)
    return reduce_frame(frames[0], fbox, cents, ibox), frames


def make_sheet(upstream, names, path, per_row=2):
    """Per species: the source back frame (real colors, x2), back 1, back 2, the source
    front reduced the same way, the icon: x4 on the grass colour."""
    cell_w, cell_h = 5 * 72 + 16, 72 + 14
    rows = (len(names) + per_row - 1) // per_row
    sheet = Image.new("RGB", (cell_w * per_row, cell_h * rows), GRASS)
    for i, name in enumerate(names):
        cx, cy = (i % per_row) * cell_w, (i // per_row) * cell_h
        colors = palette_colors(name)
        b1, b2 = read_png_frames(OUT / f"{name}.png")
        frames = source_frames(upstream, name)
        back = frames[2]
        sheet.paste(back.resize((64, 64), Image.NEAREST).convert("RGB"), (cx + 4, cy + 4),
                    back.resize((64, 64), Image.NEAREST).split()[3])
        draw_grid(sheet, b1, colors, cx + 72 + 4, cy + 4)
        draw_grid(sheet, b2, colors, cx + 144 + 4, cy + 4)
        draw_grid(sheet, front_reduced(upstream, name)[0], colors, cx + 216 + 4, cy + 4)
        draw_grid(sheet, icon_frame(name), colors, cx + 288 + 4, cy + 4)
        ImageDraw.Draw(sheet).text((cx + 4, cy + 71), name, fill=(20, 40, 20))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print("sheet", path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", default=os.environ.get("POKEEMERALD_EXPANSION"))
    ap.add_argument("--sheet")
    ap.add_argument("--dump", action="store_true", help="print the grids of the automatic views")
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    names = args.names or BACKS
    for name in names:
        assert name in BACKS, f"{name} is not in BACKS"
        if name in RETOUCH:
            grid = grid_from_text(RETOUCH[name])
        else:
            if not args.upstream:
                sys.exit(f"{name}: no grid, needs --upstream (a pokeemerald-expansion checkout)")
            grid, _ = auto_back(args.upstream, name)
        if args.dump:
            print(f'    "{name}": """\n' + "\n".join("        " + r for r in grid_to_text(grid).splitlines()) + '\n    """,')
        write_png(name, grid)
        print("wrote", (OUT / f"{name}.png").relative_to(ROOT))
    write_asm()
    if args.sheet:
        if not args.upstream:
            sys.exit("--sheet needs --upstream")
        make_sheet(args.upstream, names, args.sheet)


if __name__ == "__main__":
    main()
