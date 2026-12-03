#!/usr/bin/env python3
"""Generate data/pokemon/mega_weights.asm (B9.12, docs/batch9-abilities-complete.md "Weight and Low Kick"):
the weight of each Mega Evolution form in 0.1 kg, one word per MEGA_* constant, from PokeAPI `pokemon.csv` (the `-mega`
forms, pinned at the commit of gen_abilities.py). The weight of a species is not here: the Pokédex entries hold it
(data/pokemon/dex_entries.asm, the same unit). GetSpeciesWeight (engine/pokemon/weight.asm) reads both.

Usage: python -I tools/gx/gen_mega_weights.py <csv dir>   (missing CSV files are downloaded, a second run needs no network)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_abilities import HEADER, read  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def identifier(const):
    """MEGA_VENUSAUR -> venusaur-mega, MEGA_CHARIZARD_X -> charizard-mega-x."""
    parts = const.removeprefix("MEGA_").lower().split("_")
    if parts[-1] in ("x", "y"):
        return "-".join(parts[:-1] + ["mega", parts[-1]])
    return "-".join(parts + ["mega"])


def main():
    csv_dir = Path(sys.argv[1])
    weight = {r["identifier"]: int(r["weight"]) for r in read(csv_dir, "pokemon")}
    forms = re.findall(r"^\tconst (MEGA_\w+)\s*; \d+", (ROOT / "constants/mega_constants.asm").read_text(), re.M)
    out = [(HEADER % "pokemon.csv, the -mega forms").replace("gen_abilities.py", "gen_mega_weights.py"), "\n",
           "; MegaWeights: entry (MEGA_* - 1), the weight of a Mega Evolution form in 0.1 kg (a word, like the Pokédex\n"
           "; entries). GetSpeciesWeight answers it for a Pokémon that is Mega Evolved.\n",
           "MegaWeights::\n\ttable_width 2, MegaWeights\n"]
    for f in forms:
        out.append(f"\tdw {weight[identifier(f)]:5d} ; {f}\n")
    out.append("\tassert_table_length NUM_MEGA_FORMS\n")
    (ROOT / "data/pokemon/mega_weights.asm").write_text("".join(out))
    print(len(forms), "Mega weights")


if __name__ == "__main__":
    main()
