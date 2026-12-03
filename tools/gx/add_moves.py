#!/usr/bin/env python3
"""Append the GX moves (after STRUGGLE) to every move table, with their latest
power / type / accuracy / PP from PokeAPI. Animation and sound are borrowed from
a Gen 1 move. Run once; it refuses to run twice.

Note (B5.3): the names, Pokédex categories and Pokédex texts these data files hold were translated to
French by hand afterwards (the tables below are the English source). Regenerating would bring the English
back: the tables are one-shot and the generated files are now hand-maintained.

Usage: add_moves.py <pokeapi csv dir>
"""
import csv
import re
import sys
from pathlib import Path

from update_moves import TYPES  # noqa: E402  (same folder)

# CONST, displayed name, PokeAPI identifier, Gen 1 effect, borrowed anim/sfx (move)
NEW_MOVES = [
    ("CRUNCH",       "CRUNCH",       "crunch",         "DEFENSE_DOWN_SIDE_EFFECT", "BITE"),
    ("DARK_PULSE",   "DARK PULSE",   "dark-pulse",     "FLINCH_SIDE_EFFECT2",      "NIGHT_SHADE"),
    ("NIGHT_SLASH",  "NIGHT SLASH",  "night-slash",    "NO_ADDITIONAL_EFFECT",     "SLASH"),
    ("FEINT_ATTACK", "FEINT ATTACK", "feint-attack",   "SWIFT_EFFECT",             "QUICK_ATTACK"),
    ("IRON_TAIL",    "IRON TAIL",    "iron-tail",      "DEFENSE_DOWN_SIDE_EFFECT", "SLAM"),
    ("METAL_CLAW",   "METAL CLAW",   "metal-claw",     "NO_ADDITIONAL_EFFECT",     "SCRATCH"),
    ("IRON_HEAD",    "IRON HEAD",    "iron-head",      "FLINCH_SIDE_EFFECT2",      "HEADBUTT"),
    ("FLASH_CANNON", "FLASH CANNON", "flash-cannon",   "SPECIAL_DOWN_SIDE_EFFECT", "AURORA_BEAM"),
    ("METEOR_MASH",  "METEOR MASH",  "meteor-mash",    "NO_ADDITIONAL_EFFECT",     "MEGA_PUNCH"),
    ("MOONBLAST",    "MOONBLAST",    "moonblast",      "NO_ADDITIONAL_EFFECT",     "FLASH"),
    ("DAZZLING_GLEAM", "DAZZLE GLEAM", "dazzling-gleam", "NO_ADDITIONAL_EFFECT",   "SWIFT"),
    ("PLAY_ROUGH",   "PLAY ROUGH",   "play-rough",     "NO_ADDITIONAL_EFFECT",     "THRASH"),
    ("DRAINING_KISS", "DRAIN KISS",  "draining-kiss",  "DRAIN_HP_EFFECT",          "ABSORB"),
    ("CHARM",        "CHARM",        "charm",          "ATTACK_DOWN2_EFFECT",      "LOVELY_KISS"),
    ("SWEET_KISS",   "SWEET KISS",   "sweet-kiss",     "CONFUSION_EFFECT",         "LOVELY_KISS"),
    ("FAIRY_WIND",   "FAIRY WIND",   "fairy-wind",     "NO_ADDITIONAL_EFFECT",     "GUST"),
    ("DRAGON_CLAW",  "DRAGON CLAW",  "dragon-claw",    "NO_ADDITIONAL_EFFECT",     "SLASH"),
    ("OUTRAGE",      "OUTRAGE",      "outrage",        "THRASH_PETAL_DANCE_EFFECT", "THRASH"),
    ("DRAGON_PULSE", "DRAGON PULSE", "dragon-pulse",   "NO_ADDITIONAL_EFFECT",     "DRAGON_RAGE"),
    ("DRAGONBREATH", "DRAGONBREATH", "dragon-breath",  "PARALYZE_SIDE_EFFECT2",    "DRAGON_RAGE"),
    ("SHADOW_BALL",  "SHADOW BALL",  "shadow-ball",    "SPECIAL_DOWN_SIDE_EFFECT", "NIGHT_SHADE"),
    ("SHADOW_CLAW",  "SHADOW CLAW",  "shadow-claw",    "NO_ADDITIONAL_EFFECT",     "SLASH"),
    ("X_SCISSOR",    "X-SCISSOR",    "x-scissor",      "NO_ADDITIONAL_EFFECT",     "SLASH"),
    ("ZEN_HEADBUTT", "ZEN HEADBUTT", "zen-headbutt",   "FLINCH_SIDE_EFFECT2",      "HEADBUTT"),
    # B5.10: added by hand, not by main() (their power comes from the happiness,
    # engine/pokemon/happiness.asm; the table holds 1: "---" in the info box)
    ("RETURN",       "RETURN",       "return",         "NO_ADDITIONAL_EFFECT",     "TACKLE"),
    ("FRUSTRATION",  "FRUSTRATION",  "frustration",    "NO_ADDITIONAL_EFFECT",     "THRASH"),
    # B8.3: added by hand too. The table holds Normal; the type comes from the DVs when the move
    # is loaded (engine/pokemon/happiness.asm), the power (60) is the data's
    ("HIDDEN_POWER", "PUISS. CACHEE", "hidden-power",  "NO_ADDITIONAL_EFFECT",     "CONVERSION"),
    # B9.12: added by add_weather_moves.py, not by main() (B9.13 gave the four weather moves WEATHER_EFFECT,
    # B9.14 gave ATTRACTION ATTRACT_EFFECT; docs/batch9-abilities-complete.md "The five new moves")
    ("RAIN_DANCE",   "DANSE PLUIE",  "rain-dance",     "WEATHER_EFFECT",           "MIST"),
    ("SUNNY_DAY",    "ZENITH",       "sunny-day",      "WEATHER_EFFECT",           "GROWTH"),
    ("SANDSTORM",    "TEMPETESABLE", "sandstorm",      "WEATHER_EFFECT",           "SAND_ATTACK"),
    ("SNOWSCAPE",    "CHUTE NEIGE",  "snowscape",      "WEATHER_EFFECT",           "HAZE"),
    ("ATTRACT",      "ATTRACTION",   "attract",        "ATTRACT_EFFECT",            "LOVELY_KISS"),
]
HIGH_CRIT = ["NIGHT_SLASH", "SHADOW_CLAW"]
LAST_ONE_SHOT = 27  # main() adds the first 27 (CRUNCH..HIDDEN_POWER); the B9.12 moves come from add_weather_moves.py

