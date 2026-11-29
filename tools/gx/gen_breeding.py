#!/usr/bin/env python3
"""Generate data/pokemon/breeding.asm: the five breeding tables of the Day Care
(Batch 6, see docs/breeding.md), in Pokédex order (193 entries each).

  BaseGender       gender threshold: female if (Atk DV << 4 | Spd DV) <= value
  BaseEggGroups    egg group 1 (high nibble), group 2 (low nibble); one group is repeated
  BaseEggCycles    egg cycles (256 steps each)
  EggSpecies       lowest stage of the evolution chain, 0 if the species does not breed
  EggMovePointers  list of egg moves (db move..., -1), only the moves present in the ROM

Sources: PokeAPI CSV dump (latest values: gender_rate, hatch_counter, egg groups,
egg moves of the most recent game that has any), pret/pokecrystal base stats for the
report of differences. Missing files are downloaded into the given folder (the
pokecrystal ones into <dir>/pokecrystal/), so a second run needs no network.

Egg species rule: the lowest stage of the chain, reached through PokeAPI's
evolves_from_species_id, with no incense: Chansey gives Happiny, Snorlax gives
Munchlax, Pikachu gives Pichu. Undiscovered (group 15: babies, legendaries, Nidorina,
Nidoqueen) and Ditto (group 13) give 0: they never produce an egg by themselves
(Ditto only copies the species of its partner). Egg moves are listed for the lowest
stage of each chain (the species an egg hatches as); the other entries share an empty
list, so the table can be read with either the parent or the egg species.

Usage: gen_breeding.py <pokeapi csv dir>   (writes data/pokemon/breeding.asm only)
"""
import csv
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from add_moves import NEW_MOVES  # noqa: E402
from gen_mons import VERSION_GROUPS  # noqa: E402
from gx_dex import national_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
POKEAPI = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv/{}.csv"
CRYSTAL = "https://raw.githubusercontent.com/pret/pokecrystal/master/data/pokemon/base_stats"
CSV_FILES = ["pokemon_species", "pokemon_egg_groups", "pokemon_moves", "pokemon", "moves"]
EGG_METHOD = 2
EGG_DITTO, EGG_NONE = 13, 15
# PokeAPI egg group id (= Crystal's EGG_*) -> constant of constants/breeding_constants.asm
EGG_NAMES = {1: "EGG_MONSTER", 2: "EGG_WATER_1", 3: "EGG_BUG", 4: "EGG_FLYING", 5: "EGG_GROUND",
             6: "EGG_FAIRY", 7: "EGG_PLANT", 8: "EGG_HUMANSHAPE", 9: "EGG_WATER_3",
             10: "EGG_MINERAL", 11: "EGG_INDETERMINATE", 12: "EGG_WATER_2", 13: "EGG_DITTO",
             14: "EGG_DRAGON", 15: "EGG_NONE"}
# PokeAPI gender_rate (eighths of females, -1 genderless) -> constant
GENDER_NAMES = {-1: "GENDER_UNKNOWN", 0: "GENDER_F0", 1: "GENDER_F12_5", 2: "GENDER_F25",
                4: "GENDER_F50", 6: "GENDER_F75", 8: "GENDER_F100"}
GENDER_VALUE = {"GENDER_UNKNOWN": 0xFF, "GENDER_F0": 0x00, "GENDER_F12_5": 0x1F, "GENDER_F25": 0x3F,
                "GENDER_F50": 0x7F, "GENDER_F75": 0xBF, "GENDER_F100": 0xFE}


def fetch(url, dst):
    if not dst.exists() or dst.stat().st_size == 0:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    return dst


def read(csv_dir, name):
    path = fetch(POKEAPI.format(name), csv_dir / f"{name}.csv")
    return list(csv.DictReader(open(path, encoding="utf-8")))


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def crystal_stats(csv_dir):
    """national number -> (gender constant, egg cycles, sorted egg group ids) from pokecrystal."""
    index = fetch(CRYSTAL + ".asm", csv_dir / "pokecrystal" / "base_stats.asm").read_text()
    names = re.findall(r'^INCLUDE "data/pokemon/base_stats/(\w+)\.asm"', index, re.M)
    group_id = {v: k for k, v in EGG_NAMES.items()}
    with ThreadPoolExecutor(8) as ex:
        texts = list(ex.map(lambda n: fetch(f"{CRYSTAL}/{n}.asm", csv_dir / "pokecrystal" / f"{n}.asm").read_text(),
                            names))
    out = {}
    for n, text in enumerate(texts, 1):
        gender = re.search(r"^\tdb (GENDER_\w+) ; gender ratio", text, re.M).group(1)
        cycles = int(re.search(r"^\tdb (\d+) ; step cycles to hatch", text, re.M).group(1))
        g1, g2 = re.search(r"^\tdn (EGG_\w+), (EGG_\w+) ; egg groups", text, re.M).groups()
        out[n] = (gender, cycles, sorted({group_id[g1], group_id[g2]}))
    return out


