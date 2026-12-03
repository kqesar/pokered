#!/usr/bin/env python3
"""Generate data/pokemon/follower_palettes.asm: the colours of the follower Pokémon and
of the party menu icons, per species (B6.9), see docs/follower.md.

Why: an icon is 4 shades (white = transparent, light, dark, black) that take colours 1-2
of the species' battle palette (PAL_*). But which shade an icon gives to which body part
varies (the Bulbasaur icon's body is the *dark* shade, which PAL_BULBASAUR makes red),
so the battle palette is wrong for the icon. This table holds, per species, the two
colours the icon's light and dark shades must have, in the normal and the shiny version.
Colour 0 (transparent) and colour 3 (black, the outline) keep the PAL_* ones.

Source: the front frame of the overworld sprite of pokeemerald-expansion
(graphics/pokemon/<name>/overworld.png, with overworld_normal.pal and overworld_shiny.pal;
same upstream as follower_views.py, see docs/follower.md). Like follower_views.py, the
front frame is stretched onto the icon's bounding box and each icon shade collects the
source pixels under it. The shade's colour is the mean of the dominant colour family there
(the palette entries within DIST of the heaviest one), so that a few pixels of another
colour (an eye, a belly) do not muddy it; the shiny colour is the mean of the same pixels
in the shiny palette. Both are quantised to 15 bits. OVERRIDES holds the hand fixes.

The table is indexed by the internal species index (1 .. NUM_POKEMON_INDEXES): the code that
reads it (bank $2C, whatever wram bank is mapped) has [wFollowerTilesSpecies] and no
Pokédex conversion. The indexes that are no species (fossils, ghost) hold the PAL_MEWMON
colours, which is what DeterminePaletteID gives them.

Usage: gen_follower_palettes.py [--upstream DIR] [--sheet FILE] [--shiny-sheet FILE] [--night-sheet FILE]
  --upstream  a pokeemerald-expansion checkout with graphics/pokemon/*/overworld*.png/.pal;
              default: $POKEEMERALD_EXPANSION
"""
import argparse
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import follower_views as fb  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/pokemon/follower_palettes.asm"
DIST = 70  # RGB distance under which a palette entry belongs to the dominant colour family
OUTLINE_LUM = 55  # palette entries darker than this are the sprite's outline: ignored unless nothing else
TWO_TONE = 40  # light and dark closer than this (one colour family): the dark one is shaded
MIN_LUM = 75  # a body colour darker than this is brightened (it would vanish against the black outline)
COVER_DIST = 110  # a source colour farther than this from both table colours is "lost" (see coverage)
LIGHT, DARK = 170, 85
SHINY_GAP = 7  # a shiny pair closer than this to the normal one (sum of |dRGB| over both shades, 0-31 units) is "not visibly shiny"

# Hand fixes, where the automatic colours are wrong (the icon and the source sprite are not
# aligned well enough: a colour from the wrong body part, a body colour that is the grass
# colour or a near-black). name -> {"light": c, "dark": c}; c is a palette index of the
# source sprite (overworld_normal.pal; the shiny colour follows from overworld_shiny.pal) or
# an (r, g, b) in 0-255 (its shiny colour = the shiny shift of the nearest source colour).
# The comment says which part of the icon each shade is.
OVERRIDES = {
    "bulbasaur": {"light": 4, "dark": 6},    # light: the bulb (it was the red of the eyes)
    "caterpie": {"light": 5, "dark": 4},     # the red of the stripes was the light shade
    "magikarp": {"light": 10, "dark": 11},
    "cubone": {"dark": 6},                   # light: the skull, dark: the brown body
    "scyther": {"light": 10, "dark": 4},     # the light green was the grass colour
    "blastoise": {"light": 14, "dark": (88, 120, 208)},  # light: the shell
    "mr_mime": {"light": 6, "dark": 13},
    "parasect": {"light": 7, "dark": 2},     # light: the orange body, dark: the mushroom
    "umbreon": {"light": 6, "dark": (80, 88, 128)},     # light: the rings
    "slowking": {"light": (248, 208, 208), "dark": 7},
    "krabby": {"light": 3, "dark": 4},
    "snorlax": {"light": 5, "dark": 3},      # light: the belly and face
    "bagon": {"light": 2, "dark": 10},
    "goldeen": {"light": 2, "dark": 6},
    "rhyperior": {"light": 5, "dark": 8},
    "gloom": {"light": 5, "dark": 10},       # light: the flower
    "vileplume": {"light": 10, "dark": 2},   # dark: the flower
    "dratini": {"light": 2, "dark": 8},
    "smoochum": {"light": 6, "dark": 4},     # dark: the hair
    "butterfree": {"light": 4, "dark": 12},  # light: the wings
}


