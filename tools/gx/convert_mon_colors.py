#!/usr/bin/env python3
"""One-shot conversion of the per-species colours to data/pokemon/mon_colors.asm (Lot 11.3, docs/mon-colors.md).

Before 11.3 a species had a PAL_* id (MonsterPalettes, by Pokédex number) whose palette in SuperPalettes was white,
two colours, black, and a shiny pair in ShinyPalettes (also by Pokédex number). This reads those tables as they were
at --base-rev, and writes one 8-byte entry per internal species id: normal pair, shiny pair (light, dark, 5 bits per
channel). Where pret/pokecrystal has the species, the normal pair is Crystal's own (the two middle colours of
gfx/pokemon/<name>/front.png: the Gen 2 look the pictures were drawn for); the others keep the colours GX had.
With --apply it also removes the species-only PAL_* entries from constants/palette_constants.asm and
data/sgb/sgb_palettes.asm and adds PAL_MON, the neutral base the colours are written over.

The generated file is the source of truth afterwards: edit it by hand, this script is not meant to run twice.

Usage: convert_mon_colors.py --base-rev REV [--crystal ~/wd/pokecrystal] [--apply] [--report FILE]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = {"NIDORAN_F": "nidoran_f", "NIDORAN_M": "nidoran_m", "MR_MIME": "mr__mime", "FARFETCHD": "farfetch_d"}
MON_BASE = "RGB 31,31,31, 22,22,22, 12,12,12, 00,00,00 ; PAL_MON: the base the species colours are written over"


def show(rev, path):
    return subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, check=True,
                          cwd=ROOT).stdout


def rgb_list(text):
    return [int(x) for x in text.replace(" ", "").strip(",").split(",")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-rev", required=True)
    ap.add_argument("--crystal", default=str(Path.home() / "wd/pokecrystal"))
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--report")
    args = ap.parse_args()
    rev = args.base_rev
    from PIL import Image

    # internal ids and Pokédex numbers
    ids = [(m.group(1), int(m.group(2), 16))
           for m in re.finditer(r"const (\w+)\s*; \$([0-9A-F]+)", show(rev, "constants/pokemon_constants.asm"))]
    ids = [(n, i) for n, i in ids if i >= 1]
    dexnum = {m.group(1): int(m.group(2)) for m in
              re.finditer(r"const DEX_(\w+)\s*;\s*(\d+)", show(rev, "constants/pokedex_constants.asm"))}
    order = re.findall(r"db DEX_(\w+)|db (0)\b", show(rev, "data/pokemon/dex_order.asm"))
    order = [a or "0" for a, _ in order]

    # PAL_* of each Pokédex number, the palettes, the shiny pairs
    pal_src = show(rev, "data/pokemon/palettes.asm")
    gbc = pal_src.split("MonsterPalettes:")[1].split("TrainerPalettes:")[0]
    species_pal = re.findall(r"db (PAL_\w+)", gbc)  # index 0: MISSINGNO
    trainer_pal = set(re.findall(r"db (PAL_\w+)", pal_src.split("TrainerPalettes:")[1].split("assert_table_length")[0]))
    pals = {m.group(2): rgb_list(m.group(1)) for m in
            re.finditer(r"RGB ([\d, ]+);\s*(PAL_\w+)", show(rev, "data/sgb/sgb_palettes.asm"))}
    shiny = [rgb_list(m.group(1)) for m in
             re.finditer(r"^\s*RGB ([\d, ]+);", show(rev, "data/pokemon/shiny_palettes.asm"), re.M)]

    crystal = Path(args.crystal) / "gfx/pokemon"
    lines, changed, no_crystal = [], [], []
    for (name, idx), dexname in zip(ids, order):
        if dexname == "0":
            base = pals["PAL_MEWMON"][3:9]
            lines.append(f"\tRGB {fmt(base + base)} ; ${idx:02X} {name}: no species")
            continue
        dex = dexnum[dexname]
        current = pals[species_pal[dex]][3:9]
        normal = current
        png = crystal / FOLDER.get(dexname, dexname.lower()) / "front.png"
        if png.exists():
            p = Image.open(png).getpalette()
            normal = [min(31, round(v * 31 / 255)) for v in p[3:9]]
            if normal != current:
                changed.append({"dex": dex, "name": name, "was": current, "now": normal})
        else:
            no_crystal.append(name)
        lines.append(f"\tRGB {fmt(normal + shiny[dex - 1])} ; ${idx:02X} {name}")

    out = ROOT / "data/pokemon/mon_colors.asm"
    out.write_text(
        "; Generated once by tools/gx/convert_mon_colors.py (Lot 11.3): edit by hand.\n"
        "; Colours of the pictures of a species (light, dark shade; then the same two for a shiny), by\n"
        "; internal species index, see docs/mon-colors.md. Colour 0 (white) and colour 3 (black) are PAL_MON's.\n"
        "; Normal pairs: pret/pokecrystal gfx/pokemon/*/front.png where Crystal has the species, GX's own colours\n"
        "; (pokered-gbc) for the others. Shiny pairs: pokecrystal, pokeemerald and polishedcrystal (gen_shiny.py).\n"
        "MonColors:\n\ttable_width 2 * 4, MonColors\n" + "\n".join(lines) + "\n\tassert_table_length NUM_POKEMON_INDEXES\n")
    print(f"{len(lines)} entries; {len(changed)} normal pairs changed to Crystal's; "
          f"{len(no_crystal)} species not in Crystal: {no_crystal}")
    if args.report:
        Path(args.report).write_text(json.dumps({"changed": changed, "no_crystal": no_crystal}, indent=1))

    if not args.apply:
        return
    spec_only = {n for n in species_pal[1:] if n not in trainer_pal and n != "PAL_EGG"}
    const_path = ROOT / "constants/palette_constants.asm"
    ctext = const_path.read_text().split("\n")
    first_non_classic = next(i for i, l in enumerate(ctext) if "DEF NUM_CLASSIC_PALS" in l) + 1
    new, removed = [], 0
    for i, l in enumerate(ctext):
        m = re.match(r"\s*const (PAL_\w+)", l)
        if m and i >= first_non_classic and m.group(1) in spec_only:
            removed += 1
            continue
        new.append(l)
        if "DEF NUM_CLASSIC_PALS" in l:
            new.append("\tconst PAL_MON        ; GX 11.3: neutral base of the species palettes, colours 1-2 come from MonColors")
    new = [re.sub(r"\s*; \$[0-9A-F]{2}(?: .*)?$", "", l) if re.match(r"\s*const PAL_", l) and i > first_non_classic
           else l for i, l in enumerate(new)]
    const_path.write_text("\n".join(new))
    sgb_path = ROOT / "data/sgb/sgb_palettes.asm"
    stext = sgb_path.read_text().split("\n")
    new = []
    for l in stext:
        m = re.search(r"RGB [\d, ]+;\s*(PAL_\w+)", l)
        if m and m.group(1) in spec_only:
            continue
        new.append(l)
        if m and m.group(1) == "PAL_GAMEFREAK":
            new.append("\t" + MON_BASE)
    sgb_path.write_text("\n".join(new))
    print(f"retired {removed} species-only PAL_* entries ({len(spec_only)} names)")


def fmt(v):
    return ", ".join(f"{x:2d}" for x in v)


if __name__ == "__main__":
    sys.exit(main())