def main():
    csv_dir = Path(sys.argv[1])
    csv_dir.mkdir(parents=True, exist_ok=True)
    species = {int(r["id"]): r for r in read(csv_dir, "pokemon_species")}
    groups = {}
    for r in read(csv_dir, "pokemon_egg_groups"):
        groups.setdefault(int(r["species_id"]), set()).add(int(r["egg_group_id"]))
    pokemon_id = {int(r["species_id"]): int(r["id"]) for r in read(csv_dir, "pokemon") if r["is_default"] == "1"}

    dex = re.findall(r"^\tconst DEX_(\w+)\s*; (\d+)$", (ROOT / "constants/pokedex_constants.asm").read_text(), re.M)
    national = national_ids()
    assert len(dex) == len(national), (len(dex), len(national))
    const_of = {nat: c for (c, _), nat in zip(dex, national)}
    in_rom = set(national)

    # PokeAPI move id -> constant of the moves that exist in the ROM (ids 1-165 are Gen 1's)
    consts = re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", (ROOT / "constants/move_constants.asm").read_text(), re.M)
    move_of = {int(h, 16): c for c, h in consts if int(h, 16) <= 165}
    api_id = {r["identifier"]: int(r["id"]) for r in read(csv_dir, "moves")}
    for const, _, ident, *_ in NEW_MOVES:
        move_of[api_id[ident]] = const

    egg_rows = {}
    for r in read(csv_dir, "pokemon_moves"):
        if int(r["pokemon_move_method_id"]) == EGG_METHOD:
            egg_rows.setdefault(int(r["pokemon_id"]), []).append((int(r["version_group_id"]), int(r["move_id"])))

    def root_of(nat):
        while species[nat]["evolves_from_species_id"]:
            nat = int(species[nat]["evolves_from_species_id"])
            assert nat in in_rom, f"{species[nat]['identifier']} is not in the ROM"
        return nat

    def egg_moves(nat):
        """Egg moves of the latest game that has any, kept if the ROM has the move."""
        rows = egg_rows.get(pokemon_id[nat], [])
        for vg in VERSION_GROUPS:
            ids = sorted({m for g, m in rows if g == vg})
            if ids:
                kept = [move_of[m] for m in ids if m in move_of]
                dropped = [m for m in ids if m not in move_of]
                return kept, len(dropped)
        return [], 0

    crystal = crystal_stats(csv_dir)
    gender_l, groups_l, cycles_l, egg_l, moves_l = [], [], [], [], []
    diffs, dropped_total, lists = [], 0, {}
    for nat in national:
        sp = species[nat]
        ident, const = sp["identifier"], const_of[nat]
        gname = GENDER_NAMES[int(sp["gender_rate"])]
        gids = sorted(groups[nat])
        g1, g2 = gids[0], gids[-1]
        cycles = int(sp["hatch_counter"])
        breeds = EGG_NONE not in gids and EGG_DITTO not in gids
        egg = const_of[root_of(nat)] if breeds else "0"
        gender_l.append(f"\tdb {gname:<14s} ; {ident}")
        groups_l.append(f"\tdn {EGG_NAMES[g1]}, {EGG_NAMES[g2]} ; {ident}")
        cycles_l.append(f"\tdb {cycles:3d} ; {ident}")
        egg_l.append(f"\tdb {egg:<10s} ; {ident}")
        label = "NoEggMoves"
        if root_of(nat) == nat:  # the species an egg hatches as
            mv, dropped = egg_moves(nat)
            dropped_total += dropped
            if mv:
                label = f"{camel(const)}EggMoves"
                lists[label] = (ident, mv)
        moves_l.append(f"\tdw {label:<20s} ; {ident}")
        if nat in crystal:
            cg, cc, cgroups = crystal[nat]
            what = []
            if GENDER_VALUE[cg] != GENDER_VALUE[gname]:
                what.append(f"gender {cg} -> {gname}")
            if cc != cycles:
                what.append(f"cycles {cc} -> {cycles}")
            if cgroups != gids:
                what.append("groups " + "/".join(EGG_NAMES[g][4:] for g in cgroups) + " -> "
                            + "/".join(EGG_NAMES[g][4:] for g in gids))
            if what:
                diffs.append(f"  {ident:<12s} " + ", ".join(what))

    out = [
        "; Breeding data of each species, in Pokédex order (Day Care, Batch 6).",
        "; Generated by tools/gx/gen_breeding.py from PokeAPI (latest values): do not edit by hand.",
        "; See docs/breeding.md. Included by the section \"Breeding Data\" of main.asm.",
        "",
        "; female if (Attack DV << 4 | Speed DV) <= the value; GENDER_UNKNOWN: genderless",
        "BaseGender::", "\ttable_width 1", *gender_l, "\tassert_table_length NUM_POKEMON", "",
        "; group 1 in the high nibble, group 2 in the low one (the same twice when there is one)",
        "BaseEggGroups::", "\ttable_width 1", *groups_l, "\tassert_table_length NUM_POKEMON", "",
        "; one cycle is 256 steps",
        "BaseEggCycles::", "\ttable_width 1", *cycles_l, "\tassert_table_length NUM_POKEMON", "",
        "; species index of the egg (lowest stage), 0 if the species does not breed",
        "EggSpecies::", "\ttable_width 1", *egg_l, "\tassert_table_length NUM_POKEMON", "",
        "; db move..., -1: moves a father passes down (only those the ROM has)",
        "EggMovePointers::", "\ttable_width 2", *moves_l, "\tassert_table_length NUM_POKEMON", "",
        "NoEggMoves:", "\tdb -1", "",
    ]
    for label, (ident, mv) in lists.items():
        out.append(f"{label}: ; {ident}")
        out.append("\tdb " + ", ".join(mv) + ", -1")
        out.append("")
    (ROOT / "data/pokemon/breeding.asm").write_text("\n".join(out))

    print(f"data/pokemon/breeding.asm: {len(national)} species, {len(lists)} egg move lists, "
          f"{dropped_total} egg moves left out (not in the ROM)")
    print(f"Differences from pokecrystal ({len(diffs)} of {sum(1 for n in national if n in crystal)} Gen 1-2 species):")
    print("\n".join(diffs))


if __name__ == "__main__":
    main()
