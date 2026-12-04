"""B10.6c: modern types and base stats for every species (docs/types.md). Static test, no emulator: reads pokered.gbc with the
addresses of pokered.sym.

  - the 193 species of the dex (the 151 and the 42 GX adds): the two types, the five base stats of the Special slot (= Sp. Atk) and
    the base Sp. Def of the ROM are PokeAPI's, read at the commit pinned by gen_ev_yields.py ($GX_POKEAPI = the folder the
    generators were run with, a pinned download: pokemon.csv, pokemon_stats.csv, pokemon_types.csv; without it that part is
    skipped), through an unpacking independent of the generator;
  - the 20 Mega forms of data/pokemon/mega_forms.asm: types and stats are PokeAPI's too (they already were);
  - against the 9.0.1 release build (link_tools.ref901_dir, $GX_REF901_DIR; skipped without it): exactly seven species changed types
    (Clefairy, Clefable, Jigglypuff, Wigglytuff, Mr. Mime, Magnemite, Magneton), no species changed its base HP (so a stored HP never
    needs adjusting), nothing but types and stats changed in the base data (catch rate, base exp, moves, growth rate, TM / HM list),
    the 42 GX species did not change at all, and the base Sp. Def table is the same;
  - the link tables: LinkGen1Types lists exactly the seven species with their 9.0.1 types (no FAIRY, STEEL, DARK nor GHOST byte in it), and
    LinkGen1BaseSpeed lists exactly the species whose base Speed went up since 9.0.1 with the 9.0.1 value."""
import csv
import os
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym
from gx_dex import national_ids
import link_tools as L

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def consts(root, *names):
    with tempfile.TemporaryDirectory(dir=os.environ.get("GX_WORKDIR")) as d:
        src = pathlib.Path(d) / "const.asm"
        src.write_text('INCLUDE "includes.asm"\n' + "".join(f'PRINTLN "{n}=", {n}\n' for n in names))
        out = subprocess.run(["rgbasm", "-I", str(root), "-o", str(pathlib.Path(d) / "c.o"), str(src)],
                             capture_output=True, text=True, check=True).stdout
    vals = {}
    for line in out.splitlines():
        k, v = line.split("=")
        v = v.strip()
        vals[k] = int(v[1:], 16) if v.startswith("$") else int(v)
    return [vals[n] for n in names]


class Build:
    """The tables of one build (this tree, or the 9.0.1 release build): base data per dex number, Sp. Def, species -> dex."""

    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.rom = (self.root / "pokered.gbc").read_bytes()
        self.sym = _parse_sym(self.root / "pokered.sym")
        names = ["BASE_DATA_SIZE", "BASE_STATS", "BASE_TYPES", "BASE_CATCH_RATE", "BASE_EXP", "BASE_MOVES", "NUM_POKEMON", "NUM_POKEMON_INDEXES"]
        (self.size, self.o_stats, self.o_types, self.o_catch, self.o_exp, self.o_moves, self.n, self.n_idx) = consts(self.root, *names)
        self.o_end = self.size

    def off(self, label, add=0):
        bank, addr = self.sym[label]
        return bank * 0x4000 + (addr - 0x4000 if bank else addr) + add

    def base(self, dex):
        o = self.off("BaseStats", (dex - 1) * self.size)
        return self.rom[o:o + self.size]

    def stats(self, dex):
        b = self.base(dex)
        return list(b[self.o_stats:self.o_stats + 5])

    def types(self, dex):
        b = self.base(dex)
        return tuple(b[self.o_types:self.o_types + 2])

    def spdef(self, dex):
        return self.rom[self.off("BaseSpecialDefense", dex - 1)]

    def dex_of(self, species):
        return self.rom[self.off("PokedexOrder", species - 1)]

    def rest(self, dex):
        """Everything that is neither a stat nor a type, nor a pic pointer / bank (they move with the layout of the ROM)."""
        b = self.base(dex)
        return b[self.o_catch:self.o_catch + 2] + b[self.o_moves:self.o_end - 1]


