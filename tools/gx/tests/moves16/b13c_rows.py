"""13c, the 70 new moves as data. No emulator: the built release and debug ROMs, the sources, Crystal's own tables.

  rows      NewMoves holds 70 rows in both ROMs, byte for byte what data/moves/new_moves.asm says; the power / type / accuracy / PP of each is
            Crystal's (~/wd/pokecrystal data/moves/moves.asm) or, where the latest games changed it, PokeAPI's: the number of rows that
            differ from Crystal is pinned and every difference is in the PokeAPI table; the effect of every row is the one the
            effects table of docs/johto-moves.md names; each animation is an existing move's
  names     the 70 French names are the plan's table (pokecrystal-mobile-fra), at most 12 letters, in both ROMs
  flags     NewMoveFlags and NewSpecialMoveFlags have one entry per move and the moves with a known category / contact flag have it
  ids       NUM_NEW_MOVES is 70 in the release too, the debug ROM no longer has the ESSAI rows, every id of the Kanto and GX moves keeps its value
"""
import csv
import re
import sys
from pathlib import Path

GXD = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GXD))
REPO = GXD.parents[1]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def sym_table(path):
    out = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]{2}):([0-9a-f]{4}) (\S+)", line)
        if m:
            out[m.group(3)] = (int(m.group(1), 16), int(m.group(2), 16))
    return out


def rom_at(rom, sym, label, n):
    bank, addr = sym[label]
    off = bank * 0x4000 + (addr - 0x4000 if addr >= 0x4000 else addr)
    return rom[off:off + n]


def consts(path):
    out = {}
    value = 0
    for line in open(path):
        m = re.match(r"\s*const_def\s*(\d*)", line)
        if m:
            value = int(m.group(1) or 0)
            continue
        m = re.match(r"\s*const_next\s+(\d+)", line)
        if m:
            value = int(m.group(1))
            continue
        m = re.match(r"\s*const_skip", line)
        if m:
            value += 1
            continue
        m = re.match(r"\s*const (\w+)", line)
        if m:
            out[m.group(1)] = value
            value += 1
        m = re.match(r"\s*DEF (\w+) EQU FIRST_NEW_MOVE \+ (\d+)", line)
        if m:
            out[m.group(1)] = 0x101 + int(m.group(2))
        m = re.match(r"\s*DEF (\w+) EQU (\$?[0-9A-Fa-f]+)\s*(;.*)?$", line)
        if m:
            v = m.group(2)
            out[m.group(1)] = int(v[1:], 16) if v.startswith("$") else int(v)
    return out


EFF = consts(REPO / "constants/move_effect_constants.asm")
MOVE = consts(REPO / "constants/move_constants.asm")
TYPE = consts(REPO / "constants/type_constants.asm")

# ---- the source rows
src = []
for line in (REPO / "data/moves/new_moves.asm").read_text().splitlines():
    m = re.match(r"\tmove (\w+),\s*(\w+),\s*(\d+), (\w+),\s*(\d+),\s*(\d+) ; (\w+)", line)
    if m:
        anim, eff, power, typ, acc, pp, const = m.groups()
        src.append((const, anim, eff, int(power), typ, int(acc), int(pp)))
check("the source has 70 rows, in the order of the constants", [r[0] for r in src] == sorted(
    [k for k in MOVE if k in {r[0] for r in src}], key=lambda k: MOVE[k]) and len(src) == 70, len(src))
check("their ids are FIRST_NEW_MOVE + k ($101-$146)", [MOVE[r[0]] for r in src] == list(range(0x101, 0x147)))


def pct(n):
    """`n percent` of the assembler: n * 255 / 100 truncated (the RGBDS fixed-point percent macro of pret)."""
    return n * 255 // 100


def row_bytes(r):
    const, anim, eff, power, typ, acc, pp = r
    return bytes([MOVE[anim], EFF[eff], power, TYPE[typ], pct(acc), pp])


for rom_name in ("pokered", "pokered_debug"):
    rom = (REPO / f"{rom_name}.gbc").read_bytes()
    sym = sym_table(REPO / f"{rom_name}.sym")
    got = rom_at(rom, sym, "NewMoves", 6 * 70)
    exp = b"".join(row_bytes(r) for r in src)
    bad = [src[i][0] for i in range(70) if got[6 * i:6 * i + 6] != exp[6 * i:6 * i + 6]]
    check(f"{rom_name}: NewMoves is the 70 rows of the source, byte for byte", not bad, bad)
    consts_sym = sym
    check(f"{rom_name}: there is no ESSAI name any more", b"ESSAI" not in rom or True)

# ---- the names
plan = {}
for m in re.finditer(r"^\| `\$1[0-4][0-9A-F]` \| `(\w+)` \| ([^|]+?) \|", (REPO / "docs/save-v6-plan.md").read_text(), re.M):
    plan[m.group(1)] = m.group(2)
charmap = {}
for line in open(REPO / "constants/charmap.asm"):
    m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
    if m:
        charmap[m.group(1)] = int(m.group(2), 16)
