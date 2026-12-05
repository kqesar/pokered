"""Lot 13a: the data of the 94 Johto species, in the release ROM and the debug ROM, against the import's manifest. No emulator.

The expected values come from data/pokemon/johto_staging/manifest.json (the import: modern stats and types, every field with its source)
and are written here from the documented formats (docs/species16.md, docs/moves16.md), not from tools/gx/johto_species/wire.py. Read from
the built ROMs (pokered.gbc, pokered_debug.gbc in the repo, with their .sym):

  - ids and numbers: the species k is FIRST_NEW_SPECIES + k and has the Pokédex number FIRST_NEW_DEX + k; no low byte is $00, EGG or $FF;
    NUM_NEW_SPECIES is 94 in the release and 97 in the debug ROM (the 3 test species come after the real ones, numbers 288-290);
  - for each species: the base stats row (stats, types, catch rate, exp, level 1 moves, growth, TM/HM bits), base Sp. Def, EV yield, the
    three abilities, wild held items, French name, gender, egg groups, egg cycles, egg species, egg moves, evolutions and learnset (the
    11.4 d word format, 9-bit moves with bit 7 of the level), the Pokédex entry (category, height, weight, text), the Move Tutor bits,
    MonColorsJohto and FollowerPalettes rows;
  - (the picture, icon, view and cry rows were the Kanto stand-ins' in 13a: Lot 13b replaced them, see b13b_assets_data)
  - the items DUSK_STONE, PEAT_BLOCK, RAZOR_CLAW, RAZOR_FANG and the 17 abilities of stage V (data in 13a; Lot 13c builds their effects and moves ABILITY_LAST_ACTIVE to 144);
  - save-stable ids: every species, move, item and ability constant of the base build (lot11-int e4c785dd) keeps its value;
  - the Kanto rows of the data tables are equal to the base build's.
usage: b13a_data.py   (GX_BASE_DIR = a release build of the base, default /var/tmp/gx/13a/base)"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[4]
BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/13a/base"))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:300] if detail and not cond else ''}")


MAN = json.loads((REPO / "data/pokemon/johto_staging/manifest.json").read_text())["species"]
N = len(MAN)
assert N == 94


def consts(root, names, debug=False):
    """rgbasm resolves the constants of a source tree."""
    names = list(names)
    out = {}
    with tempfile.TemporaryDirectory(dir=os.environ.get("GX_WORKDIR")) as d:
        d = pathlib.Path(d)
        for i in range(0, len(names), 400):
            chunk = names[i:i + 400]
            (d / "c.asm").write_text('INCLUDE "includes.asm"\n' + "".join(f'PRINTLN "{n}=", {n}\n' for n in chunk))
            r = subprocess.run(["rgbasm", *(["-D", "_DEBUG"] if debug else []), "-I", str(root), "-o", str(d / "c.o"), str(d / "c.asm")],
                               capture_output=True, text=True, cwd=root)
            if r.returncode:
                raise SystemExit(f"rgbasm: {r.stderr[:500]}")
            for line in r.stdout.splitlines():
                k, v = line.split("=")
                v = v.strip()
                out[k] = int(v.lstrip("$"), 16) if v.startswith("$") else int(v)
    return out


class Rom:
    def __init__(self, root, name):
        self.data = (root / f"{name}.gbc").read_bytes()
        self.sym = {}
        for line in (root / f"{name}.sym").read_text().splitlines():
            m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)$", line)
            if m:
                self.sym.setdefault(m.group(3), (int(m.group(1), 16), int(m.group(2), 16)))

    def off(self, label, extra=0):
        bank, a = self.sym[label]
        return (a if bank == 0 else bank * 0x4000 + a - 0x4000) + extra

    def at(self, label, offset, n):
        o = self.off(label, offset)
        return list(self.data[o:o + n])

    def bank_off(self, bank, addr, n):
        o = addr if bank == 0 else bank * 0x4000 + addr - 0x4000
        return list(self.data[o:o + n])


CRYLEN = 6  # crysaudio mon_cry: dw base cry, pitch, length


def camel(c):
    return "".join(w.capitalize() for w in c.split("_"))


# ------------------------------------------------------------------ constants
type_names = sorted({t for r in MAN for t in r["types"]})
growth_names = sorted({r["growth"] for r in MAN})
move_names = sorted({m for r in MAN for _, m in r["learn"]} | {m for r in MAN for m in r["tm"]} | {m for r in MAN for m in r["egg_moves"]})
RENAME = {"FAINT_ATTACK": "FEINT_ATTACK"}
move_names = sorted({RENAME.get(m, m) for m in move_names})
ability_names = sorted({"ABILITY_" + a for r in MAN for a in r["abilities"]})
item_names = sorted({x for r in MAN for x in r["wild"] if x} | {e[1] for r in MAN for e in r["evos"] if e[0] == "ITEM"})
species_names = [r["const"] for r in MAN]
gender_names = sorted({r["gender"] for r in MAN})
egg_names = sorted({g for r in MAN for g in r["egg_groups"]})
evo_sp = sorted({e[-1] for r in MAN for e in r["evos"]} | {r["egg_species"] for r in MAN if r["egg_species"]})
tr_names = sorted({e[1] for r in MAN for e in r["evos"] if e[0] == "HAPPINESS"} | {e[2] for r in MAN for e in r["evos"] if e[0] == "STAT"})
fixed = ["FIRST_NEW_SPECIES", "FIRST_NEW_DEX", "NUM_NEW_SPECIES", "NUM_DEX_SLOTS", "NUM_JOHTO_SPECIES", "NUM_SPECIES_SLOTS", "EGG",
         "BASE_DATA_SIZE",
         "BASE_MOVES", "BASE_GROWTH_RATE", "BASE_TMHM", "NUM_TM_HM", "NUM_MOVES", "TUTOR_FLAGS_LENGTH", "NUM_TUTOR_ROWS",
         "EVOLVE_LEVEL", "EVOLVE_ITEM", "EVOLVE_TRADE", "EVOLVE_STAT", "EVOLVE_HAPPINESS", "FIRST_NEW_MOVE", "LAST_NEW_MOVE",
         "ABILITY_LAST_ACTIVE", "LAST_STAGE_IV_ABILITY", "LAST_STAGE_V_ABILITY", "NUM_ABILITIES", "NUM_ITEMS", "DUSK_STONE", "PEAT_BLOCK", "RAZOR_CLAW", "RAZOR_FANG", "NAME_LENGTH",
         "DEX_WRAM_FLAGS", "NUM_DEX_FLAGS", "TUTOR_TEST_BITS", "TEST_MON_1", "TEST_MON_2", "TEST_MON_3",
         "NO_MOVE", "ATK_LT_DEF", "ATK_EQ_DEF", "ATK_GT_DEF", "GENDER_UNKNOWN"]
SHARED = type_names + growth_names + move_names + ability_names + item_names + species_names + gender_names + egg_names + evo_sp + tr_names
SHARED = sorted(set(SHARED) | {f"DEX_{s}" for s in species_names})
def get_consts(debug):
    names = [n for n in fixed if debug or not n.startswith("TEST_MON")] + SHARED
    return consts(REPO, names, debug=debug)


charmap = {}
for m in re.finditer(r'^\s*charmap "(.+?)",\s*\$([0-9A-Fa-f]{2})', (REPO / "constants/charmap.asm").read_text(), re.M):
    charmap[m.group(1)] = int(m.group(2), 16)


def enc(s):
    """rgbasm's charmap: the longest entry that matches (the French font has two-letter tiles such as l' and qu)."""
    out, i = [], 0
    while i < len(s):
        for n in range(min(len(s) - i, max(map(len, charmap))), 0, -1):
            if s[i:i + n] in charmap:
                out.append(charmap[s[i:i + n]])
                i += n
                break
        else:
            raise KeyError(s[i:])
    return out


def word(lo_hi):
    return lo_hi[0] | lo_hi[1] << 8


def rgb15(c):
    return c[0] | c[1] << 5 | c[2] << 10


def run(name, rom, C, debug):
    n_new = C["NUM_NEW_SPECIES"]
    print(f"--- {name}")
    check(f"{name}: NUM_NEW_SPECIES", n_new == (97 if debug else 94), n_new)
    check(f"{name}: NUM_DEX_SLOTS is the Kanto dex + NUM_NEW_SPECIES", C["NUM_DEX_SLOTS"] == 193 + n_new, C["NUM_DEX_SLOTS"])
    check(f"{name}: DEX_WRAM_FLAGS 200 (the first range), the numbers fit the flags", C["DEX_WRAM_FLAGS"] == 200 and C["NUM_DEX_SLOTS"] <= C["NUM_DEX_FLAGS"])
    ids = [C[s] for s in species_names]
    check(f"{name}: species k = FIRST_NEW_SPECIES + k", ids == [C["FIRST_NEW_SPECIES"] + k for k in range(N)], ids[:3])
    check(f"{name}: no low byte is $00, EGG or $FF", all((i & 0xFF) not in (0, C["EGG"], 0xFF) for i in ids))
    check(f"{name}: dex numbers are FIRST_NEW_DEX + k", [C["DEX_" + s] for s in species_names] == [C["FIRST_NEW_DEX"] + k for k in range(N)])
    if debug:
        check(f"{name}: the test species follow the real ones", [C["TEST_MON_1"], C["TEST_MON_2"], C["TEST_MON_3"]] == [ids[-1] + 1, ids[-1] + 2, ids[-1] + 3])
    check(f"{name}: ABILITY_LAST_ACTIVE is the last of stage V (Lot 13c: the effects exist), NUM_ABILITIES 144",
          C["ABILITY_LAST_ACTIVE"] == C["LAST_STAGE_V_ABILITY"] == C["NUM_ABILITIES"] == 144 and C["LAST_STAGE_IV_ABILITY"] == 127)
    check(f"{name}: the 4 new items are $A2-$A5 and NUM_ITEMS follows", [C[x] for x in ("DUSK_STONE", "PEAT_BLOCK", "RAZOR_CLAW", "RAZOR_FANG")] == [0xA2, 0xA3, 0xA4, 0xA5] and C["NUM_ITEMS"] == 0xD0)  # 14b appended SQUIRTBOTTLE, SECRETPOTION at $A6, 14i $A8-$C3, 15d $C4-$D0-$A7, 14i the 28 items $A8-$C3

    tms = rom.at("TechnicalMachines", 0, C["NUM_TM_HM"])
    bsz = C["BASE_DATA_SIZE"]
    bad = []
    for k, r in enumerate(MAN):
        s = r["const"]
        dex = C["FIRST_NEW_DEX"] + k
        row = rom.at("BaseStats", (dex - 1) * bsz, bsz)
        hp, atk, df, spd, spc = r["stats"]
        lv1 = [C[RENAME.get(m, m)] for lvl, m in r["learn"] if lvl == 1 and RENAME.get(m, m) not in NEW_MOVES]
        lv1 = (lv1 + [0] * 4)[:4]
        tm = [0] * ((C["NUM_TM_HM"] + 7) // 8)
        for m in r["tm"]:
            i = tms.index(C[m])
            tm[i // 8] |= 1 << (i % 8)
        exp = [dex & 0xFF, hp, atk, df, spd, spc, C[r["types"][0]], C[r["types"][1]], r["catch"], r["exp"]]
        if row[:10] != exp:
            bad.append((s, "stats", row[:10], exp))
        if row[C["BASE_MOVES"]:C["BASE_MOVES"] + 4] != lv1:
            bad.append((s, "lv1", row[15:19], lv1))
        if row[C["BASE_GROWTH_RATE"]] != C[r["growth"]]:
            bad.append((s, "growth"))
        t0 = C["BASE_TMHM"]
        if row[t0:t0 + len(tm)] != tm:
            bad.append((s, "tm", row[t0:t0 + len(tm)], tm))
        sd = rom.at("BaseSpecialDefense", dex - 1, 1)[0] if "BaseSpecialDefense" in rom.sym else None
        if sd is not None and sd != r["spdef"]:
            bad.append((s, "spdef", sd, r["spdef"]))
        ev = r["ev"]
        evb = [ev[0] << 6 | ev[1] << 4 | ev[2] << 2 | ev[3], ev[4] << 6 | ev[5] << 4]
        if rom.at("EVYields", (dex - 1) * 2, 2) != evb:
            bad.append((s, "ev"))
        slot = C["EGG"] + k  # 0-based slot of the species table: the new species follow EGG (slot EGG + 1 + k, row EGG + k)
        ab = [C["ABILITY_" + a] for a in r["abilities"]]
        if rom.at("MonAbilities", slot * 3, 3) != ab:
            bad.append((s, "abilities", rom.at("MonAbilities", slot * 3, 3), ab))
        wi = [C[x] if x else 0 for x in r["wild"]]
        if rom.at("WildHeldItems", slot * 2, 2) != wi:
            bad.append((s, "wild"))
        nm = enc(r["name_fr"]) + [charmap["@"]] * (C["NAME_LENGTH"] - 1 - len(r["name_fr"]))
        if rom.at("MonsterNames", slot * (C["NAME_LENGTH"] - 1), C["NAME_LENGTH"] - 1) != nm:
            bad.append((s, "name"))
        g = C[r["gender"]] & 0xFF
        if rom.at("BaseGender", dex - 1, 1)[0] != g:
            bad.append((s, "gender"))
        if rom.at("BaseEggGroups", dex - 1, 1)[0] != C[r["egg_groups"][0]] << 4 | C[r["egg_groups"][1]]:
            bad.append((s, "egg groups"))
        if rom.at("BaseEggCycles", dex - 1, 1)[0] != r["cycles"]:
            bad.append((s, "cycles"))
        es = C[r["egg_species"]] if r["egg_species"] else 0
        if word(rom.at("EggSpecies", (dex - 1) * 2, 2)) != es:
            bad.append((s, "egg species"))
        # egg moves: every move of the manifest (13c: `egg_move_hi` writes the 55 of 256 and above, a 0 before the low byte)
        kept = [C[RENAME.get(m, m)] for m in r["egg_moves"]]
        ptr = word(rom.at("EggMovePointers", (dex - 1) * 2, 2))
        got = []
        a = ptr
        while True:
            b = rom.bank_off(rom.sym["EggMovePointers"][0], a, 1)[0]
            if b == 0xFF:
                break
            if b == 0:
                a += 1
                b = 0x100 | rom.bank_off(rom.sym["EggMovePointers"][0], a, 1)[0]
            got.append(b)
            a += 1
        if got != kept:
            bad.append((s, "egg moves", got, kept))
        # evolutions and learnset
        p = word(rom.at("EvosMovesPointerTable", slot * 2, 2))
        bank = rom.sym["EvosMovesPointerTable"][0]
        blob = rom.bank_off(bank, p, 160)
        exp_b = []
        for e in r["evos"]:
            sp = C[e[-1]]
            tail = [sp & 0xFF, (sp >> 8) + 1]
            if e[0] == "LEVEL":
                exp_b += [C["EVOLVE_LEVEL"], e[1]] + tail
            elif e[0] == "ITEM":
                exp_b += [C["EVOLVE_ITEM"], C[e[1]], 1] + tail
            elif e[0] == "HAPPINESS":
                exp_b += [C["EVOLVE_HAPPINESS"], C[e[1]]] + tail
            elif e[0] == "STAT":
                exp_b += [C["EVOLVE_STAT"], e[1], C[e[2]]] + tail
            elif e[0] == "TRADE":
                exp_b += [C["EVOLVE_TRADE"], 1] + tail
        exp_b.append(0)
        for lvl, m in r["learn"]:
            mv = C[RENAME.get(m, m)]
            if RENAME.get(m, m) in NEW_MOVES:
                exp_b += [lvl | 0x80, mv & 0xFF]
            elif lvl > 1:
                exp_b += [lvl, mv]
        exp_b.append(0)
        if blob[:len(exp_b)] != exp_b:
            bad.append((s, "evos/learnset", blob[:len(exp_b)], exp_b))
        # Pokédex entry
        eptr = word(rom.at("PokedexEntryPointers", slot * 2, 2))
        ebank = rom.sym["PokedexEntryPointers"][0]
        cat = enc(r["category"]) + [charmap["@"]]
        eb = rom.bank_off(ebank, eptr, len(cat) + 3)
        if eb != cat + [r["height"], r["weight"] & 0xFF, r["weight"] >> 8]:
            bad.append((s, "dex entry", eb, cat))
        lab = "_" + camel(s) + "DexEntry"
        first = enc(r["dex"][0][1].rstrip("@"))
        if lab not in rom.sym or rom.at(lab, 1, len(first)) != first:
            bad.append((s, "dex text"))
        # Move Tutor bits
        for mi, mname in enumerate(TUTOR_ORDER):
            rowb = rom.at("TutorCompatibility", mi * C["TUTOR_FLAGS_LENGTH"], C["TUTOR_FLAGS_LENGTH"])
            bit = (C["EGG"] + k)
            want = mname in r["tutor"]
            if bool(rowb[bit // 8] >> (bit % 8) & 1) != want:
                bad.append((s, "tutor", mname, want))
        # colours
        exp_c = []
        for c in (r["colors"][0][0], r["colors"][0][1], r["colors"][1][0], r["colors"][1][1]):
            exp_c += [rgb15(c) & 0xFF, rgb15(c) >> 8]
        if rom.at("MonColorsJohto", k * 8, 8) != exp_c:
            bad.append((s, "colors"))
        exp_f = []
        for c in r["follower_pal"]:
            exp_f += [rgb15(c) & 0xFF, rgb15(c) >> 8]
        if rom.at("FollowerPalettes", slot * 8, 8) != exp_f:
            bad.append((s, "follower palette"))
    check(f"{name}: {N} species: stats, types, moves, TM bits, EVs, abilities, names, breeding, evolutions, learnsets, dex, tutor, colours", not bad, bad[:4])
    if bad:
        print(f"      {len(bad)} mismatches")

    if debug:
        # the test species still clone their sources
        for t, src in ((1, "BULBASAUR"), (2, "CHARIZARD"), (3, "MEWTWO")):
            d = C["NUM_DEX_SLOTS"] - 3 + t - 1
            sdex = KANTO_DEX[src]
            check(f"{name}: TEST_MON_{t} (dex {193 + N + t}) clones {src}'s base stats",
                  rom.at("BaseStats", d * bsz + 1, 5) == rom.at("BaseStats", (sdex - 1) * bsz + 1, 5))


NEW_MOVES = re.findall(r"^\| `\$1[0-4][0-9A-F]` \| `(\w+)`", (REPO / "docs/save-v6-plan.md").read_text(), re.M)
TUTOR_ORDER = re.findall(r"^\tbcd3\s+\d+\s*; (\w+)", (REPO / "data/moves/tutor_moves.asm").read_text(), re.M)
KANTO_DEX = {k.upper(): i + 1 for i, k in enumerate(re.findall(r'INCLUDE "data/pokemon/base_stats/(\w+)\.asm"', (REPO / "data/pokemon/base_stats.asm").read_text())[:193])}

check("the 70 new moves are named by constants (FIRST_NEW_MOVE + i, Crystal's order)", len(NEW_MOVES) == 70)
cm = consts(REPO, NEW_MOVES + ["FIRST_NEW_MOVE"])
check("SKETCH is $101 and BEAT_UP $146", cm["SKETCH"] == 0x101 and cm["BEAT_UP"] == 0x146 and all(cm[m] == cm["FIRST_NEW_MOVE"] + i for i, m in enumerate(NEW_MOVES)))

for name, debug in (("release", False), ("debug", True)):
    rom = Rom(REPO, "pokered_debug" if debug else "pokered")
    C = get_consts(debug)
    C["GEN1_MON_PICS_ENTRY_SIZE"] = 6  # engine/gfx/gen1_mon_pics.asm
    run(name, rom, C, debug)

# the ABILITY / item names and descriptions of the new ids exist
rel = Rom(REPO, "pokered")
C = get_consts(False)
names_ab = re.findall(r'^\tability_name "([^"]*)"', (REPO / "data/abilities/names.asm").read_text(), re.M)
check("AbilityNames has 144 rows, the 17 new ones last", len(names_ab) == 144 and names_ab[127] == "HERBIVORE", names_ab[125:130])
check("AbilityDescriptions, AbilityFlags: 144 rows",
      len(re.findall(r"^\tability_desc ", (REPO / "data/abilities/descriptions.asm").read_text(), re.M)) == 144
      and len(re.findall(r"^\tdb \(ABILITY_FAMILY", (REPO / "data/abilities/flags.asm").read_text(), re.M)) == 144)

# ------------------------------------------------------------------ save-stable ids and the Kanto rows
if (BASE / "pokered.gbc").exists():
    def names_of(root):
        out = []
        for f in ("constants/pokemon_constants.asm", "constants/move_constants.asm", "constants/item_constants.asm", "constants/ability_ids.asm",
                  "constants/pokedex_constants.asm"):
            txt = (root / f).read_text()
            out += re.findall(r"^\s+const (\w+)", txt.split("DEF NUM_POKEMON_INDEXES")[0] if "pokemon_constants" in f else txt, re.M)
        return sorted({n for n in out if not n.endswith("_") and n not in ("NO_MON",)})
    nb = names_of(BASE)
    old = consts(BASE, nb)
    new = consts(REPO, nb)
    diff = {k: (old[k], new[k]) for k in nb if k in old and old[k] != new.get(k)}
    check(f"save-stable: {len(nb)} species, move, item, ability and Pokédex constants of the base keep their values", not diff and len(nb) > 700, list(diff.items())[:5])
    base = Rom(BASE, "pokered")
    bad = []
    for label, size, rows in (("BaseSpecialDefense", 1, 193), ("EVYields", 2, 193), ("BaseGender", 1, 193), ("BaseEggGroups", 1, 193), ("BaseEggCycles", 1, 193),
                              ("EggSpecies", 2, 193), ("MonAbilities", 3, 197), ("WildHeldItems", 2, 197), ("MonsterNames", 10, 197), ("FollowerPalettes", 8, 197),
                              ("MonColors", 8, 193)):
        if label in base.sym and rel.at(label, 0, rows * size) != base.at(label, 0, rows * size):
            bad.append(label)
    bs = 28
    for i in range(193):
        a, b = rel.at("BaseStats", i * bs, bs), base.at("BaseStats", i * bs, bs)
        if a[:10] != b[:10] or a[15:27] != b[15:27]:
            bad.append(("BaseStats", i + 1))
    tl = C["TUTOR_FLAGS_LENGTH"]
    for mi in range(32):
        a, b = rel.at("TutorCompatibility", mi * tl, 25), base.at("TutorCompatibility", mi * 25, 25)
        if a[:24] != b[:24] or (a[24] ^ b[24]) & 0x1F:
            bad.append(("tutor", mi))
    check("the Kanto rows of the base stats, Sp. Def, EVs, abilities, names, breeding, tutor bits, colours equal the base build's", not bad, bad[:5])
else:
    print(f"SKIP the comparison with the base build: no release in {BASE}")

print("PASS" if ok else "FAIL: see above")
sys.exit(0 if ok else 1)