# Hand fixes of the shiny colours, for the species whose shiny pair the automatic rule
# (distinct_shiny) leaves ugly. name -> {"light": c, "dark": c}; c is an index of the
# source sprite's overworld_shiny.pal or an (r, g, b) in 0-255. The comment says what the
# real shiny looks like.
SHINY_OVERRIDES = {
    # The species below kept a pair too close to the normal one at 1x: both shades are set by hand,
    # from the colours of GX's own battle shiny (ShinyPalettes), lightened to read on the small icon.
    "mewtwo": {"light": (192, 232, 176), "dark": (104, 176, 56)},    # battle: grey-green body, olive; the tail is green
    "flareon": {"light": (192, 96, 24), "dark": (240, 168, 64)},     # burnt orange
    "jolteon": {"light": (168, 240, 72), "dark": (96, 176, 32)},     # lime
    "primeape": {"light": (200, 152, 64), "dark": (136, 136, 56)},   # battle: golden brown, olive
    "magnemite": {"light": (224, 200, 112), "dark": (168, 136, 56)}, # dull gold
    "seel": {"light": (255, 220, 232), "dark": (208, 120, 152)},     # pale pink, rose
    "glaceon": {"light": (208, 168, 240), "dark": (120, 80, 168)},   # battle: lavender, purple
    "clefable": {"light": (240, 152, 232), "dark": (64, 160, 56)},   # battle: magenta pink, green
    "happiny": {"light": (232, 200, 248), "dark": (168, 96, 192)},   # battle: lilac
    "leafeon": {"light": (224, 240, 176), "dark": (64, 184, 120)},   # pale lime fur, teal leaves
    "paras": {"dark": (240, 176, 32)},        # the sampled shiny is a slightly redder orange; Crystal's shiny Paras is gold
    "charmander": {"dark": (248, 200, 48)},   # Crystal's shiny Charmander: yellow-orange (the sampled orange barely moves)
    "blissey": {"dark": (208, 112, 224)},     # the automatic pick was a flat grey; the shiny Chansey of Crystal is magenta-purple
}


def read_pal(path):
    lines = Path(path).read_text().splitlines()[3:]
    return [tuple(int(v) for v in ln.split()[:3]) for ln in lines if ln.strip()]


def to5(c):
    return tuple(min(31, round(v * 31 / 255)) for v in c)


def from5(c):
    return tuple(round(v * 255 / 31) for v in c)


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def front_indexes(upstream, name):
    """The front frame (down, frame 1) of the overworld sheet as an index image + its box."""
    path = Path(upstream) / "graphics/pokemon" / name / "overworld.png"
    im = Image.open(path)
    side = im.size[1]
    frame = im.crop((0, 0, side, side))
    rows = [[frame.getpixel((x, y)) for x in range(side)] for y in range(side)]
    box = fb.bbox([[1 if v else 0 for v in r] for r in rows])
    return rows, box


def collect(rows, sbox, icon):
    """{shade: {palette index: weight}} under the icon's light / dark shade."""
    ibox = fb.bbox([[1 if v != 255 else 0 for v in row] for row in icon])
    fx = (sbox[2] - sbox[0]) / (ibox[2] - ibox[0])
    fy = (sbox[3] - sbox[1]) / (ibox[3] - ibox[1])
    side = len(rows)
    hist = {LIGHT: {}, DARK: {}}
    for y in range(ibox[1], ibox[3]):
        for x in range(ibox[0], ibox[2]):
            shade = icon[y][x]
            if shade not in hist:
                continue
            x0, x1 = sbox[0] + (x - ibox[0]) * fx, sbox[0] + (x - ibox[0] + 1) * fx
            y0, y1 = sbox[1] + (y - ibox[1]) * fy, sbox[1] + (y - ibox[1] + 1) * fy
            for sy in range(max(0, int(y0)), min(side, int(y1) + 1)):
                for sx in range(max(0, int(x0)), min(side, int(x1) + 1)):
                    w = (min(x1, sx + 1) - max(x0, sx)) * (min(y1, sy + 1) - max(y0, sy))
                    idx = rows[sy][sx]
                    if w > 0 and idx:
                        hist[shade][idx] = hist[shade].get(idx, 0) + w
    return hist


