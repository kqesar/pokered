#!/usr/bin/env python3
"""Mega Evolution forms (batch 4, docs/mega-evolution.md): sprites and data.

Input: one folder per form in <src> (downloaded, untrusted: run with python -I):
  - pokeemerald-expansion graphics/pokemon/<species>/<form>/: anim_front.png or
    front.png (64x64 frames, 16 colors), back.png, normal.pal, shiny.pal
  - PokeAPI pokemon/<species>-<form> JSON saved as pokeapi.json

Writes:
  - gfx/pokemon/gsfront/mega_<form>.png, gfx/pokemon/gsback/mega_<form>b.png (4 shades,
    converted like the GX Gen 3 sprites: tools/gx/convert_sprites.py)
  - data/pokemon/mega_forms.asm: stats, types, pics and colors of each form
  - constants/mega_constants.asm: MEGA_* form IDs
  - gfx/pics_mega.asm: the pics, front and back of a form in the same bank

Each GBA palette index is mapped to a Game Boy shade from the normal palette:
the darkest colors become the black outline and near-white highlights white. The
others go to the light or dark shade: the base species' color they are closest to
(its GSC-style palette gives each shade a role: Salamence's blue body is the light
color, its red wings the dark one), or, for OWN_COLORS forms, around the largest
luminance gap. OVERRIDES fixes single indexes where that looks wrong.

Colors: a Mega keeps its species' color scheme, so a form uses the GX colors of
its base species (data/pokemon/mon_colors.asm),
except the forms in OWN_COLORS (Mega Charizard X is black and blue): the
pixel-weighted averages of their light and dark indexes, normal and shiny.

Usage: gen_megas.py <src dir>
       gen_megas.py --colors-only   (only the colour lines of mega_forms.asm, from mon_colors.asm)
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_sprites as cs  # noqa: E402  (same folder)

ROOT = Path(__file__).resolve().parents[2]

# form folder -> (base species constant, item constant, GX name suffix)
FORMS = [
    ("venusaur_mega",    "VENUSAUR",   "VENUSAURITE"),
    ("charizard_mega_x", "CHARIZARD",  "CHARIZITE_X"),
    ("charizard_mega_y", "CHARIZARD",  "CHARIZITE_Y"),
    ("blastoise_mega",   "BLASTOISE",  "BLASTOISITE"),
    ("beedrill_mega",    "BEEDRILL",   "BEEDRILLITE"),
    ("pidgeot_mega",     "PIDGEOT",    "PIDGEOTITE"),
    ("alakazam_mega",    "ALAKAZAM",   "ALAKAZITE"),
    ("slowbro_mega",     "SLOWBRO",    "SLOWBRONITE"),
    ("gengar_mega",      "GENGAR",     "GENGARITE"),
    ("kangaskhan_mega",  "KANGASKHAN", "KANGASKHITE"),
    ("pinsir_mega",      "PINSIR",     "PINSIRITE"),
    ("gyarados_mega",    "GYARADOS",   "GYARADOSITE"),
    ("aerodactyl_mega",  "AERODACTYL", "AERODACTITE"),
    ("mewtwo_mega_x",    "MEWTWO",     "MEWTWONITE_X"),
    ("mewtwo_mega_y",    "MEWTWO",     "MEWTWONITE_Y"),
    ("steelix_mega",     "STEELIX",    "STEELIXITE"),
    ("scizor_mega",      "SCIZOR",     "SCIZORITE"),
    ("tyranitar_mega",   "TYRANITAR",  "TYRANITARITE"),
    ("aggron_mega",      "AGGRON",     "AGGRONITE"),
    ("salamence_mega",   "SALAMENCE",  "SALAMENCITE"),
]

TYPES = {"normal": "NORMAL", "fire": "FIRE", "water": "WATER", "grass": "GRASS",
         "electric": "ELECTRIC", "ice": "ICE", "fighting": "FIGHTING", "poison": "POISON",
         "ground": "GROUND", "flying": "FLYING", "psychic": "PSYCHIC_TYPE", "bug": "BUG",
         "rock": "ROCK", "ghost": "GHOST", "dragon": "DRAGON", "dark": "DARK", "steel": "STEEL"}

# form -> {palette index: shade} replacing the automatic mapping for those indexes
OVERRIDES = {
    # cream body and yellow feathers: white, as the base GSC Pidgeot's body (its light
    # color is the red of the crest)
    "pidgeot_mega": {5: 0, 11: 0},
}

# forms whose colors differ from their base species
OWN_COLORS = {"charizard_mega_x"}


def base_colors(species):
    """GX colors 1-2 of the base species: normal and shiny (data/pokemon/mon_colors.asm, by internal id)."""
    ids = [l.split()[1] for l in (ROOT / "constants/pokemon_constants.asm").read_text().splitlines()
           if l.strip().startswith("const ") and "; $" in l and not l.split()[1] == "NO_MON"]
    rows = [[int(x) for x in m.replace(" ", "").split(",")] for m in
            re.findall(r"^\s*RGB ([\d, ]+);", (ROOT / "data/pokemon/mon_colors.asm").read_text(), re.M)]
    v = rows[ids.index(species)]
    return [v[0:3], v[3:6]], [v[6:9], v[9:12]]


def read_jasc(path):
    lines = path.read_text().split()
    n = int(lines[2])
    vals = [int(v) for v in lines[3:3 + 3 * n]]
    return [vals[3 * i:3 * i + 3] for i in range(n)]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def auto_mapping(pal, used, base=None):
    """{index: shade} for the used indexes (0 is transparent); base = the two GBC
    colors (0-31) the light and dark shades will show, if known."""
    idx = sorted(used, key=lambda i: lum(pal[i]))
    mapping = {}
    darkest = lum(pal[idx[0]])
    rest = []
    for i in idx:
        l = lum(pal[i])
        if l <= max(darkest + 12, 40):
            mapping[i] = 3
        elif l >= 232:
            mapping[i] = 0
        else:
            rest.append(i)
    if rest and base:
        light, dark = ([v * 8 for v in c] for c in base)
        for i in rest:
            c = pal[i]
            dl = sum((a - b) ** 2 for a, b in zip(c, light))
            dd = sum((a - b) ** 2 for a, b in zip(c, dark))
            mapping[i] = 1 if dl <= dd else 2
    elif rest:
        # light / dark: cut at the largest luminance gap
        ls = [lum(pal[i]) for i in rest]
        if len(rest) == 1:
            cut = 1 if ls[0] < 128 else 0
        else:
            gaps = [ls[k + 1] - ls[k] for k in range(len(ls) - 1)]
            cut = gaps.index(max(gaps)) + 1
        for k, i in enumerate(rest):
            mapping[i] = 2 if k < cut else 1
    return mapping


def weighted_color(pal, counts, indexes):
    tot = sum(counts.get(i, 0) for i in indexes)
    if not tot:
        return None
    return [round(sum(pal[i][c] * counts.get(i, 0) for i in indexes) / tot * 31 / 255) for c in range(3)]


def convert(src, form, species):
    d = src / form
    front_path = d / "anim_front.png" if (d / "anim_front.png").exists() else d / "front.png"
    front = Image.open(front_path).crop((0, 0, 64, 64))
    back = Image.open(d / "back.png").crop((0, 0, 64, 64))
    pal, shiny = read_jasc(d / "normal.pal"), read_jasc(d / "shiny.pal")
    counts = {}
    for img in (front, back):
        for p in img.get_flattened_data():
            if p:
                counts[p] = counts.get(p, 0) + 1
    base = None if form in OWN_COLORS else base_colors(species)[0]
    mapping = auto_mapping(pal, counts, base)
    mapping.update(OVERRIDES.get(form, {}))
    for i in range(16):
        mapping.setdefault(i, 0)
    light = [i for i, s in mapping.items() if s == 1]
    dark = [i for i, s in mapping.items() if s == 2]
    if form in OWN_COLORS:
        colors = [weighted_color(pal, counts, light) or [24, 24, 24], weighted_color(pal, counts, dark) or [12, 12, 12]]
        shiny_colors = [weighted_color(shiny, counts, light) or colors[0], weighted_color(shiny, counts, dark) or colors[1]]
    else:
        colors, shiny_colors = base_colors(species)
    name = "mega_" + form.replace("_mega", "")
    cs.GEN3[name] = (mapping, colors[0], colors[1])
    f = cs.gen3_to_gb(name, front, 56)
    b = cs.gen3_to_gb(name, back, 48, back=True)
    f.convert("L").save(ROOT / f"gfx/pokemon/gsfront/{name}.png")
    b.convert("L").save(ROOT / f"gfx/pokemon/gsback/{name}b.png")
    api = json.loads((d / "pokeapi.json").read_text())
    stats = {s["stat"]["name"]: s["base_stat"] for s in api["stats"]}
    types = [TYPES[t["type"]["name"]] for t in api["types"]]
    return name, stats, types, colors, shiny_colors, f.size[0]


def refresh_colors():
    """--colors-only (11.3): rewrite the colour lines of data/pokemon/mega_forms.asm from mon_colors.asm, by the rule
    of convert() (a form has its base species' colors, except OWN_COLORS). No sources needed: the pictures and
    stats stay, which is what a change of the species colors (data/pokemon/mon_colors.asm) asks for."""
    path = ROOT / "data/pokemon/mega_forms.asm"
    out, species, own, changed = [], None, False, []
    for line in path.read_text().splitlines():
        m = re.match(r"\t; MEGA_(\w+)", line)
        if m:
            own = m.group(1) in {f.replace("_mega", "").upper() for f in OWN_COLORS}
            species = None
        m = re.match(r"\tdw ([A-Z_0-9]+)$", line)
        if m and species is None:
            species = m.group(1)
        if species and not own and line.endswith("; colors"):
            col, shy = base_colors(species)
            new_c = f"\tRGB {col[0][0]:2}, {col[0][1]:2}, {col[0][2]:2}, {col[1][0]:2}, {col[1][1]:2}, {col[1][2]:2} ; colors"
            changed += [species] if new_c != line else []
            line = new_c
        elif species and not own and line.endswith("; shiny"):
            line = f"\tRGB {shy[0][0]:2}, {shy[0][1]:2}, {shy[0][2]:2}, {shy[1][0]:2}, {shy[1][1]:2}, {shy[1][2]:2} ; shiny"
        out.append(line)
    path.write_text("\n".join(out) + "\n")
    print("colours changed for:", ", ".join(changed) or "none")


def main():
    if sys.argv[1] == "--colors-only":
        return refresh_colors()
    src = Path(sys.argv[1])
    head = ["; Generated by tools/gx/gen_megas.py from PokeAPI (stats, types) and",
            "; pokeemerald-expansion (sprites, palettes): do not edit by hand. See",
            "; docs/mega-evolution.md.", ""]
    data = head[:-1] + ["; HP is the base species' (Mega Evolution never changes it).", "",
                        "MegaForms:", "\ttable_width MEGA_FORM_SIZE"]
    consts = head + ["; Mega Evolution forms (data/pokemon/mega_forms.asm)", "\tconst_def 1"]
    pics = head
    for k, (form, species, item) in enumerate(FORMS):
        name, st, ty, col, shy, size = convert(src, form, species)
        t1, t2 = ty[0], ty[-1]
        label = "".join(p.capitalize() for p in name.split("_"))
        consts.append(f"\tconst {name.upper():20} ; {k + 1}")
        data += [f"\t; {name.upper()}",
                 f"\tdw {species}",
                 f"\tdb {item}",
                 f"\tdb {st['attack']:3}, {st['defense']:3}, {st['speed']:3}, "
                 f"{st['special-attack']:3}, {st['special-defense']:3} ; atk def spd spa spd",
                 f"\tdb {t1}, {t2}",
                 f"\tdb BANK({label}PicFront)",
                 f"\tdw {label}PicFront, {label}PicBack",
                 f'\tINCBIN "gfx/pokemon/gsfront/{name}.pic", 0, 1 ; front pic dimensions',
                 f"\tRGB {col[0][0]:2}, {col[0][1]:2}, {col[0][2]:2}, {col[1][0]:2}, {col[1][1]:2}, {col[1][2]:2} ; colors",
                 f"\tRGB {shy[0][0]:2}, {shy[0][1]:2}, {shy[0][2]:2}, {shy[1][0]:2}, {shy[1][1]:2}, {shy[1][2]:2} ; shiny"]
        if k % 10 == 0:
            pics += ["", f'SECTION "Mega Pics {k // 10 + 1}", ROMX', ""]
        pics += [f'{label}PicFront:: INCBIN "gfx/pokemon/gsfront/{name}.pic"',
                 f'{label}PicBack::  INCBIN "gfx/pokemon/gsback/{name}b.pic"']
        print(f"{name:20} {size}px atk {st['attack']} def {st['defense']} spd {st['speed']} "
              f"spa {st['special-attack']} spd {st['special-defense']} {ty} {col} {shy}")
    data.append("\tassert_table_length NUM_MEGA_FORMS")
    consts += ["DEF NUM_MEGA_FORMS EQU const_value - 1", "",
               "; MegaForms entry: species (a word, 11.4 c), stone, 5 base stats, 2 types, pic bank, front and",
               "; back pics, front pic dimensions, colors 1-2, shiny colors 1-2",
               "DEF MEGA_FORM_SIZE EQU 2 + 1 + 5 + 2 + 1 + 2 + 2 + 1 + 4 + 4",
               "DEF MEGA_FORM_STONE EQU 2", "DEF MEGA_FORM_STATS EQU 3", "DEF MEGA_FORM_TYPES EQU 8",
               "DEF MEGA_FORM_PIC_BANK EQU 10", "DEF MEGA_FORM_PIC_FRONT EQU 11", "DEF MEGA_FORM_PIC_BACK EQU 13",
               "DEF MEGA_FORM_PIC_DIM EQU 15", "DEF MEGA_FORM_COLORS EQU 16", "DEF MEGA_FORM_SHINY_COLORS EQU 20"]
    (ROOT / "data/pokemon/mega_forms.asm").write_text("\n".join(data) + "\n")
    (ROOT / "constants/mega_constants.asm").write_text("\n".join(consts) + "\n")
    (ROOT / "gfx/pics_mega.asm").write_text("\n".join(pics) + "\n")


if __name__ == "__main__":
    main()
