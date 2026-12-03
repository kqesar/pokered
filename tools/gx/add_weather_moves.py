#!/usr/bin/env python3
"""B9.12: append the five moves $C1-$C5 (DANSE PLUIE, ZENITH, TEMPETESABLE, CHUTE NEIGE, ATTRACTION) to every move
table, with their power / type / accuracy / PP from PokeAPI, and the level-up entries the latest games teach by level
(docs/batch9-abilities-complete.md "The five new moves", "How the player learns them").

Like add_moves.py it is a one-shot (it refuses to run twice). Run it, then regenerate what is derived from the move
list: gen_move_split.py (SpecialMoveFlags), gen_tutor.py (tutor prices and compatibility), gen_abilities.py (MoveFlags).

  - constants/move_constants.asm, data/moves/{names,moves,animations,sfx}.asm: the 5 rows. The effect is the placeholder
    SPLASH_EFFECT (B9.13 gives the weather moves WEATHER_EFFECT, B9.14 gives ATTRACTION ATTRACT_EFFECT), the animation
    and sound are borrowed from a Gen 1 move (it is tinted by the move's type like every borrowed animation).
  - data/pokemon/evos_moves.asm: 36 level-up entries, in level order (the Move Reminder relies on it). A species
    learns a move by level when Scarlet / Violet (PokeAPI version group 25) say so; ONIX and STEELIX are not in
    Scarlet / Violet, so Sword / Shield (20) decide for them.

Usage: add_weather_moves.py <pokeapi csv dir>   (pokemon_moves.csv, moves.csv; missing files are downloaded)
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_moves import NEW_MOVES  # noqa: E402
from gen_abilities import read  # noqa: E402  (downloads a missing CSV of the pinned PokeAPI commit)
from update_moves import TYPES  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WEATHER = [m for m in NEW_MOVES if m[0] in ("RAIN_DANCE", "SUNNY_DAY", "SANDSTORM", "SNOWSCAPE", "ATTRACT")]
SV, SWSH, LEVEL_UP = 25, 20, 1


def insert_before(path, marker, text):
    p = ROOT / path
    s = p.read_text()
    assert s.count(marker) == 1, (path, marker)
    p.write_text(s.replace(marker, text + marker))


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def learnset_levels(csv_dir):
    """{(species constant, move constant): level} of the 5 moves, from the pinned PokeAPI data."""
    pokemon_id = {r["identifier"]: int(r["id"]) for r in read(csv_dir, "pokemon") if r["is_default"] == "1"}
    move_id = {ident: const for const, _, ident, *_ in WEATHER for ident in [ident]}
    mid = {int(r["id"]): r["identifier"] for r in read(csv_dir, "moves")}
    wanted = {int(r["id"]): move_id[r["identifier"]] for r in read(csv_dir, "moves") if r["identifier"] in move_id}
    by_group = {SV: {}, SWSH: {}}
    for r in read(csv_dir, "pokemon_moves"):
        group = int(r["version_group_id"])
        if group in by_group and r["pokemon_move_method_id"] == str(LEVEL_UP) and int(r["move_id"]) in wanted:
            by_group[group][(int(r["pokemon_id"]), wanted[int(r["move_id"])])] = int(r["level"])
    text = (ROOT / "constants/pokemon_constants.asm").read_text()
    species = [n for n, _ in re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]{2})$", text, re.M) if n != "NO_MON"]
    out = {}
    for name in species:
        pid = pokemon_id.get(name.lower().replace("_", "-"))
        if not pid:
            continue
        for const in wanted.values():
            level = by_group[SV].get((pid, const))
            if level is None and name in ("ONIX", "STEELIX"):
                level = by_group[SWSH].get((pid, const))
            if level is not None:
                out[(name, const)] = level
    return out


def main():
    csv_dir = Path(sys.argv[1])
    consts = (ROOT / "constants/move_constants.asm").read_text()
    assert "RAIN_DANCE" not in consts, "already applied"
    rows = {r["identifier"]: r for r in read(csv_dir, "moves")}
    anim_lines = re.findall(r"^\tdw (\w+)(?: ; \w+)?$", (ROOT / "data/moves/animations.asm").read_text(), re.M)
    sfx_lines = re.findall(r"^\tdb (SFX_\w+,\s*\$\w+, \$\w+) ; (\w+)$", (ROOT / "data/moves/sfx.asm").read_text(), re.M)
    sfx = {name: data for data, name in sfx_lines}
    move_index = {name: int(h, 16) for name, h in re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", consts, re.M)}

    c_lines, n_lines, d_lines, a_lines, s_lines = [], [], [], [], []
    next_id = move_index["HIDDEN_POWER"] + 1
    for const, name, ident, effect, borrow in WEATHER:
        r = rows[ident]
        power = int(r["power"] or 0)
        acc = int(r["accuracy"] or 100)  # null = never misses: 100, the rule of update_moves.py
        c_lines.append(f"\tconst {const:12s} ; {next_id:02x}\n")
        n_lines.append(f'\tli "{name}"\n')
        d_lines.append(f"\tmove {const + ',':13s} {effect + ',':27s} {power:3d}, "
                       f"{TYPES[int(r['type_id'])] + ',':13s}{acc:3d}, {int(r['pp']):2d}\n")
        a_lines.append(f"\tdw {anim_lines[move_index[borrow] - 1]} ; {const}\n")
        s_lines.append(f"\tdb {sfx[borrow]} ; {const}\n")
        next_id += 1

    insert_before("constants/move_constants.asm", "DEF NUM_ATTACKS EQU", "".join(c_lines))
    insert_before("data/moves/names.asm", "\tassert_list_length NUM_ATTACKS", "".join(n_lines))
    insert_before("data/moves/moves.asm", "\tassert_table_length NUM_ATTACKS", "".join(d_lines))
    insert_before("data/moves/animations.asm", "\tassert_table_length NUM_ATTACKS", "".join(a_lines))
    insert_before("data/moves/sfx.asm", "\tassert_table_length NUM_ATTACKS", "".join(s_lines))

    # level-up entries: after the last entry of the species with a lower level (stable, in level order)
    levels = learnset_levels(csv_dir)
    p = ROOT / "data/pokemon/evos_moves.asm"
    lines = p.read_text().split("\n")
    added = 0
    by_species = {}
    for (species, const), level in levels.items():
        by_species.setdefault(species, []).append((level, const))
    for species, entries in by_species.items():
        label = camel(species) + "EvosMoves:"
        i = lines.index(label)
        j = i + 1
        while lines[j] != "; Learnset":
            j += 1
        j += 1
        for level, const in sorted(entries):
            while lines[j].startswith("\tdb ") and not lines[j].startswith("\tdb 0") \
                    and int(lines[j].split()[1].rstrip(",")) <= level:
                j += 1
            lines.insert(j, f"\tdb {level}, {const}")
            j += 1
            added += 1
    p.write_text("\n".join(lines))
    print(len(WEATHER), "moves added, last id", hex(next_id - 1), "-", added, "level-up entries")


if __name__ == "__main__":
    main()