now = Build(REPO)
TYPE_NAMES = ["NORMAL", "FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BIRD", "BUG", "DARK", "STEEL", "FIRE", "WATER", "GRASS",
              "ELECTRIC", "PSYCHIC_TYPE", "ICE", "DRAGON", "GHOST", "FAIRY"]
TYPE_CONST = dict(zip(TYPE_NAMES, consts(REPO, *TYPE_NAMES)))
API_TYPE = {1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND", 6: "ROCK", 7: "BUG", 8: "GHOST", 9: "STEEL", 10: "FIRE",
            11: "WATER", 12: "GRASS", 13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE", 16: "DRAGON", 17: "DARK", 18: "FAIRY"}
nat = national_ids()
check("193 species in the GX dex, the base table has one entry each", len(nat) == now.n == 193, (len(nat), now.n))

# ---------------------------------------------------------------- PokeAPI
api = os.environ.get("GX_POKEAPI")
if api and (pathlib.Path(api) / "pokemon_types.csv").exists():
    d = pathlib.Path(api)
    pid, ident = {}, {}
    byname = {}
    for r in csv.DictReader(open(d / "pokemon.csv")):
        byname[r["identifier"]] = int(r["id"])
        if r["is_default"] == "1":
            pid[int(r["species_id"])] = int(r["id"])
            ident[int(r["species_id"])] = r["identifier"]
    st = {(int(r["pokemon_id"]), int(r["stat_id"])): int(r["base_stat"]) for r in csv.DictReader(open(d / "pokemon_stats.csv"))}
    ty = {}
    for r in csv.DictReader(open(d / "pokemon_types.csv")):
        ty.setdefault(int(r["pokemon_id"]), {})[int(r["slot"])] = int(r["type_id"])

    def api_types(p):
        t = ty[p]
        return tuple(TYPE_CONST[API_TYPE[t.get(s, t[1])]] for s in (1, 2))

    bad_t, bad_s, bad_d = [], [], []
    for dex, n in enumerate(nat, 1):
        p = pid[n]
        if now.types(dex) != api_types(p):
            bad_t.append((ident[n], now.types(dex), api_types(p)))
        if now.stats(dex) != [st[(p, s)] for s in (1, 2, 3, 6, 4)]:
            bad_s.append((ident[n], now.stats(dex), [st[(p, s)] for s in (1, 2, 3, 6, 4)]))
        if now.spdef(dex) != st[(p, 5)]:
            bad_d.append((ident[n], now.spdef(dex), st[(p, 5)]))
    check("all 193 species: both types are PokeAPI's current ones", not bad_t, bad_t[:4])
    check("all 193 species: HP, Attack, Defense, Speed and Special (= Sp. Atk) are PokeAPI's", not bad_s, bad_s[:4])
    check("all 193 species: the base Sp. Def is PokeAPI's", not bad_d, bad_d[:4])
    fairy, steel = TYPE_CONST["FAIRY"], TYPE_CONST["STEEL"]
    names = {ident[n]: dex for dex, n in enumerate(nat, 1)}
    expect = {"clefairy": (fairy, fairy), "clefable": (fairy, fairy), "jigglypuff": (TYPE_CONST["NORMAL"], fairy),
              "wigglytuff": (TYPE_CONST["NORMAL"], fairy), "mr-mime": (TYPE_CONST["PSYCHIC_TYPE"], fairy),
              "magnemite": (TYPE_CONST["ELECTRIC"], steel), "magneton": (TYPE_CONST["ELECTRIC"], steel)}
    check("the user's list: Clefairy / Clefable FAIRY, Jigglypuff / Wigglytuff NORMAL / FAIRY, Mr. Mime PSYCHIC / FAIRY, Magnemite / "
          "Magneton ELECTRIC / STEEL", all(now.types(names[k]) == v for k, v in expect.items()),
          {k: now.types(names[k]) for k in expect})
    # the Mega forms, from the asm that the ROM is built from
    mega = re.findall(r"; MEGA_(\w+)\n\tdw (\w+)\n\tdb \w+\n\tdb\s+(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+) ;[^\n]*\n\tdb (\w+), (\w+)\n",
                      (REPO / "data/pokemon/mega_forms.asm").read_text())
    bad_m = []
    for name, _, a, de, s, spa, spd, t1, t2 in mega:
        key = name.lower().replace("_", "-")
        key = key.replace("-x", "-mega-x").replace("-y", "-mega-y") if key.endswith(("-x", "-y")) else key + "-mega"
        p = byname.get(key)
        got = ([int(a), int(de), int(s), int(spa), int(spd)], (TYPE_CONST[t1], TYPE_CONST[t2]))
        want = ([st[(p, k)] for k in (2, 3, 6, 4, 5)], api_types(p)) if p else None
        if got != want:
            bad_m.append((key, got, want))
    check(f"the {len(mega)} Mega forms: stats (Atk, Def, Spe, SpA, SpD) and types are PokeAPI's", len(mega) == 20 and not bad_m, bad_m[:3])
else:
    print("INFO GX_POKEAPI not set (or no pokemon_types.csv in it): the comparison with PokeAPI's CSV is skipped")

# ---------------------------------------------------------------- 9.0.1
ref = L.ref901_dir() if os.environ.get("GX_WORKDIR") else None
if ref:
    old = Build(ref)
    chg_t = [dex for dex in range(1, 194) if now.types(dex) != old.types(dex)]
    chg_s = [dex for dex in range(1, 194) if now.stats(dex) != old.stats(dex)]
    check("types changed for exactly seven species: dex 35, 36, 39, 40, 81, 82, 122", chg_t == [35, 36, 39, 40, 81, 82, 122], chg_t)
    check("base HP changed for no species (a stored HP never needs adjusting)", all(now.stats(d)[0] == old.stats(d)[0] for d in range(1, 194)),
          [d for d in range(1, 194) if now.stats(d)[0] != old.stats(d)[0]])
    check("stats changed for 57 species, all of them in the 151", len(chg_s) == 57 and max(chg_s) <= 151, (len(chg_s), max(chg_s)))
    check("the 42 GX species (dex 152-193) did not change at all (types, stats)",
          all(now.types(d) == old.types(d) and now.stats(d) == old.stats(d) for d in range(152, 194)), "")
    check("catch rate, base exp, moves, growth rate and TM / HM list are 9.0.1's for all 193",
          all(now.rest(d) == old.rest(d) for d in range(1, 194)), [d for d in range(1, 194) if now.rest(d) != old.rest(d)])
    check("the base Sp. Def table is 9.0.1's", all(now.spdef(d) == old.spdef(d) for d in range(1, 194)), "")
    # the link tables
    o = now.off("LinkGen1Types")
    rows = []
    while now.rom[o] != 0xFF:
        rows.append(tuple(now.rom[o:o + 3]))
        o += 3
    check("LinkGen1Types: exactly the seven species, with their 9.0.1 types",
          sorted(now.dex_of(r[0]) for r in rows) == chg_t and all(old.types(now.dex_of(r[0])) == (r[1], r[2]) for r in rows),
          [(now.dex_of(r[0]), r[1:]) for r in rows])
    check("LinkGen1Types: no byte that Gen 1 does not know (no DARK, STEEL, GHOST nor FAIRY) is ever sent",
          all(b not in (TYPE_CONST["DARK"], TYPE_CONST["STEEL"], TYPE_CONST["GHOST"], TYPE_CONST["FAIRY"]) for r in rows for b in r[1:]), "")
    o = now.off("LinkGen1BaseSpeed.gen1Speeds")
    sp = []
    while now.rom[o] != 0xFF:
        sp.append(tuple(now.rom[o:o + 2]))
        o += 2
    faster = [d for d in range(1, 152) if now.stats(d)[3] != old.stats(d)[3]]
    check("LinkGen1BaseSpeed: exactly the species whose base Speed changed, with the 9.0.1 value",
          sorted(now.dex_of(s) for s, _ in sp) == faster and all(old.stats(now.dex_of(s))[3] == v for s, v in sp) and
          all(now.stats(now.dex_of(s))[3] > v for s, v in sp), [(now.dex_of(s), v) for s, v in sp])
else:
    print("INFO the 9.0.1 build is not available: the comparison with it is skipped")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
