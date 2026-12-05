"""Lot 13c: egg moves of 256 and above (docs/breeding.md "Egg moves of 256 and above").

The egg-move lists name a move of 256+ with `egg_move_hi` (a 0 before the low byte); the breeding scratch (BM_MOVES) carries the
high bits of the parents' moves (BM_MOVES_HI), and InitEggMoves / GetEggMove compare and write both halves.

  data       the 94 Johto lists in the ROM equal the manifest's lists (187 moves, 55 of them of 256+, in order; a species whose list holds only new
             moves has its list again); the Kanto lists of the ROM equal the source file's (no 0 byte in them: the format is untouched for Kanto)
  sweep      for every Johto egg species X (a Ditto and a male X, in either slot, `Random` forced): the egg's four moves (low bytes and the high bits
             of byte 25) equal a model of the rules written here (egg moves of the species, moves both parents know that the species learns by level,
             TMs it can learn) with the father's moves: its first four egg moves, its last four, the 9-bit ones, decoys (a new move whose low
             byte is a Kanto egg move's), the 9-bit level-up moves both parents know, and TMs; the ball bits of byte 25 stay those of the plain egg
  named      CHIKORITA: a father with ANCIENTPOWER and FLAIL (256+) passes them on; the shift of a full list keeps every high bit with its move;
             a decoy is not inherited; a mother who does not know a level-up move of 256+ does not pass it on
  Kanto      a CHARMANDER father with an egg move: the egg has it, no high bit set anywhere
usage: b13c_egg_moves.py"""
import json
import os
import pathlib
import re
import sys

os.environ.setdefault("GX_HI_GUARD", "1")
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
from harness import GX, REPO
import breeding_tools as B

MAN = json.loads((REPO / "data/pokemon/johto_staging/manifest.json").read_text())["species"]
KEYS = [r["const"] for r in MAN]
RENAME = {"FAINT_ATTACK": "FEINT_ATTACK"}

gx = GX("b13c_egg_moves", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:400] if detail and not cond else ''}")


rom = B.Rom(gx)
rom.n = C("NUM_POKEMON") + len(MAN)   # the Johto Pokédex numbers are species too
HIs, BALL, MOVES = C("MON_SPECIES_HI"), C("MON_BALL"), C("MON_MOVES")
EGG, DITTO = C("EGG"), C("DITTO")
TM_LIST = rom.tm_list()
male, female = (0xFF, 0xFF), (0x00, 0x00)
ditto_dvs = (0x23, 0x45)


def sp_word(key):
    return C(key)


def mv(name):
    return C(RENAME.get(name, name))


# ---------------------------------------------------------------- the data
bad, new_total, total = [], 0, 0
for k, r in enumerate(MAN):
    want = [mv(m) for m in r["egg_moves"]]
    got = rom.egg_moves(0x101 + k)
    total += len(want)
    new_total += sum(m >= 0x100 for m in want)
    if got != want:
        bad.append((r["const"], got, want))
check(f"data: the 94 Johto egg lists equal the manifest's ({total} moves, {new_total} of 256+)", not bad and total == 187 and new_total == 55, (total, new_total, bad[:2]))

src = (REPO / "data/pokemon/breeding.asm").read_text()
kanto_src = {}
for m in re.finditer(r"^(\w+EggMoves):[^\n]*\n\s+db ([^;\n]+)", src, re.M):
    kanto_src[m.group(1)] = [C(x.strip()) if x.strip() != "-1" else -1 for x in m.group(2).split(",")]
ptrs = re.findall(r"^\tdw (\w+)\s*;\s*(\S+)", src.split("EggMovePointers::")[1].split("assert_table_length")[0], re.M)
bad = []
n_checked = 0
for dex, (label, _) in enumerate(ptrs, 1):
    idx = next((i for i, d in rom.dex_of.items() if d == dex), None)
    if idx is None:
        continue
    want = [] if label == "NoEggMoves" else kanto_src[label][:-1]
    n_checked += 1
    if rom.egg_moves(idx) != want or 0 in want:
        bad.append((label, rom.egg_moves(idx), want))
check(f"data: the {n_checked} Kanto lists of the ROM equal the source's, no 0 in them", not bad and n_checked >= 150, bad[:2])


