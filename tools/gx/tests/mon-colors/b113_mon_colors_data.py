"""11.3: the per-species colour table (data/pokemon/mon_colors.asm), no emulator.

Checks the table (196 internal ids x [normal light, dark, shiny light, dark], 5 bits per channel), that the ROM holds
it, that it is the 10.0 data except where Crystal's own palette replaced the normal pair (the 48 species of
CHANGED, golden colors_10_0.json), that every shiny pair is the 10.0 one, that the species-only PAL_* ids are
gone and the classic RED / YELLOW palettes and the classic species table are byte for byte the 10.0 ones, and the room
kept for the Johto ids."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


# the species whose normal pair became Crystal's (docs/mon-colors.md): everything else keeps its 10.0 colours
CHANGED = """NIDORAN_M SPEAROW VOLTORB NIDOKING IVYSAUR ARCANINE TENTACOOL GROWLITHE FEAROW PIDGEY PSYDUCK GOLEM CLEFFA IGGLYBUFF
MAGNETON ESPEON FARFETCHD SLOWKING SCIZOR JYNX PORYGON2 TYROGUE VULPIX NINETALES HITMONTOP DRATINI DRAGONAIR KABUTO KABUTOPS
ELEKID MAGBY SANDSLASH JIGGLYPUFF WIGGLYTUFF EEVEE POLIWHIRL BLISSEY ELECTRODE WEEZING VENUSAUR NIDORINO PORYGON AERODACTYL
MAGNEMITE SQUIRTLE CHARMELEON WARTORTLE GLOOM""".split()
NOT_IN_CRYSTAL = """ARON LAIRON AGGRON BAGON SHELGON SALAMENCE MIME_JR HAPPINY MUNCHLAX MAGNEZONE LICKILICKY RHYPERIOR TANGROWTH
ELECTIVIRE MAGMORTAR LEAFEON GLACEON PORYGON_Z SYLVEON ANNIHILAPE""".split()
FOLDER = {"NIDORAN_F": "nidoran_f", "NIDORAN_M": "nidoran_m", "MR_MIME": "mr__mime", "FARFETCHD": "farfetch_d"}
CLASSIC_FILE_SHA = "58b5774151e49d59a80ea643f87826065ec7a203be573eb28ebf2d74d5adf454"  # data/sgb/sgb_palettes_classic.asm
CLASSIC_TABLE_SHA = "3d6844c37f6e28e3a5e4ac64a4f4996837a330b2bc398868bd305200e31cf80d"  # the 194 PAL_* of MonsterPalettesGen1


def constants():
    text = (REPO / "constants/pokemon_constants.asm").read_text()
    names = [(m.group(1), int(m.group(2), 16)) for m in re.finditer(r"const (\w+)\s*; \$([0-9A-F]+)", text)]
    return [(n, i) for n, i in names if i >= 1]


ids = constants()
n_idx = len(ids)
asm = (REPO / "data/pokemon/mon_colors.asm").read_text()
rows = [[int(v) for v in m.replace(" ", "").split(",")] for m in re.findall(r"^\s*RGB ([\d, ]+);", asm, re.M)]
labels = re.findall(r"^\s*RGB [\d, ]+; \$([0-9A-F]+) (\w+)", asm, re.M)

check("one entry per internal species id", len(rows) == n_idx == 196, (len(rows), n_idx))
check("every entry is 4 colours of 5 bits", all(len(r) == 12 and all(0 <= v <= 31 for v in r) for r in rows))
check("entries are in id order with the constants' names",
      [(int(i, 16), n) for i, n in labels] == [(i, n) for n, i in ids])
dex = {}
for n, i in ids:
    dex[n] = i
no_species = [n for n, i in ids if "no species" in re.search(rf"\${i:02X} {n}[^\n]*", asm).group(0)]
check("the three ids that are no Pokémon (two fossils, the ghost) are marked", no_species ==
      ["FOSSIL_KABUTOPS", "FOSSIL_AERODACTYL", "MON_GHOST"], no_species)

golden = json.loads((HERE / "colors_10_0.json").read_text())
check("the golden holds the 193 species of 10.0", len(golden) == 193)
changed, shiny_diff = [], []
for name, g in golden.items():
    r = rows[g["id"] - 1]
    normal = [r[0:3], r[3:6]]
    shiny = [r[6:9], r[9:12]]
    if normal != g["normal"]:
        changed.append(name)
    if shiny != g["shiny"]:
        shiny_diff.append(name)
check("every shiny pair is the 10.0 one", not shiny_diff, shiny_diff)
check("the normal pairs that changed are exactly the 48 species of CHANGED",
      sorted(changed) == sorted(CHANGED) and len(CHANGED) == 48, sorted(set(changed) ^ set(CHANGED)))
check("none of the 20 species Crystal does not have changed", not set(NOT_IN_CRYSTAL) & set(changed))

crystal = Path(os.environ.get("GX_CRYSTAL") or Path.home() / "wd/pokecrystal") / "gfx/pokemon"
if crystal.exists():
    from PIL import Image
    bad = []
    n_found = 0
    for name, g in golden.items():
        png = crystal / FOLDER.get(name, name.lower()) / "front.png"
        if not png.exists():
            if name not in NOT_IN_CRYSTAL:
                bad.append(("no Crystal picture", name))
            continue
        n_found += 1
        p = Image.open(png).getpalette()
        want = [[min(31, round(v * 31 / 255)) for v in p[3 * k:3 * k + 3]] for k in (1, 2)]
        r = rows[g["id"] - 1]
        if [r[0:3], r[3:6]] != want:
            bad.append((name, r[0:6], want))
        shiny = crystal / FOLDER.get(name, name.lower()) / "shiny.pal"
        if shiny.exists():
            sv = [[int(v) for v in m.split(",")] for m in re.findall(r"RGB ([\d, ]+)", shiny.read_text())][:2]
            if sv != [r[6:9], r[9:12]]:
                bad.append(("shiny", name, r[6:12], sv))
    check(f"every species Crystal has has Crystal's normal pair and shiny pair ({n_found} of 173)",
          not bad and n_found == 173, bad[:3])
else:
    print("SKIP the Crystal comparison: no pokecrystal clone (GX_CRYSTAL)")

# ---------------------------------------------------------------- the ROM
rom = (REPO / "pokered.gbc").read_bytes()
sym = {}
for line in open(REPO / "pokered.sym"):
    m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)$", line)
    if m:
        sym[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
bank, addr = sym["MonColors"]
off = bank * 0x4000 + addr - 0x4000
want = b"".join(((v[0] | v[1] << 5 | v[2] << 10).to_bytes(2, "little")) for r in rows
                for v in (r[0:3], r[3:6], r[6:9], r[9:12]))
check("the ROM holds the table", bank >= 1 and rom[off:off + len(want)] == want, (bank, hex(addr)))
check("MonColorsJohto follows it (its rows are the debug ROM's test species, 11.4)", sym["MonColorsJohto"][1] - addr == 196 * 8 and
      sym["MonColorsJohto"][0] == bank)
consts = (REPO / "constants/palette_constants.asm").read_text()
check("the Johto block has room in the lookup (NUM_MON_COLORS_JOHTO is the count 11.4 raises)",
      re.search(r"DEF NUM_MON_COLORS_JOHTO EQU NUM_NEW_SPECIES\b", consts))

# ---------------------------------------------------------------- the PAL_* ids
pal_names = re.findall(r"^\s*const (PAL_\w+)", consts, re.M)
species_pal = [n for n, _ in ids if f"PAL_{n}" in pal_names]
check("no species has a PAL_* any more", not species_pal, species_pal)
check("PAL_MON is the first id after the classic ones", pal_names[pal_names.index("PAL_GAMEFREAK") + 1] == "PAL_MON")
sgb = re.findall(r"RGB ([\d, ]+);\s*(PAL_\w+)", (REPO / "data/sgb/sgb_palettes.asm").read_text())
check("one SuperPalettes entry per PAL_* id, in order", [n for _, n in sgb] == pal_names)
check("fewer than 128 ids are used: 128 are free for Johto trainers and more", len(pal_names) < 128, len(pal_names))
mon = dict((n, [int(v) for v in c.replace(" ", "").split(",")]) for c, n in sgb)["PAL_MON"]
check("PAL_MON is white, two greys, black", mon[0:3] == [31, 31, 31] and mon[9:12] == [0, 0, 0]
      and mon[3] == mon[4] == mon[5] and mon[6] == mon[7] == mon[8])
check("PAL_EGG and the trainer palettes stay", {"PAL_EGG", "PAL_HERO", "PAL_ROCKET", "PAL_LANCE"} <= set(pal_names))

# ---------------------------------------------------------------- the classic styles are untouched
pal_asm = (REPO / "data/pokemon/palettes.asm").read_text()
classic = re.findall(r"db (PAL_\w+)", pal_asm.split("MonsterPalettesGen1:")[1])
check("RED / YELLOW sprite styles: MonsterPalettesGen1 is the 10.0 table",
      len(classic) == 194 and hashlib.sha256(" ".join(classic).encode()).hexdigest() == CLASSIC_TABLE_SHA)
check("RED / YELLOW palette styles: sgb_palettes_classic.asm is the 10.0 file",
      hashlib.sha256((REPO / "data/sgb/sgb_palettes_classic.asm").read_bytes()).hexdigest() == CLASSIC_FILE_SHA)
trainers = re.findall(r"db (PAL_\w+)", pal_asm.split("TrainerPalettes:")[1].split("assert_table_length")[0])
check("TrainerPalettes: 50 entries (NUM_TRAINERS + 1; 49 before the trainer class YELLOW of 11.x), all still PAL_* ids", len(trainers) == 50 and trainers[-1] == "PAL_STRAW_HAT" and set(trainers) <= set(pal_names))

# ---------------------------------------------------------------- the megas follow their base species
mega = open(REPO / "data/pokemon/mega_forms.asm").read()
blocks = re.findall(r"\t; (MEGA_\w+)\n\tdw (\w+)\n\tdb \w+\n.*?RGB ([\d, ]+); colors\n\tRGB ([\d, ]+); shiny", mega, re.S)
by_name = {n: r for (n, _), r in zip(((n, i) for n, i in ids), rows)}
bad = []
for form, base, col, shy in blocks:
    r = by_name[base]
    got = [int(v) for v in (col + "," + shy).replace(" ", "").split(",")]
    if form != "MEGA_CHARIZARD_X" and got != r[0:6] + r[6:12]:
        bad.append((form, got, r))
check("every Mega form has its base species' colours (Mega Charizard X's own aside): no colour jump on Mega Evolution",
      len(blocks) == 20 and not bad, bad[:2])

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