ROOT = Path(__file__).resolve().parents[2]


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


def insert_before(path, marker, text):
    p = ROOT / path
    s = p.read_text()
    assert s.count(marker) == 1, (path, marker)
    p.write_text(s.replace(marker, text + marker))


def main():
    rows = {r["identifier"]: r for r in csv.DictReader(open(Path(sys.argv[1]) / "moves.csv"))}
    consts = (ROOT / "constants/move_constants.asm").read_text()
    assert "CRUNCH" not in consts, "already applied"

    # anim / sfx lines of the borrowed moves
    anim_lines = re.findall(r"^\tdw (\w+)$", (ROOT / "data/moves/animations.asm").read_text(), re.M)
    sfx_lines = re.findall(r"^\tdb (SFX_\w+,\s*\$\w+, \$\w+) ; (\w+)$", (ROOT / "data/moves/sfx.asm").read_text(), re.M)
    sfx = {name: data for data, name in sfx_lines}
    move_ids = re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", consts, re.M)
    move_index = {name: int(h, 16) for name, h in move_ids}

    c_lines, n_lines, d_lines, a_lines, s_lines = [], [], [], [], []
    next_id = move_index["STRUGGLE"] + 1
    for const, name, ident, effect, borrow in NEW_MOVES[:LAST_ONE_SHOT]:
        r = rows[ident]
        power = int(r["power"] or 0)
        acc = int(r["accuracy"] or 100)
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
    insert_before("data/battle/critical_hit_moves.asm", "\tdb -1 ; end",
                  "".join(f"\tdb {m}\n" for m in HIGH_CRIT))
    print(len(NEW_MOVES), "moves added, last id", hex(next_id - 1))


if __name__ == "__main__":
    main()