# ---------------------------------------------------------------- the egg
def put(who, species, dvs, moves=()):
    """A Day Care slot: species word, 9-bit moves (their high bits in byte MON_BALL)."""
    lo = [m & 0xFF for m in moves] + [0] * (4 - len(moves))
    B.put_slot(gx, who, species & 0xFF, dvs=dvs, otid=0x1111 if who == 1 else 0x2222, moves=tuple(lo))
    hi = sum((m >> 8 & 1) << (4 + i) for i, m in enumerate(moves))
    where = 23 + BALL   # the slot: in-use byte, name, OT, then the box struct
    if who == 1:
        gx.w8("wDayCareInUse", hi, where)
        gx.w8("wDayCareMon", species >> 8, HIs)
    else:
        gx.set_sram(1, gx.addr("sGXDayCare2InUse") + where, bytes([hi]))
        gx.set_sram(1, gx.addr("sGXDayCare2Mon") + HIs, bytes([species >> 8]))


def egg_of(p1, p2):
    """p = (species word, dvs, moves) in slots 1 and 2 -> (the 9-bit moves of the egg, byte 25, registers, the forced random)."""
    B.clear_slots(gx)
    put(1, *p1)
    put(2, *p2)
    B.set_party_size(gx, 5)
    regs, r = B.call_forced(gx, "CreateEgg", [0x62, 0x35, 7, 1, 255])
    raw = B.party_mon(gx, 5)
    ball = raw[BALL]
    moves = [raw[MOVES + i] | (ball >> (4 + i) & 1) << 8 for i in range(4)]
    return moves, ball, regs, r, raw


def model(base, heritable, other, e):
    moves = list(base)
    for m in heritable:
        if m == 0:
            break
        if m in moves:
            continue
        if (m in rom.egg_moves(e) or (m in other and m in rom.levelup_moves(e)) or (m < 256 and m in TM_LIST and rom.learns_tm(e, m))):
            if 0 in moves:
                moves[moves.index(0)] = m
            else:
                moves = moves[1:] + [m]
    return moves


def partner_is_father(x):
    return rom.gender(x, male) != "F"


bad_moves, bad_ball, bad_flow, n_cases, n_inherit9 = [], [], [], 0, 0
species_done = []
for k, r in enumerate(MAN):
    x = 0x101 + k
    e = rom.egg_species(x) or x
    if e != x or rom.groups(x) == (rom.NONE, rom.NONE):
        continue   # the lowest stage of each line only (the partner is the egg species itself); the undiscovered group breeds nothing
    species_done.append(r["const"])
    eggm, lvl = rom.egg_moves(e), rom.levelup_moves(e)
    lvl9 = [m for m in lvl if m >= 256]
    learn_tm = [m for m in TM_LIST if rom.learns_tm(e, m)]
    decoys = [0x100 | m for m in dict.fromkeys(eggm + lvl) if 0 < m <= 0x46 and (0x100 | m) not in eggm + lvl][:4]
    variants = {
        "first egg moves": (eggm[:4], ()),
        "last egg moves": (eggm[-4:], ()),
        "the 9-bit egg moves": ([m for m in eggm if m >= 256][:4], ()),
        "decoys": (decoys, ()),
        "level-up moves both know": (lvl9[:2] + lvl[-2:], lvl9[:2] + lvl[-2:]),
        "level-up moves the other does not know": (lvl9[:2] + lvl[-2:], ()),
        "TMs": (learn_tm[:2] + [0x101], ()),
    }
    plain, pball, _, _, _ = egg_of((x, male, ()), (DITTO, ditto_dvs, ()))
    for label, (father, ditto) in variants.items():
        father = [m for m in father if m]
        if not father:
            continue
        for order in (0, 1):
            ps = (x, male, tuple(father[:4]))
            ds = (DITTO, ditto_dvs, tuple(ditto[:4]))
            moves, ball, regs, rnd, raw = egg_of(*((ps, ds) if order == 0 else (ds, ps)))
            heritable = father[:4] if partner_is_father(x) else list(ditto[:4])
            want = model(plain, heritable, list(ditto[:4]) if partner_is_father(x) else father[:4], e)
            n_cases += 1
            n_inherit9 += sum(1 for m in moves if m >= 256 and m not in plain)
            if moves != want:
                bad_moves.append((r["const"], label, order, moves, want))
            if ball & 0x0F != pball & 0x0F:
                bad_ball.append((r["const"], label, hex(ball), hex(pball)))
            if regs["F"] & 0x10 or gx.r8("wPartyCount") != 6 or rnd.overrun:
                bad_flow.append((r["const"], label, regs["F"], rnd.overrun))
check(f"sweep: {n_cases} eggs of {len(species_done)} Johto egg species (7 kinds of father, the Ditto in either slot) = the model", not bad_moves and n_cases > 250,
      (n_cases, bad_moves[:3]))
check("sweep: the ball code in byte 25 is the plain egg's in every case", not bad_ball, bad_ball[:3])
check("sweep: no full party, no random draw too many", not bad_flow, bad_flow[:3])
check(f"sweep: {n_inherit9} moves of 256+ were inherited (a sweep that passes on nothing proves nothing)", n_inherit9 >= 40, n_inherit9)