def family_mean(hist, normal, shiny):
    """(normal colour, shiny colour) of a shade: mean over the palette entries within DIST
    of the heaviest one, weighted. None when the shade has no source pixel."""
    if not hist:
        return None
    bright = {i: w for i, w in hist.items() if fb.lum(normal[i]) >= OUTLINE_LUM}
    hist = bright or hist
    top = max(hist, key=hist.get)
    keep = {i: w for i, w in hist.items() if dist(normal[i], normal[top]) <= DIST}
    tot = sum(keep.values())
    mean = lambda pal: tuple(sum(pal[i][k] * w for i, w in keep.items()) / tot for k in range(3))
    return brighten(mean(normal)), brighten(mean(shiny))


def brighten(c):
    """Scale a colour up (same hue) until its luminance is MIN_LUM."""
    lm = fb.lum(c)
    if lm >= MIN_LUM:
        return c
    k = MIN_LUM / max(lm, 1)
    return tuple(min(255.0, v * k) for v in c)


def species_colors(upstream, name):
    """{"light": (rgb, shiny rgb), "dark": ...} in 0-255, from the source."""
    rows, sbox = front_indexes(upstream, name)
    base = Path(upstream) / "graphics/pokemon" / name
    normal, shiny = read_pal(base / "overworld_normal.pal"), read_pal(base / "overworld_shiny.pal")
    hist = collect(rows, sbox, fb.icon_frame(name))
    out = {}
    for key, shade in (("light", LIGHT), ("dark", DARK)):
        out[key] = family_mean(hist[shade], normal, shiny)
    # a shade the icon does not use: take the other one's colour darkened / lightened
    if out["light"] is None and out["dark"] is None:
        raise SystemExit(f"{name}: no light or dark shade in the icon")
    for key, other, k in (("light", "dark", 1.25), ("dark", "light", 0.75)):
        if out[key] is None:
            out[key] = tuple(tuple(min(255, v * k) for v in c) for c in out[other])
    return out


def two_tone(cols):
    """Both shades of the same colour: the sprite would be flat, so shade the dark one."""
    (ln, ls), (dn, ds) = cols["light"], cols["dark"]
    if dist(ln, dn) >= TWO_TONE:
        return cols
    shade = lambda c, k: brighten(tuple(min(255.0, v * k) for v in c))
    return {"light": (shade(ln, 1.06), shade(ls, 1.06)), "dark": (shade(dn, 0.74), shade(ds, 0.74))}


def pick(spec, normal, shiny):
    """(normal rgb, shiny rgb) of an override: a palette index, or an rgb."""
    if isinstance(spec, int):
        return brighten(normal[spec]), brighten(shiny[spec])
    i = min(range(1, len(normal)), key=lambda k: dist(normal[k], spec))
    return spec, tuple(max(0, min(255, c + (sh - n))) for c, n, sh in zip(spec, normal[i], shiny[i]))


def shiny_gap(cols):
    """How far the shiny pair is from the normal one: sum of |dRGB| over both shades, in 0-31 units."""
    return sum(abs(a - b) for key in ("light", "dark") for a, b in zip(to5(cols[key][0]), to5(cols[key][1])))


def distinct_shiny(normal, shiny, cols):
    """The pair sampled under the icon's shades often misses what changes in the shiny: the
    body stays, the tail or the gloves change (Mewtwo), or the dark shade collapses to the
    outline. When the shiny pair is within SHINY_GAP of the normal one, the shiny dark shade
    becomes the shiny colour of the palette entry that changes most (outline entries and
    near-blacks excluded), so the follower is visibly shiny; the normal colours are untouched."""
    if shiny_gap(cols) >= SHINY_GAP:
        return cols
    seen = [i for i in range(1, len(normal)) if max(fb.lum(normal[i]), fb.lum(shiny[i])) >= OUTLINE_LUM]
    if not seen:
        return cols
    top = max(seen, key=lambda i: dist(normal[i], shiny[i]))
    better = {**cols, "dark": (cols["dark"][0], brighten(shiny[top]))}
    return better if shiny_gap(better) > shiny_gap(cols) else cols


def apply_overrides(upstream, name, cols):
    base = Path(upstream) / "graphics/pokemon" / name
    normal, shiny = read_pal(base / "overworld_normal.pal"), read_pal(base / "overworld_shiny.pal")
    cols = dict(cols)
    for key, spec in OVERRIDES.get(name, {}).items():
        cols[key] = pick(spec, normal, shiny)
    cols = distinct_shiny(normal, shiny, two_tone(cols))
    for key, spec in SHINY_OVERRIDES.get(name, {}).items():
        cols[key] = (cols[key][0], brighten(shiny[spec]) if isinstance(spec, int) else spec)
    return cols


