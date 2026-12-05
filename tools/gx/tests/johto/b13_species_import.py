"""Lot 13 (first slice): the committed output of tools/gx/johto_species. No emulator, no clone needed.

  list      78 Gen 2 species + 16 relatives, unique national numbers, none of them already a GX species
  text      names and categories fit the 10-tile fields, every Pokédex line fits 18 tiles (the checker of `make check`),
            at most 6 lines, every character is in the GX charmap
  art       a front pic of 40/48/56 px, a 48 px back pic, a 16x32 icon and 16x96 follower views, all in the 4 GX shades
  tables    one entry per species in every table, evolution targets and egg species are staging or GX species
  isolation nothing outside the staging folders includes the staging TABLES (data/pokemon/johto_staging/*.asm: wire.py wires the species into
            data/pokemon/johto/); since Lot 13b the pictures, icons and views are read in place (gfx/pokemon/johto_staging/*.png / .pic / .2bpp)
"""
import json
import pathlib
import re
import sys

from PIL import Image

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from check_text import width  # noqa: E402

STAGING = REPO / "data/pokemon/johto_staging"
GFX = REPO / "gfx/pokemon/johto_staging"
SHADES = {0, 85, 170, 255}
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


m = json.loads((STAGING / "manifest.json").read_text())
species = m["species"]
gx_consts = set(re.findall(r"^\tconst (\w+)", (REPO / "constants/pokemon_constants.asm").read_text(), re.M))
charmap = set(re.findall(r'^\s*charmap "([^"]+)"', (REPO / "constants/charmap.asm").read_text(), re.M))
consts = [r["const"] for r in species]

check("list size", len(species) == 94, f"{len(species)} species")
check("list origins", sum(r["origin"] == "crystal" for r in species) == 78 and sum(r["origin"] == "relative" for r in species) == 16,
      "78 Crystal + 16 relatives")
check("list unique", len({r["national"] for r in species}) == 94 and len(set(consts)) == 94, "national numbers and constants")
check("list new", not (set(consts) & gx_consts), "no staging species is a GX species")

bad = []
for r in species:
    for field, limit in (("name_fr", 10), ("name_en", 10), ("category", 10)):
        if len(r[field]) > limit:
            bad.append((r["const"], field, r[field]))
    text = [s.rstrip("@") for _, s in r["dex"]]
    if len(text) > 6 or any(width(line) > 18 for line in text):
        bad.append((r["const"], "dex width", text))
    for s in [r["name_fr"], r["name_en"], r["category"]] + text:
        odd = [c for c in s if not c.isascii() and c not in charmap]
        if odd:
            bad.append((r["const"], "chars", odd))
check("text", not bad, bad[:3])

bad = []
for r in species:
    k = r["key"]
    f, b = Image.open(GFX / "gsfront" / f"{k}.png"), Image.open(GFX / "gsback" / f"{k}b.png")
    i, v = Image.open(GFX / "icons" / f"{k}.png"), Image.open(GFX / "follower_views" / f"{k}.png")
    if f.size not in ((40, 40), (48, 48), (56, 56)) or b.size != (48, 48) or i.size != (16, 32) or v.size != (16, 96):
        bad.append((k, f.size, b.size, i.size, v.size))
    for img in (f, b, i, v):
        if set(img.convert("L").tobytes()) - SHADES:
            bad.append((k, "shades"))
check("art", not bad, bad[:3])

tables = {"names.asm": r'^\tdname ', "names_english.asm": r'^\tdb "', "base_special_defense.asm": r"^\tdb +\d+",
          "ev_yields.asm": r"^\tev_yield", "abilities.asm": r"^\tmon_abilities", "wild_items.asm": r"^\twild_items",
          "palettes.asm": r"^\tRGB", "follower_palettes.asm": r"^\tRGB", "cries.asm": r"^\tmon_cry",
          "tutor_compat.asm": r"^\ttutor_compat", "dex_entry_pointers.asm": r"^\tdw "}
bad = [(n, len(re.findall(p, (STAGING / n).read_text(), re.M))) for n, p in tables.items()
       if len(re.findall(p, (STAGING / n).read_text(), re.M)) != 94]
check("tables", not bad, bad or "94 entries in each of 11 tables")
evo = (STAGING / "evos_moves.asm").read_text()
check("tables evos", len(re.findall(r"^\w+EvosMoves:", evo, re.M)) == 94, "94 blocks")
targets = set(re.findall(r"EVOLVE_\w+, (?:[\w, ]*, )?(\w+)$", evo, re.M))
check("tables targets", not [t for t in targets if t not in consts and t not in gx_consts and not t.startswith("TR_")
                              and t not in ("ANYTIME",) and not re.fullmatch(r"ATK_\w+_DEF|\d+|1", t)],
      "every evolution target is a staging or GX species")
eggs = set(re.findall(r"^\tdb ([A-Z_0-9]+) ; \w+$", (STAGING / "breeding.asm").read_text().split("JohtoEggSpecies")[1].split("JohtoEggMove")[0], re.M))
check("tables egg species", all(e == "0" or e in consts or e in gx_consts for e in eggs), "egg species are known species")

hits = [str(p.relative_to(REPO)) for p in REPO.glob("*.asm") if "data/pokemon/johto_staging" in p.read_text()]
hits += [str(p.relative_to(REPO)) for d in ("engine", "home", "data", "gfx", "constants", "color") for p in (REPO / d).rglob("*.asm")
         if "data/pokemon/johto_staging" in p.read_text() and "johto_staging" not in str(p)]
check("isolation", not hits, hits or "no file outside the staging folders mentions them")

sys.exit(0 if ok else 1)