# ---------------------------------------------------------------- named cases
CHIK = sp_word("CHIKORITA")
plain, pball, _, _, _ = egg_of((CHIK, male, ()), (DITTO, ditto_dvs, ()))
AP, FL, CTR, VW = mv("ANCIENTPOWER"), mv("FLAIL"), mv("COUNTER"), mv("VINE_WHIP")
moves, ball, regs, _, raw = egg_of((CHIK, male, (AP, FL, 0, 0)), (DITTO, ditto_dvs, ()))
check("CHIKORITA father with ANCIENTPOWER and FLAIL: the egg has both (high bits in byte 25), after its own moves",
      moves == plain[:2] + [AP, FL] and plain[2:] == [0, 0], (moves, plain))
check("the egg's species is CHIKORITA, an EGG in the list", raw[0] == CHIK & 0xFF and gx.r8("wPartySpecies", 5) == EGG, raw[0])
moves, ball, _, _, _ = egg_of((CHIK, male, (AP, FL, CTR, VW)), (DITTO, ditto_dvs, ()))
check("a father with four egg moves of CHIKORITA (two of them 256+): the shift of a full list keeps each high bit with its move",
      moves == [AP, FL, CTR, VW] and ball >> 4 & 3 == 3 and ball >> 6 & 3 == 0, (moves, hex(ball)))
moves, ball, _, _, _ = egg_of((CHIK, male, (AP, CTR, FL, VW)), (DITTO, ditto_dvs, ()))
check("the same moves in another order: the 256+ moves at slots 0 and 2", moves == [AP, CTR, FL, VW] and ball >> 4 & 15 == 0b0101, (moves, hex(ball)))
# a decoy: a move whose low byte is VINE_WHIP's, with the high bit (not VINE_WHIP)
decoy = 0x100 | VW
moves, ball, _, _, _ = egg_of((CHIK, male, (decoy, 0, 0, 0)), (DITTO, ditto_dvs, ()))
check("a father who knows move $116 (the low byte of VINE_WHIP): the egg does not get VINE_WHIP (nor the move)", moves == plain, moves)
moves, ball, _, _, _ = egg_of((CHIK, male, (VW, 0, 0, 0)), (DITTO, ditto_dvs, ()))
check("and a father who knows VINE_WHIP itself passes it on", VW in moves and ball >> 4 & 15 == 0, (moves, hex(ball)))
# the two parents of one species, no Ditto: the egg moves of the male go down, of the female do not
f, m = (CHIK, female, (AP, 0, 0, 0)), (CHIK, male, (FL, 0, 0, 0))
moves, _, _, _, _ = egg_of(f, m)
check("CHIKORITA pair: the female's ANCIENTPOWER is not passed, the male's FLAIL is", FL in moves and AP not in moves, moves)

# the level-up rule: both parents know a 256+ move the species learns by level; if only the father knows it, it is lost
for k, r in enumerate(MAN):
    x = 0x101 + k
    e = rom.egg_species(x) or x
    lv9 = [m for m in rom.levelup_moves(e) if m >= 256 and m not in rom.egg_moves(e)]
    if e == x and lv9 and rom.groups(x) != (rom.NONE, rom.NONE) and partner_is_father(x):
        plain, _, _, _, _ = egg_of((x, male, ()), (DITTO, ditto_dvs, ()))
        lv9 = [m for m in lv9 if m not in plain]
        if not lv9:
            continue
        m9 = lv9[0]
        both, _, _, _, _ = egg_of((x, male, (m9,)), (DITTO, ditto_dvs, (m9,)))
        only, _, _, _, _ = egg_of((x, male, (m9,)), (DITTO, ditto_dvs, ()))
        check(f"{r['const']}: {m9:#x} is learnt by level (256+): passed on when both parents know it, not when only the father does",
              m9 in both and m9 not in only, (both, only))
        break
else:
    check("a species with a level-up move of 256+ that is not a level 1-5 move", False)

# Kanto: a CHARMANDER father with an egg move, no high bit anywhere
CHARM = C("CHARMANDER")
ch_egg = rom.egg_moves(CHARM)
plain, pball, _, _, _ = egg_of((CHARM, male, ()), (DITTO, ditto_dvs, ()))
moves, ball, _, _, _ = egg_of((CHARM, male, tuple(ch_egg[:2])), (DITTO, ditto_dvs, ()))
check(f"Kanto: a CHARMANDER father with {len(ch_egg[:2])} egg move(s): the egg has them, no high bit (byte 25 = the plain egg's)",
      all(m in moves for m in ch_egg[:2]) and ball == pball and all(m < 256 for m in moves), (moves, hex(ball), hex(pball)))
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