def internal_indexes():
    """[(internal index, const name)] of the species, from constants/pokemon_constants.asm."""
    consts = re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]+)", (ROOT / "constants/pokemon_constants.asm").read_text(), re.M)
    return [(int(h, 16), n) for n, h in consts]


def mewmon():
    m = re.search(r"RGB ([\d, ]+) ; PAL_MEWMON\b", (ROOT / "data/sgb/sgb_palettes.asm").read_text())
    v = [int(x) for x in m[1].replace(" ", "").split(",")]
    return tuple(v[3:6]), tuple(v[6:9])


def build(upstream):
    """{internal index: (name or None, (light, dark, shiny light, shiny dark) in 0-31)}."""
    names = {n.upper(): n for n, _ in fb.dex_order()}
    fallback = mewmon()
    table = {}
    for idx, const in internal_indexes():
        if const in names:
            name = names[const]
            cols = apply_overrides(upstream, name, species_colors(upstream, name))
            vals = (to5(cols["light"][0]), to5(cols["dark"][0]), to5(cols["light"][1]), to5(cols["dark"][1]))
            table[idx] = (name, vals)
        else:
            table[idx] = (None, (fallback[0], fallback[1], fallback[0], fallback[1]))
    return table


def coverage(upstream, name, vals):
    """Share of the sprite (outline and near-black excluded) that is farther than COVER_DIST
    from both table colours, over the 6 frames of the sheet (down, up, left, 2 each): the
    colours the follower would lose in any direction. The next step (all directions from
    the upstream art) maps each frame's pixels onto these two colours + black."""
    pal = [from5(vals[0]), from5(vals[1])]
    far = tot = 0
    for frame in fb.source_frames(upstream, name):
        for y in range(frame.size[1]):
            for x in range(frame.size[0]):
                r, g, b, a = frame.getpixel((x, y))
                if a < 128 or fb.lum((r, g, b)) < OUTLINE_LUM:
                    continue
                tot += 1
                far += min(dist((r, g, b), c) for c in pal) > COVER_DIST
    return far / tot if tot else 0.0


def write_asm(table):
    n = max(table)
    lines = ["; Generated by tools/gx/gen_follower_palettes.py - do not edit by hand.",
             "; Colours of the follower Pokémon and of the party menu icons (light, dark shade;",
             "; then the same two for a shiny), by internal species index, see docs/follower.md.",
             "FollowerPalettes:", "\ttable_width 2 * 4"]
    for i in range(1, n + 1):
        name, v = table[i]
        lines.append("\tRGB " + ", ".join(f"{c[0]:2d}, {c[1]:2d}, {c[2]:2d}" for c in v)
                     + f" ; ${i:02X} {name.upper() if name else '(no species)'}")
    lines.append("\tassert_table_length NUM_POKEMON_INDEXES")
    OUT.write_text("\n".join(lines) + "\n")


def read_table():
    """The generated table as {internal index: (light, dark, shiny light, shiny dark)} in 0-31."""
    out = {}
    for i, m in enumerate(re.findall(r"^\tRGB ([\d, ]+) ;", OUT.read_text(), re.M), 1):
        v = [int(x) for x in m.replace(" ", "").split(",")]
        out[i] = tuple(tuple(v[3 * k:3 * k + 3]) for k in range(4))
    return out


# ------------------------------------------------------------------ review sheets

def old_colors(name):
    c = fb.palette_colors(name)
    return {255: None, LIGHT: c[LIGHT], DARK: c[DARK], 0: (0, 0, 0)}


def new_colors(vals, shiny=False):
    k = 2 if shiny else 0
    return {255: None, LIGHT: from5(vals[k]), DARK: from5(vals[k + 1]), 0: (0, 0, 0)}


def night(c):
    """A rough night filter, for the review only (the real one is in docs/day-night.md)."""
    if c is None:
        return None
    return tuple(int(v * f) for v, f in zip(c, (0.55, 0.62, 0.95)))