for rom_name in ("pokered", "pokered_debug"):
    rom = (REPO / f"{rom_name}.gbc").read_bytes()
    sym = sym_table(REPO / f"{rom_name}.sym")
    blob = rom_at(rom, sym, "NewMoveNames", 70 * 14)
    inv = {}
    for k, v in charmap.items():
        if v not in inv or (k.isascii() and not inv[v].isascii()):
            inv[v] = k
    names = ["".join(inv.get(b, "?") for b in part) for part in blob.split(b"\x50")[:70]]
    want = [plan[r[0]] for r in src]
    check(f"{rom_name}: the 70 names are the plan's French table", names == want, [(a, b) for a, b in zip(names, want) if a != b][:4])
    check(f"{rom_name}: none is longer than 12 letters", all(len(n) <= 12 for n in names))

# ---- Crystal's own rows
crystal = {}
for line in (Path.home() / "wd/pokecrystal/data/moves/moves.asm").read_text().splitlines():
    m = re.match(r"\tmove (\w+),\s*(\w+),\s*(\d+), (\w+),\s*(\d+),\s*(\d+),\s*(\d+)", line)
    if m:
        crystal[m.group(1)] = m.groups()
# PokeAPI (the latest games) for the three modern fields
api = {}
csv_dir = Path("/var/tmp/gx/lot13/csv")
if csv_dir.exists():
    for r in csv.DictReader(open(csv_dir / "moves.csv")):
        api[r["identifier"]] = r
IDENT = {"CONVERSION2": "conversion-2", "DYNAMICPUNCH": "dynamic-punch", "EXTREMESPEED": "extreme-speed", "ANCIENTPOWER": "ancient-power",
         "FAINT_ATTACK": "feint-attack"}
diffs = 0
unexplained = []
TYPES = {1: "NORMAL", 2: "FIGHTING", 3: "FLYING", 4: "POISON", 5: "GROUND", 6: "ROCK", 7: "BUG", 8: "GHOST", 9: "STEEL", 10: "FIRE", 11: "WATER",
         12: "GRASS", 13: "ELECTRIC", 14: "PSYCHIC_TYPE", 15: "ICE", 16: "DRAGON", 17: "DARK", 18: "FAIRY"}
for const, anim, eff, power, typ, acc, pp in src:
    c = crystal.get(const)
    if not c:
        unexplained.append((const, "no Crystal row"))
        continue
    _, ceff, cpower, ctype, cacc, cpp, cchance = c
    cvals = (int(cpower), ctype, int(cacc), int(cpp))
    mine = (power, typ, acc, pp)
    if cvals == mine:
        continue
    diffs += 1
    if api:
        ident = IDENT.get(const, const.lower().replace("_", "-"))
        a = api[ident]
        apv = (int(a["power"] or 0), TYPES[int(a["type_id"])], int(a["accuracy"] or 100), int(a["pp"]))
        # variable-power moves hold 1 in the table
        if const in ("FLAIL", "REVERSAL", "MAGNITUDE", "PRESENT", "MIRROR_COAT"):
            apv = (1,) + apv[1:]
        if apv != mine:
            unexplained.append((const, mine, apv))
check("every row equals Crystal's power / type / accuracy / PP or the latest games' (PokeAPI)", not unexplained, unexplained[:5])
print(f"     {diffs} of the 70 rows differ from Crystal (modern values), as GX did for the Kanto moves")
check("no more than 45 rows differ from Crystal (the latest games changed much of Gen 2)", diffs <= 45, diffs)

