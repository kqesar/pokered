#!/usr/bin/env python3
"""Lot 13c: the 70 Crystal moves ($101-$146) as rows, names, move flags and split bits.

Power / type / accuracy / PP: the latest games' values (PokeAPI moves.csv), as GX did for the Kanto moves
(docs/battle-rules.md); a row's first byte is an existing animation (the closest GX one, docs/johto-moves.md);
the effect is a GX effect (existing ones where the Gen 1 engine has the same behaviour, new ones in
constants/move_effect_constants.asm). The French names are the plan's table (docs/save-v6-plan.md, "The 70 new
moves": pokecrystal-mobile-fra).

Writes data/moves/new_moves.asm, new_names.asm, new_flags.asm, new_special_flags.asm.
Usage: gen_johto_moves.py <pokeapi csv dir>      (e.g. /var/tmp/gx/lot13/csv)
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from update_moves import TYPES  # noqa: E402
import ability_data as D  # noqa: E402

# const, PokeAPI identifier, effect, animation (an existing move's)
MOVES = [
    ("SKETCH", "sketch", "SKETCH_EFFECT", "MIMIC"),
    ("TRIPLE_KICK", "triple-kick", "TRIPLE_KICK_EFFECT", "DOUBLE_KICK"),
    ("THIEF", "thief", "THIEF_EFFECT", "SLASH"),
    ("SPIDER_WEB", "spider-web", "TRAP_EFFECT", "STRING_SHOT"),
    ("MIND_READER", "mind-reader", "LOCK_ON_EFFECT", "KINESIS"),
    ("NIGHTMARE", "nightmare", "NIGHTMARE_EFFECT", "NIGHT_SHADE"),
    ("FLAME_WHEEL", "flame-wheel", "BURN_SIDE_EFFECT1", "FIRE_SPIN"),
    ("SNORE", "snore", "SNORE_EFFECT", "SUPERSONIC"),
    ("CURSE", "curse", "CURSE_EFFECT", "SCREECH"),
    ("FLAIL", "flail", "FLAIL_EFFECT", "THRASH"),
    ("CONVERSION2", "conversion-2", "CONVERSION2_EFFECT", "CONVERSION"),
    ("AEROBLAST", "aeroblast", "NO_ADDITIONAL_EFFECT", "GUST"),
    ("COTTON_SPORE", "cotton-spore", "SPEED_DOWN2_EFFECT", "STUN_SPORE"),
    ("REVERSAL", "reversal", "FLAIL_EFFECT", "LOW_KICK"),
    ("SPITE", "spite", "SPITE_EFFECT", "CONFUSE_RAY"),
    ("POWDER_SNOW", "powder-snow", "FREEZE_SIDE_EFFECT1", "BLIZZARD"),
    ("PROTECT", "protect", "PROTECT_EFFECT", "BARRIER"),
    ("MACH_PUNCH", "mach-punch", "NO_ADDITIONAL_EFFECT", "COMET_PUNCH"),
    ("SCARY_FACE", "scary-face", "SPEED_DOWN2_EFFECT", "LEER"),
    ("BELLY_DRUM", "belly-drum", "BELLY_DRUM_EFFECT", "SWORDS_DANCE"),
    ("SLUDGE_BOMB", "sludge-bomb", "POISON_SIDE_EFFECT2", "SLUDGE"),
    ("MUD_SLAP", "mud-slap", "MUD_SLAP_EFFECT", "SAND_ATTACK"),
    ("OCTAZOOKA", "octazooka", "OCTAZOOKA_EFFECT", "WATER_GUN"),
    ("SPIKES", "spikes", "SPIKES_EFFECT", "SPIKE_CANNON"),
    ("ZAP_CANNON", "zap-cannon", "PARALYZE_100_EFFECT", "THUNDER"),
    ("FORESIGHT", "foresight", "FORESIGHT_EFFECT", "KINESIS"),
    ("DESTINY_BOND", "destiny-bond", "DESTINY_BOND_EFFECT", "NIGHT_SHADE"),
    ("PERISH_SONG", "perish-song", "PERISH_SONG_EFFECT", "SING"),
    ("ICY_WIND", "icy-wind", "SPEED_DOWN_SIDE_EFFECT", "AURORA_BEAM"),
    ("DETECT", "detect", "PROTECT_EFFECT", "BARRIER"),
    ("BONE_RUSH", "bone-rush", "TWO_TO_FIVE_ATTACKS_EFFECT", "BONEMERANG"),
    ("LOCK_ON", "lock-on", "LOCK_ON_EFFECT", "KINESIS"),
    ("GIGA_DRAIN", "giga-drain", "DRAIN_HP_EFFECT", "MEGA_DRAIN"),
    ("ENDURE", "endure", "ENDURE_EFFECT", "DEFENSE_CURL"),
    ("ROLLOUT", "rollout", "ROLLOUT_EFFECT", "ROLLING_KICK"),
    ("FALSE_SWIPE", "false-swipe", "FALSE_SWIPE_EFFECT", "SLASH"),
    ("SWAGGER", "swagger", "SWAGGER_EFFECT", "SWORDS_DANCE"),
    ("MILK_DRINK", "milk-drink", "HEAL_EFFECT", "SOFTBOILED"),
    ("SPARK", "spark", "PARALYZE_SIDE_EFFECT2", "THUNDERSHOCK"),
    ("FURY_CUTTER", "fury-cutter", "FURY_CUTTER_EFFECT", "CUT"),
    ("STEEL_WING", "steel-wing", "DEFENSE_UP_SIDE_EFFECT", "WING_ATTACK"),
    ("MEAN_LOOK", "mean-look", "TRAP_EFFECT", "LEER"),
    ("SLEEP_TALK", "sleep-talk", "SLEEP_TALK_EFFECT", "REST"),
    ("HEAL_BELL", "heal-bell", "HEAL_BELL_EFFECT", "SUPERSONIC"),
    ("PRESENT", "present", "PRESENT_EFFECT", "EGG_BOMB"),
    ("SAFEGUARD", "safeguard", "SAFEGUARD_EFFECT", "LIGHT_SCREEN"),
    ("PAIN_SPLIT", "pain-split", "PAIN_SPLIT_EFFECT", "CONFUSE_RAY"),
    ("SACRED_FIRE", "sacred-fire", "BURN_SIDE_EFFECT2", "FIRE_BLAST"),
    ("MAGNITUDE", "magnitude", "MAGNITUDE_EFFECT", "EARTHQUAKE"),
    ("DYNAMICPUNCH", "dynamic-punch", "CONFUSION_100_EFFECT", "MEGA_PUNCH"),
    ("MEGAHORN", "megahorn", "NO_ADDITIONAL_EFFECT", "HORN_ATTACK"),
    ("BATON_PASS", "baton-pass", "BATON_PASS_EFFECT", "AGILITY"),
    ("ENCORE", "encore", "ENCORE_EFFECT", "DISABLE"),
    ("PURSUIT", "pursuit", "PURSUIT_EFFECT", "QUICK_ATTACK"),
    ("RAPID_SPIN", "rapid-spin", "RAPID_SPIN_EFFECT", "TACKLE"),
    ("SWEET_SCENT", "sweet-scent", "EVASION_DOWN1_EFFECT", "POISONPOWDER"),
    ("VITAL_THROW", "vital-throw", "SWIFT_EFFECT", "SEISMIC_TOSS"),
    ("MORNING_SUN", "morning-sun", "DAY_HEAL_EFFECT", "RECOVER"),
    ("SYNTHESIS", "synthesis", "DAY_HEAL_EFFECT", "RECOVER"),
    ("MOONLIGHT", "moonlight", "DAY_HEAL_EFFECT", "RECOVER"),
    ("CROSS_CHOP", "cross-chop", "NO_ADDITIONAL_EFFECT", "KARATE_CHOP"),
    ("TWISTER", "twister", "FLINCH_SIDE_EFFECT1", "GUST"),
    ("MIRROR_COAT", "mirror-coat", "MIRROR_COAT_EFFECT", "REFLECT"),
    ("PSYCH_UP", "psych-up", "PSYCH_UP_EFFECT", "AMNESIA"),
    ("EXTREMESPEED", "extreme-speed", "NO_ADDITIONAL_EFFECT", "QUICK_ATTACK"),
    ("ANCIENTPOWER", "ancient-power", "ALL_UP_SIDE_EFFECT", "ROCK_THROW"),
    ("FUTURE_SIGHT", "future-sight", "FUTURE_SIGHT_EFFECT", "PSYCHIC_M"),
    ("ROCK_SMASH", "rock-smash", "DEFENSE_DOWN_SIDE_EFFECT", "ROCK_THROW"),
    ("WHIRLPOOL", "whirlpool", "TRAPPING_EFFECT", "CLAMP"),
    ("BEAT_UP", "beat-up", "BEAT_UP_EFFECT", "COMET_PUNCH"),
]
assert len(MOVES) == 70

# moves whose power is computed in battle: the row holds 1, like RETURN (the info box shows "---")
VARIABLE_POWER = {"FLAIL", "REVERSAL", "MAGNITUDE", "PRESENT", "MIRROR_COAT"}
# BEAT UP has no fixed power in the latest games (one hit per party member); Crystal's 10 is the power of each of its hits here
POWER_OVERRIDE = {"BEAT_UP": 10}
# the move row of these keeps Crystal's accuracy: "never misses" is the engine's (SWIFT_EFFECT)
HEADER = "; Generated by tools/gx/gen_johto_moves.py from PokeAPI (moves.csv, move_flag_map.csv, move_flags.csv): do not edit by hand.\n"


def read(csv_dir, name):
    return list(csv.DictReader(open(Path(csv_dir) / f"{name}.csv")))


def french_names():
    names = {}
    for m in re.finditer(r"^\| `\$1[0-4][0-9A-F]` \| `(\w+)` \| ([^|]+?) \|", (ROOT / "docs/save-v6-plan.md").read_text(), re.M):
        names[m.group(1)] = m.group(2)
    assert len(names) == 70, len(names)
    return names


def rows_of(csv_dir):
    api = {r["identifier"]: r for r in read(csv_dir, "moves")}
    flag_id = {r["identifier"]: int(r["id"]) for r in read(csv_dir, "move_flags")}
    has = defaultdict(set)
    for r in read(csv_dir, "move_flag_map"):
        has[int(r["move_id"])].add(int(r["move_flag_id"]))
    out = []
    for const, ident, effect, anim in MOVES:
        r = api[ident]
        power = int(r["power"] or 0)
        if const in VARIABLE_POWER:
            power = 1
        power = POWER_OVERRIDE.get(const, power)
        acc = int(r["accuracy"] or 100)
        fl = 0
        for flag, bit in D.MOVE_FLAG_BITS:
            if flag_id[flag] in has[int(r["id"])]:
                fl |= 1 << bit
        out.append(dict(const=const, ident=ident, effect=effect, anim=anim, power=power, type=TYPES[int(r["type_id"])],
                        acc=acc, pp=int(r["pp"]), special=r["damage_class_id"] == "3", flags=fl))
    return out


def main():
    csv_dir = sys.argv[1]
    rows = rows_of(csv_dir)
    fr = french_names()
    data = ROOT / "data/moves"
    out = [HEADER, "; The 70 new moves ($101-$146), the order of constants/move_constants.asm. Byte 0 is an existing animation (the row's\n"
           "; first byte becomes the move's low byte when it is loaded: home/moves16.asm LoadMoveRow9).\n"]
    for r in rows:
        out.append(f"\tmove {r['anim'] + ',':<13} {r['effect'] + ',':<28} {r['power']:>3}, {r['type'] + ',':<13} {r['acc']:>3}, {r['pp']:>2} ; {r['const']}\n")
    (data / "new_moves.asm").write_text("".join(out))

    out = [HEADER, "; The names of the moves $101 and above, entry (low byte of the id) = 1..NUM_NEW_MOVES (GetMoveName, list NEW_MOVE_NAME)\n",
           "NewMoveNames::\n\tlist_start MOVE_NAME_LENGTH - 1\n"]
    for r in rows:
        assert len(fr[r["const"]]) <= 12, r["const"]
        out.append(f'\tli "{fr[r["const"]]}"\n')
    out.append("\tassert_list_length NUM_NEW_MOVES\n")
    (data / "new_names.asm").write_text("".join(out))

    out = [HEADER, "; NewMoveFlags: entry (low byte of the move - 1), the MOVEFLAG_* bits of the latest games (see MoveFlags in flags.asm)\n",
           "NewMoveFlags::\n\ttable_width 1, NewMoveFlags\n"]
    for r in rows:
        f = " | ".join(f"MOVEFLAG_{n.upper()}" for n, bit in D.MOVE_FLAG_BITS if r["flags"] >> bit & 1) or "0"
        out.append(f"\tdb {f} ; {r['const']}\n")
    out.append("\tassert_table_length NUM_NEW_MOVES\n")
    (data / "new_flags.asm").write_text("".join(out))

    bits = [r["special"] for r in rows]
    bits += [False] * (-len(bits) % 8)
    out = [HEADER, "; The moves $101 and above: bit (low byte - 1) set = special move in the Gen 4+ split (as SpecialMoveFlags)\n",
           "NewSpecialMoveFlags::\n"]
    for i in range(0, len(bits), 8):
        out.append("\tdb %" + "".join("1" if b else "0" for b in reversed(bits[i:i + 8])) + "\n")
    out.append("\tassert @ - NewSpecialMoveFlags == (NUM_NEW_MOVES + 7) / 8\n")
    out.append("; special: " + ", ".join(r["const"] for r in rows if r["special"]) + "\n")
    (data / "new_special_flags.asm").write_text("".join(out))
    print("70 rows, specials:", sum(r["special"] for r in rows))


if __name__ == "__main__":
    main()