def reference(upstream, name, shiny=False):
    """The source front frame in its real colours (or its shiny ones), 64x64."""
    path = Path(upstream) / "graphics/pokemon" / name
    im = Image.open(path / "overworld.png")
    side = im.size[1]
    pal = read_pal(path / ("overworld_shiny.pal" if shiny else "overworld_normal.pal"))
    frame = im.crop((0, 0, side, side))
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    for y in range(side):
        for x in range(side):
            v = frame.getpixel((x, y))
            if v:
                out.putpixel((x, y), pal[v] + (255,))
    x0, y0, x1, y1 = fb.bbox([[1 if frame.getpixel((x, y)) else 0 for x in range(side)] for y in range(side)])
    k = max(1, 64 // max(x1 - x0, y1 - y0))  # integer scale that fits 64x64
    crop = out.crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST)
    res = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    res.paste(crop, ((64 - crop.size[0]) // 2, 64 - crop.size[1]))
    return res


def sheet(table, path, upstream, cols=3, shiny=False, only=None, tint=None):
    """Per species, x4 on the grass colour: the source sprite (real colours), then
    old icon, old back, new icon, new back; with `shiny`: the source sprite, the normal
    icon and back, the shiny source, shiny icon and back."""
    names = [(i, n) for i, (n, _) in sorted(table.items()) if n and (only is None or n in only)]
    pad, s = 6, 4
    unit = 16 * s
    npanes = 5
    cell_w, cell_h = 64 + npanes * (unit + pad) + 10, unit + 20
    rows = -(-len(names) // cols)
    tn = tint or (lambda c: c)
    img = Image.new("RGB", (cell_w * cols, cell_h * rows), tn(fb.GRASS))
    d = ImageDraw.Draw(img)
    for k, (i, name) in enumerate(names):
        cx, cy = (k % cols) * cell_w, (k // cols) * cell_h
        b1 = fb.read_png_views(fb.OUT / f"{name}.png")["back"][0]
        icon = fb.icon_frame(name)
        vals = table[i][1]
        ref = reference(upstream, name, False)
        if tint:
            px = ref.load()
            for y in range(64):
                for x in range(64):
                    r, g, b, a = px[x, y]
                    if a:
                        px[x, y] = tn((r, g, b)) + (255,)
        img.paste(ref.convert("RGB"), (cx + 4, cy + 2), ref.split()[3])
        if not shiny:
            panes = [(icon, old_colors(name)), (b1, old_colors(name)), (icon, new_colors(vals)), (b1, new_colors(vals))]
        else:
            panes = [(icon, new_colors(vals)), (b1, new_colors(vals)), (icon, new_colors(vals, True)), (b1, new_colors(vals, True))]
        for p, (grid, col) in enumerate(panes):
            col = {k2: tn(v) if v else v for k2, v in col.items()}
            fb.draw_grid(img, grid, col, cx + 4 + 64 + pad + p * (unit + pad) + (pad if p >= 2 else 0), cy + 2, s)
        d.text((cx + 4, cy + unit + 5), f"{i:02X} {name}", fill=(10, 30, 10))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    print("sheet", path, img.size)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--upstream", default=os.environ.get("POKEEMERALD_EXPANSION"))
    ap.add_argument("--sheet")
    ap.add_argument("--shiny-sheet")
    ap.add_argument("--night-sheet")
    ap.add_argument("--night-shiny-sheet")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--coverage", action="store_true", help="list the species whose table colours miss much of the 6 frames")
    ap.add_argument("--only", help="comma-separated species for the sheets (default: all)")
    args = ap.parse_args()
    if not args.upstream:
        sys.exit("needs --upstream (a pokeemerald-expansion checkout) or $POKEEMERALD_EXPANSION")
    table = build(args.upstream)
    only = set(args.only.split(",")) if args.only else None
    if not args.no_write:
        write_asm(table)
        print("wrote", OUT.relative_to(ROOT))
    if args.coverage:
        rep = sorted(((coverage(args.upstream, n, v), n) for n, v in table.values() if n), reverse=True)
        print("share of the opaque, non-outline pixels (6 frames) far from both colours:")
        for share, n in rep[:25]:
            print(f"  {n:14s} {share:5.0%}")
    if args.sheet:
        sheet(table, args.sheet, args.upstream, only=only)
    if args.shiny_sheet:
        sheet(table, args.shiny_sheet, args.upstream, shiny=True, only=only)
    if args.night_sheet:
        sheet(table, args.night_sheet, args.upstream, tint=night, only=only)
    if args.night_shiny_sheet:
        sheet(table, args.night_shiny_sheet, args.upstream, shiny=True, tint=night, only=only)


if __name__ == "__main__":
    main()