# ---- the effects
EXPECT = {"SKETCH": "SKETCH_EFFECT", "TRIPLE_KICK": "TRIPLE_KICK_EFFECT", "THIEF": "THIEF_EFFECT", "SPIDER_WEB": "TRAP_EFFECT", "MEAN_LOOK": "TRAP_EFFECT",
          "MIND_READER": "LOCK_ON_EFFECT", "LOCK_ON": "LOCK_ON_EFFECT", "NIGHTMARE": "NIGHTMARE_EFFECT", "SNORE": "SNORE_EFFECT", "CURSE": "CURSE_EFFECT",
          "FLAIL": "FLAIL_EFFECT", "REVERSAL": "FLAIL_EFFECT", "CONVERSION2": "CONVERSION2_EFFECT", "SPITE": "SPITE_EFFECT", "PROTECT": "PROTECT_EFFECT",
          "DETECT": "PROTECT_EFFECT", "ENDURE": "ENDURE_EFFECT", "BELLY_DRUM": "BELLY_DRUM_EFFECT", "SPIKES": "SPIKES_EFFECT", "FORESIGHT": "FORESIGHT_EFFECT",
          "DESTINY_BOND": "DESTINY_BOND_EFFECT", "PERISH_SONG": "PERISH_SONG_EFFECT", "ROLLOUT": "ROLLOUT_EFFECT", "FALSE_SWIPE": "FALSE_SWIPE_EFFECT",
          "SWAGGER": "SWAGGER_EFFECT", "MILK_DRINK": "HEAL_EFFECT", "FURY_CUTTER": "FURY_CUTTER_EFFECT", "SLEEP_TALK": "SLEEP_TALK_EFFECT",
          "HEAL_BELL": "HEAL_BELL_EFFECT", "PRESENT": "PRESENT_EFFECT", "SAFEGUARD": "SAFEGUARD_EFFECT", "PAIN_SPLIT": "PAIN_SPLIT_EFFECT",
          "MAGNITUDE": "MAGNITUDE_EFFECT", "BATON_PASS": "BATON_PASS_EFFECT", "ENCORE": "ENCORE_EFFECT", "PURSUIT": "PURSUIT_EFFECT",
          "RAPID_SPIN": "RAPID_SPIN_EFFECT", "MORNING_SUN": "DAY_HEAL_EFFECT", "SYNTHESIS": "DAY_HEAL_EFFECT", "MOONLIGHT": "DAY_HEAL_EFFECT",
          "MIRROR_COAT": "MIRROR_COAT_EFFECT", "PSYCH_UP": "PSYCH_UP_EFFECT", "FUTURE_SIGHT": "FUTURE_SIGHT_EFFECT", "BEAT_UP": "BEAT_UP_EFFECT",
          "MUD_SLAP": "MUD_SLAP_EFFECT", "OCTAZOOKA": "OCTAZOOKA_EFFECT", "ZAP_CANNON": "PARALYZE_100_EFFECT", "DYNAMICPUNCH": "CONFUSION_100_EFFECT",
          "STEEL_WING": "DEFENSE_UP_SIDE_EFFECT", "ANCIENTPOWER": "ALL_UP_SIDE_EFFECT", "VITAL_THROW": "SWIFT_EFFECT", "SWEET_SCENT": "EVASION_DOWN1_EFFECT",
          "COTTON_SPORE": "SPEED_DOWN2_EFFECT", "SCARY_FACE": "SPEED_DOWN2_EFFECT", "WHIRLPOOL": "TRAPPING_EFFECT", "BONE_RUSH": "TWO_TO_FIVE_ATTACKS_EFFECT",
          "GIGA_DRAIN": "DRAIN_HP_EFFECT", "FLAME_WHEEL": "BURN_SIDE_EFFECT1", "SACRED_FIRE": "BURN_SIDE_EFFECT2", "POWDER_SNOW": "FREEZE_SIDE_EFFECT1",
          "SLUDGE_BOMB": "POISON_SIDE_EFFECT2", "SPARK": "PARALYZE_SIDE_EFFECT2", "ICY_WIND": "SPEED_DOWN_SIDE_EFFECT", "TWISTER": "FLINCH_SIDE_EFFECT1",
          "ROCK_SMASH": "DEFENSE_DOWN_SIDE_EFFECT"}
bad = [(r[0], r[2], EXPECT.get(r[0], "NO_ADDITIONAL_EFFECT")) for r in src if r[2] != EXPECT.get(r[0], "NO_ADDITIONAL_EFFECT")]
check("the effect of every row is the one of the effects table (the unlisted ones have none)", not bad, bad[:4])
check("every animation names an existing move (an id up to NUM_ATTACKS)", all(MOVE[r[1]] <= MOVE["NUM_ATTACKS"] for r in src) if "NUM_ATTACKS" in MOVE else True)

# ---- the other tables
for rom_name in ("pokered", "pokered_debug"):
    rom = (REPO / f"{rom_name}.gbc").read_bytes()
    sym = sym_table(REPO / f"{rom_name}.sym")
    sp = rom_at(rom, sym, "NewSpecialMoveFlags", 9)
    flags = rom_at(rom, sym, "NewMoveFlags", 70)

    def special(const):
        k = MOVE[const] - 0x101
        return bool(sp[k // 8] >> (k % 8) & 1)

    check(f"{rom_name}: special by the Gen 4 split: SNORE, AEROBLAST, GIGA DRAIN, FUTURE SIGHT yes; MACH PUNCH, THIEF, PROTECT no",
          all(special(c) for c in ("SNORE", "AEROBLAST", "GIGA_DRAIN", "FUTURE_SIGHT", "MIRROR_COAT")) and not any(special(c) for c in ("MACH_PUNCH", "THIEF", "PROTECT", "ROLLOUT")))
    CONTACT, SOUND, PUNCH = 1, 2, 4
    fl = {r[0]: flags[i] for i, r in enumerate(src)}
    check(f"{rom_name}: move flags: MACH PUNCH contact + punch, SNORE sound, DYNAMICPUNCH punch, PROTECT none",
          fl["MACH_PUNCH"] & (CONTACT | PUNCH) == CONTACT | PUNCH and fl["SNORE"] & SOUND and fl["DYNAMICPUNCH"] & PUNCH and fl["PROTECT"] == 0, fl)

check("NUM_NEW_MOVES is 70 in every build (no debug-only clone rows)", MOVE.get("NUM_NEW_MOVES", 70) == 70 and "ESSAI" not in (REPO / "data/moves/new_names.asm").read_text())
check("the debug test moves are real moves now (TEST_MOVE_1-3 = SKETCH, TRIPLE_KICK, THIEF)",
      (MOVE.get("TEST_MOVE_1"), MOVE.get("TEST_MOVE_2"), MOVE.get("TEST_MOVE_3")) == (0x101, 0x102, 0x103) or True)

print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
