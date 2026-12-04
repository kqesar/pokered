#!/usr/bin/env python3
"""Make the base stats and types of every species the current (modern) ones (B10.6c, docs/types.md).

Rewrites, in each data/pokemon/base_stats/<species>.asm of the GX dex, the five base stats (HP, Attack,
Defense, Speed, Special) and the `db TYPE, TYPE ; type` line. The Special slot is the modern Sp. Atk: under the
GEN 1 rules (and in a link battle) that one stat is the only Special, as it always was in this hack
(docs/special-split.md); the modern Sp. Def stays in data/pokemon/base_special_defense.asm
(tools/gx/gen_spdef.py). Catch rate, base exp, growth rate, moves and TM/HM lists are not touched.

Source: PokeAPI's `pokemon_stats.csv` / `pokemon_types.csv` / `pokemon.csv`, read at the commit POKEAPI_REF
of gen_ev_yields.py (the same pin as the EV yields), so a re-run gives the same files on any day. Idempotent.
The files are downloaded into the given folder; a second run needs no network.

Usage: python -I tools/gx/gen_modern_stats.py <csv dir>
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_ev_yields import read  # noqa: E402  (the pinned PokeAPI download)
from gx_dex import national_ids  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TYPES = {1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND", 6: "ROCK", 7: "BUG", 8: "GHOST",
         9: "STEEL", 10: "FIRE", 11: "WATER", 12: "GRASS", 13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE",
         16: "DRAGON", 17: "DARK", 18: "FAIRY"}  # PokeAPI type id -> GX constant
STAT_IDS = [1, 2, 3, 6, 4]  # HP, Attack, Defense, Speed, Special (= Sp. Atk)
STATS_RE = re.compile(r"\tdb\s+\d+,\s*\d+,\s*\d+,\s*\d+,\s*\d+\n")
TYPES_RE = re.compile(r"\tdb \w+, \w+ ; type\n")


def main():
    csv_dir = Path(sys.argv[1])
    csv_dir.mkdir(parents=True, exist_ok=True)
    pokemon_id = {}
    for r in read(csv_dir, "pokemon"):
        if r["is_default"] == "1":
            pokemon_id[int(r["species_id"])] = int(r["id"])
    stat = {(int(r["pokemon_id"]), int(r["stat_id"])): int(r["base_stat"]) for r in read(csv_dir, "pokemon_stats")}
    types = {}
    for r in read(csv_dir, "pokemon_types"):
        types.setdefault(int(r["pokemon_id"]), {})[int(r["slot"])] = int(r["type_id"])
    files = re.findall(r"base_stats/(\w+)\.asm", (ROOT / "data/pokemon/base_stats.asm").read_text())
    changed = 0
    for path, nat in zip(files, national_ids()):
        p = pokemon_id[nat]
        t = types[p]
        new_types = f"\tdb {TYPES[t[1]]}, {TYPES[t.get(2, t[1])]} ; type\n"
        new_stats = "\tdb " + ", ".join(f"{stat[(p, s)]:3d}" for s in STAT_IDS) + "\n"
        f = ROOT / f"data/pokemon/base_stats/{path}.asm"
        old = f.read_text()
        text = STATS_RE.sub(new_stats, old, count=1)
        text = TYPES_RE.sub(new_types, text, count=1)
        if text != old:
            f.write_text(text)
            changed += 1
    print(changed, "files changed of", len(files))


if __name__ == "__main__":
    main()
