#!/usr/bin/env python3
"""Rewrite power / type / accuracy / PP in data/moves/moves.asm with the latest
values from PokeAPI's moves.csv. Gen 1 move ids (1-165) match PokeAPI ids.

Usage: update_moves.py <pokeapi csv dir>
"""
import csv
import re
import sys
from pathlib import Path

TYPES = {
    1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND",
    6: "ROCK", 7: "BUG", 8: "GHOST", 9: "STEEL", 10: "FIRE", 11: "WATER",
    12: "GRASS", 13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE", 16: "DRAGON",
    17: "DARK", 18: "FAIRY",
}

def main():
    csv_dir = Path(sys.argv[1])
    latest = {int(r["id"]): r for r in csv.DictReader(open(csv_dir / "moves.csv"))}

    asm = Path(__file__).resolve().parents[2] / "data/moves/moves.asm"
    line_re = re.compile(
        r"^(\tmove )(\w+),(\s*)(\w+),(\s*)(\d+), (\w+),(\s*)(\d+),\s*(\d+)(.*)$")
    out, move_id, changes = [], 0, []
    for line in asm.read_text().splitlines():
        m = line_re.match(line)
        if not m:
            out.append(line)
            continue
        move_id += 1
        pre, name, s1, effect, s2, power, mtype, s3, acc, pp, rest = m.groups()
        r = latest[move_id]
        new_power = power
        # Fixed-damage / OHKO moves keep their placeholder power (0 or 1).
        if r["power"] and int(power) > 1:
            new_power = r["power"]
        new_type = TYPES[int(r["type_id"])]
        new_acc = r["accuracy"] or acc  # null = never misses: keep the old value
        new_pp = r["pp"] or pp
        if (new_power, new_type, new_acc, new_pp) != (power, mtype, acc, pp):
            changes.append(f"{name}: {power}/{mtype}/{acc}/{pp} -> "
                           f"{new_power}/{new_type}/{new_acc}/{new_pp}")
        out.append(f"{pre}{name},{s1}{effect},{s2}{int(new_power):3d}, "
                   f"{new_type + ',':13s}{int(new_acc):3d}, {int(new_pp):2d}{rest}")
    assert move_id == 165, move_id
    asm.write_text("\n".join(out) + "\n")
    print("\n".join(changes))
    print(len(changes), "moves changed")


if __name__ == "__main__":
    main()
