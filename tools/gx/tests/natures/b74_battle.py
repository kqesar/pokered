"""B7.4: the nature in battle (docs/natures.md, "Natures in the stats"). The model is nature_tools.stat (Gen 1's formula with
EVs and the nature after the +5, before the cap); the enemy battle mon has no EVs, a Pokémon of the party has its own.

  W. wild: LoadEnemyMonData (PickEnemyMonDVsAndNature, `Random` forced) for each of the 25 natures x 2 species: the enemy's
     5 stats are the model's with that nature and no EVs; LoadEnemyMonSpDef (Sp. Def: base Sp. Def, Special DV, the
     nature's Sp. Def column); then real wild battles whose nature is the game's own draw;
  T. trainers: the party made by ReadTrainer (hash natures, 0 EVs, fixed DVs): the stored stats of each struct and the
     battle mon of LoadEnemyMonData (b = 0, wEnemyMonNature copied from the struct) equal the model, and so does the
     Sp. Def of the trainer path (b = 1: the struct); the mirror match (the player's natures, copied);
  C. critical hit: GetEnemyMonStat (the unmodified stat, recomputed) equals the battle stat with the nature, for the 4 stats
     and 25 natures; in a link battle it reads the partner's stored stats as they are and applies no nature (the
     invariant of the cable: stats come from the structs);
  P. the player's mon: the stored stats of a party struct (CalcStats, b = 1) and the battle mon sent out (their copy),
     its Sp. Def (CalcSpDef from the struct) equal the model, for several natures, in real battles; the stats screen
     recomputation of a box mon (wLoadedMon, b = 1) is the same;
  K. capture: AddPartyMon of a caught Pokémon keeps the nature and the battle stats, and a recomputation from the struct
     (level up, status screen) gives the same stats: no jump after the capture;
  M. Mega Evolution: ComputeMegaStats for the 20 forms with a nature: the form's base stats with the mon's DVs, EVs and
     nature (Sp. Def: its own EV and the nature's Sp. Def column); HP is not part of it;
  G. GEN 1 rules: the Special is the Sp. Atk column of the nature (a +A.SP nature raises it, a -A.SP lowers it), the
     Sp. Def is not used (it is computed, not shown) and the Gen 1 flag changes none of the stats.
"""
import random
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import breeding_tools as B
import nature_tools as N

gx = GX("b74_battle", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


rom = B.Rom(gx)
rng = random.Random(0x7474)
MARK = 0x80
MON_EVS, MON_DVS, MON_NATURE, MON_MAXHP, MON_LEVEL = C("MON_EVS", "MON_DVS", "MON_NATURE", "MON_MAXHP", "MON_LEVEL")
CLEAR = ("wIsInBattle", "wCurOpponent", "wEnemyBattleStatus3", "wMonDataLocation")
spdef_base = lambda sp: rom.rom[rom.off("BaseSpecialDefense", rom.dex(sp) - 1)]


def dvs_of(dv):
    atk, de, spd, spc = dv[0] >> 4, dv[0] & 15, dv[1] >> 4, dv[1] & 15
    return atk, de, spd, spc, (atk & 1) << 3 | (de & 1) << 2 | (spd & 1) << 1 | (spc & 1)


def model(sp, level, dv, evs, nat):
    """[hp, atk, def, spd, spc (Sp. Atk)] and the Sp. Def of a Pokémon with these EVs and this nature byte."""
    b = rom.base_stats(sp)
    atk, de, spd, spc, hpdv = dvs_of(dv)
    five = [N.stat(b[0], hpdv, evs[0], level, True, nat, None), N.stat(b[1], atk, evs[1], level, False, nat, 0),
            N.stat(b[2], de, evs[2], level, False, nat, 1), N.stat(b[3], spd, evs[3], level, False, nat, 2),
            N.stat(b[4], spc, evs[4], level, False, nat, 3)]
    return five, N.stat(spdef_base(sp), spc, evs[5], level, False, nat, 4)


def read_stats(prefix, base=None):
    """The 5 stats of wEnemyMon / wBattleMon / wPlayerMonUnmodified (HP max, Atk, Def, Spd, Spc)."""
    return [gx.r16(f"{prefix}MaxHP")] + [gx.r16(f"{prefix}Attack", 2 * i) for i in range(4)]


def run(label, values, state, read=(), regs=None):
    """gx.call(label) with `Random` forced to `values` (b73_creation.run): `state` [(name, value, offset)] is written at the
    entry, the bytes of `read`, the enemy stats and the Sp. Def are read at the return, then the battle flags are cleared."""
    snap = {}
    with B.ForcedRandom(gx, values) as r:
        def start():
            for name, v, off in state:
                gx.w8(name, v, off)
            r.start()

        def stop():
            r.stop()
            for name in read:
                snap[name] = gx.r8(name)
            snap["DVs"] = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
            snap["stats"] = read_stats("wEnemyMon")
            snap["spdef"] = gx.r16("wEnemyMonUnmodifiedSpDef")
            for name in CLEAR:
                gx.w8(name, 0)
        out = gx.call(label, regs, on_start=start, on_return=stop)
    return snap, r, out


def wild(nature, sp, level, dv=(0x5A, 0xC3)):
    state = [("wIsInBattle", 1, 0), ("wCurOpponent", C(sp), 0), ("wEnemyBattleStatus3", 0, 0), ("wCurEnemyLevel", level, 0),
             ("wEnemyMonSpecies2", C(sp), 0), ("wEnemyMonNature", 0xFF, 0)]
    snap, r, _ = run("LoadEnemyMonData", [dv[0], dv[1], nature, 0], state, read=("wEnemyMonNature",))  # 0: the ability slot draw (B9.3)
    return snap


# ---------------------------------------------------------------- W. wild
bad = []
for sp, level in (("PIDGEY", 12), ("ALAKAZAM", 50)):
    for n in range(25):
        snap = wild(n, sp, level)
        want, _ = model(C(sp), level, snap["DVs"], [0] * 6, MARK | n)
        if snap["wEnemyMonNature"] & 0x9F != MARK | n or not snap["wEnemyMonNature"] >> 5 & 3 or snap["stats"] != want:  # (bits 5-6: the slot)
            bad.append((sp, n, hex(snap["wEnemyMonNature"]), snap["stats"], want))
check("W: LoadEnemyMonData, 25 natures x PIDGEY 12 / ALAKAZAM 50: the 5 enemy stats = the model (no EVs, the nature drawn)", not bad, bad[:2])
bad = []
for n in range(25):
    snap = wild(n, "ALAKAZAM", 50)
    # LoadEnemyMonData does not call LoadEnemyMonSpDef: call it as the battle does, with the species, level and mode
    gx.w8("wEnemyMonSpecies", C("ALAKAZAM"))
    gx.w8("wEnemyMonLevel", 50)
    gx.w8("wIsInBattle", 1)
    gx.call("LoadEnemyMonSpDef")
    got = gx.r16("wEnemyMonUnmodifiedSpDef")
    gx.w8("wIsInBattle", 0)
    want = model(C("ALAKAZAM"), 50, snap["DVs"], [0] * 6, MARK | n)[1]
    if got != want or gx.r16("wEnemyMonSpDef") != want:
        bad.append((n, got, want))
check("W: LoadEnemyMonSpDef (wild): the base Sp. Def, the Special DV, no EV, the Sp. Def column of the nature (25 natures)", not bad, bad[:3])
snaps = []
for sp, level in (("PIDGEY", 5), ("ALAKAZAM", 40), ("SNORLAX", 70), ("PIKACHU", 22), ("MEWTWO", 100), ("GEODUDE", 9)):
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", C(sp))
    assert gx.battle_menu(), "no battle"
    nat = gx.r8("wEnemyMonNature")
    dv = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
    want, wsp = model(C(sp), level, dv, [0] * 6, nat)
    snaps.append((sp, level, hex(nat), read_stats("wEnemyMon") == want, gx.r16("wEnemyMonUnmodifiedSpDef") == wsp, gx.r16("wEnemyMonSpDef") == wsp))
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)
check("W: 6 real wild battles with the game's own nature: stats and Sp. Def = the model", all(s[3] and s[4] and s[5] and int(s[2], 16) & 0x80 for s in snaps), snaps)

# ---------------------------------------------------------------- T. trainers
bad, seen = [], set()
for cls, no in (("OPP_BROCK", 1), ("OPP_LT_SURGE", 1), ("OPP_RIVAL1", 1), ("OPP_LANCE", 1)):
    gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C(cls)), gx.w8("wTrainerNo", no), gx.w8("wLinkState", 0)),
            on_return=lambda: gx.w8("wCurOpponent", 0))
    for i in range(gx.r8("wEnemyPartyCount")):
        a = gx.mon_addr(i, "enemy")
        raw = bytes(gx.mem(a + k) for k in range(44))
        sp, level, nat = raw[0], raw[MON_LEVEL], raw[MON_NATURE]
        dv = (raw[MON_DVS], raw[MON_DVS + 1])
        want, wsp = model(sp, level, dv, list(raw[MON_EVS:MON_EVS + 6]), nat)
        got = [raw[MON_MAXHP + 2 * k] << 8 | raw[MON_MAXHP + 2 * k + 1] for k in range(5)]
        seen.add(nat & 31)
        # the battle mon: LoadEnemyMonData, the trainer path
        snap, _, _ = run("LoadEnemyMonData", [], [("wIsInBattle", 2, 0), ("wWhichPokemon", i, 0), ("wEnemyMonSpecies2", sp, 0),
                                                  ("wEnemyBattleStatus3", 0, 0), ("wCurEnemyLevel", level, 0)], read=("wEnemyMonNature",))
        battle_want, _ = model(sp, level, dv, [0] * 6, nat)
        # and its Sp. Def, the trainer branch of LoadEnemyMonSpDef (the struct, b = 1)
        gx.w8("wEnemyMonSpecies", sp)
        gx.w8("wEnemyMonLevel", level)
        gx.w8("wIsInBattle", 2)
        gx.w8("wWhichPokemon", i)
        gx.call("LoadEnemyMonSpDef")
        gx.w8("wIsInBattle", 0)
        spdef = gx.r16("wEnemyMonUnmodifiedSpDef")
        if got != want or snap["stats"] != battle_want or snap["wEnemyMonNature"] != nat or spdef != wsp or any(raw[MON_EVS:MON_EVS + 6]):
            bad.append((cls, i, hex(nat), got, want, snap["stats"], spdef, wsp))
check("T: Brock, Surge, Rival, Lance: the stored stats, the battle mon's stats and its Sp. Def = the model with the hash nature, 0 EVs", not bad and len(seen) >= 4, (bad[:2], sorted(seen)))
# the mirror match: the player's natures; the battle mon is computed with the copied nature
for slot in range(6):
    gx.set_mem(gx.mon_addr(slot) + MON_NATURE, MARK | (slot * 4 + 3) % 25)
gx.call("ReadTrainer", on_start=lambda: (gx.w8("wCurOpponent", C("OPP_RIVAL1")), gx.w8("wTrainerNo", C("MIRROR_TRAINER_NO")), gx.w8("wLinkState", 0)),
        on_return=lambda: gx.w8("wCurOpponent", 0))
bad = []
for i in range(gx.r8("wEnemyPartyCount")):
    a = gx.mon_addr(i, "enemy")
    raw = bytes(gx.mem(a + k) for k in range(44))
    sp, level, nat = raw[0], raw[MON_LEVEL], raw[MON_NATURE]
    snap, _, _ = run("LoadEnemyMonData", [], [("wIsInBattle", 2, 0), ("wWhichPokemon", i, 0), ("wEnemyMonSpecies2", sp, 0),
                                              ("wEnemyBattleStatus3", 0, 0), ("wCurEnemyLevel", level, 0)], read=("wEnemyMonNature",))
    want, _ = model(sp, level, (raw[MON_DVS], raw[MON_DVS + 1]), [0] * 6, nat)
    if snap["wEnemyMonNature"] != nat or snap["stats"] != want:
        bad.append((i, hex(nat), snap["stats"], want))
check("T: the mirror match: the battle mon of each copy has the nature of the player's Pokémon and its stats", not bad and gx.r8("wEnemyPartyCount") >= 5, bad[:2])

# ---------------------------------------------------------------- C. critical hit and the link invariant
bad = []
for n in range(25):
    snap = wild(n, "PIDGEY", 33, dv=(0x7B, 0xD1))
    gx.w8("wEnemyMonSpecies", C("PIDGEY"))
    gx.w8("wEnemyMonLevel", 33)
    gx.w8("wLinkState", 0)
    got = []
    for c in (2, 3, 4, 5):
        r = gx.call("GetEnemyMonStat", {"C": c})
        got.append(gx.r8("hMultiplicand", 1) << 8 | gx.r8("hMultiplicand", 2))
    if got != snap["stats"][1:] or got != model(C("PIDGEY"), 33, (0x7B, 0xD1), [0] * 6, MARK | n)[0][1:]:
        bad.append((n, got, snap["stats"]))
check("C: GetEnemyMonStat (a critical hit recomputes the unmodified stat) = the battle stat with the nature, 4 stats x 25 natures", not bad, bad[:2])
# the link battle: stored stats, no nature applied, even with a nature byte in the struct
a = gx.mon_addr(0, "enemy")
stored = [0x0123, 0x0234, 0x0345, 0x0456, 0x0567]
for k, v in enumerate(stored):
    gx.set_mem(a + MON_MAXHP + 2 * k, v >> 8)
    gx.set_mem(a + MON_MAXHP + 2 * k + 1, v & 255)
gx.set_mem(a + MON_NATURE, MARK | 3)   # ADAMANT
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wEnemyMonPartyPos", 0)
gx.w8("wEnemyMonNature", MARK | 1)
got = []
for c in (2, 3, 4, 5):
    gx.call("GetEnemyMonStat", {"C": c})
    got.append(gx.r8("hMultiplicand", 1) << 8 | gx.r8("hMultiplicand", 2))
gx.w8("wLinkState", 0)
check("C: link battle: GetEnemyMonStat returns the partner's stored stats untouched (no nature applied: the stats come from the structs)",
      got == stored[1:], got)

# ---------------------------------------------------------------- P. the player's Pokémon
def refresh_party(slot):
    """CalcStats on a party struct (what a level up does), after its nature or EVs were set."""
    a = gx.mon_addr(slot)
    gx.w8("wCurSpecies", gx.mem(a))
    gx.call("GetMonHeader")
    gx.w8("wCurEnemyLevel", gx.mem(a + MON_LEVEL))
    gx.call("CalcStats", {"HL": a + MON_EVS - 1, "D": (a + MON_MAXHP) >> 8, "E": (a + MON_MAXHP) & 255, "B": 1})


def party_model(slot):
    a = gx.mon_addr(slot)
    raw = bytes(gx.mem(a + k) for k in range(44))
    return model(raw[0], raw[MON_LEVEL], (raw[MON_DVS], raw[MON_DVS + 1]), list(raw[MON_EVS:MON_EVS + 6]), raw[MON_NATURE])


bad = []
for n, evs in ((3, [0, 252, 0, 0, 0, 100]), (15, [10, 0, 0, 0, 252, 6]), (10, [0, 0, 0, 252, 0, 0]), (20, [30, 40, 50, 60, 70, 80]), (0, [0] * 6),
               (24, [252, 252, 6, 0, 0, 0])):
    gx.set_mem(gx.mon_addr(0) + MON_NATURE, MARK | n)
    gx.set_evs(0, evs)
    refresh_party(0)
    want, wsp = party_model(0)
    stored = [gx.mem(gx.mon_addr(0) + MON_MAXHP + 2 * k) << 8 | gx.mem(gx.mon_addr(0) + MON_MAXHP + 2 * k + 1) for k in range(5)]
    gx.w8("wCurOpponent", C("PIDGEY"))
    gx.w8("wCurEnemyLevel", 5)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    assert gx.battle_menu(), "no battle"
    battle = read_stats("wPlayerMonUnmodified")  # (wBattleMon holds them with the badge boosts: the debug save has all 8)
    sp_def_unmod = gx.r16("wPlayerMonUnmodifiedSpDef")
    if stored != want or battle != want or sp_def_unmod != wsp:
        bad.append((n, evs, stored, battle, want, sp_def_unmod, wsp))
    if not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)
check("P: party Pokémon 0 with 6 natures and EVs: stored stats, the battle mon's unmodified stats and its Sp. Def = the model", not bad, bad[:2])
# the stats screen of a box Pokémon: CalcStats from wLoadedMon (b = 1), the nature of the struct
bad = []
base = gx.addr("wLoadedMon")
for n in (1, 5, 13, 17, 22, 24):
    src = gx.mon_addr(0)
    for k in range(44):
        gx.set_mem(base + k, gx.mem(src + k))
    gx.set_mem(base + MON_NATURE, MARK | n)
    gx.w8("wCurSpecies", gx.mem(base))
    gx.call("GetMonHeader")
    gx.w8("wCurEnemyLevel", gx.mem(base + MON_LEVEL))
    gx.call("CalcStats", {"HL": base + MON_EVS - 1, "D": (base + MON_MAXHP) >> 8, "E": (base + MON_MAXHP) & 255, "B": 1})
    raw = bytes(gx.mem(base + k) for k in range(44))
    want, _ = model(raw[0], raw[MON_LEVEL], (raw[MON_DVS], raw[MON_DVS + 1]), list(raw[MON_EVS:MON_EVS + 6]), MARK | n)
    got = [gx.mem(base + MON_MAXHP + 2 * k) << 8 | gx.mem(base + MON_MAXHP + 2 * k + 1) for k in range(5)]
    gx.call("CalcLoadedMonSpDef")
    if got != want or gx.r16("wLoadedMonSpDef") != model(raw[0], raw[MON_LEVEL], (raw[MON_DVS], raw[MON_DVS + 1]), list(raw[MON_EVS:MON_EVS + 6]), MARK | n)[1]:
        bad.append((n, got, want))
check("P: wLoadedMon (the status screen of a box mon, a level up): stats and Sp. Def (CalcLoadedMonSpDef) = the model for 6 natures", not bad, bad[:2])

# ---------------------------------------------------------------- K. capture
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 17)
gx.w8("wCurOpponent", C("GEODUDE"))
assert gx.battle_menu(), "no battle"
enemy_nat = gx.r8("wEnemyMonNature")
enemy_stats = read_stats("wEnemyMon")
enemy_dv = (gx.r8("wEnemyMonDVs"), gx.r8("wEnemyMonDVs", 1))
count = gx.r8("wPartyCount")
gx.w8("wPartyCount", 5)
gx.w8("wPartySpecies", 0xFF, 5)
gx.w8("wCurPartySpecies", C("GEODUDE"))
gx.w8("wMonDataLocation", 0)
with gx.stub("AskName"):
    gx.call("AddPartyMon", {"HL": 0}, max_frames=900)
raw = gx.struct33(5)
a = gx.mon_addr(5)
caught = [gx.mem(a + MON_MAXHP + 2 * k) << 8 | gx.mem(a + MON_MAXHP + 2 * k + 1) for k in range(5)]
check("K: a capture keeps the nature of the battle and the battle's stats (copied, not recomputed)",
      raw[MON_NATURE] == enemy_nat and caught == enemy_stats and (raw[MON_DVS], raw[MON_DVS + 1]) == enemy_dv, (hex(raw[MON_NATURE]), caught, enemy_stats))
refresh_party(5)
again = [gx.mem(a + MON_MAXHP + 2 * k) << 8 | gx.mem(a + MON_MAXHP + 2 * k + 1) for k in range(5)]
check("K: a recomputation from the caught struct (level up, status screen: EVs 0, same nature and DVs) gives the same stats: no jump", again == enemy_stats, (again, enemy_stats))
gx.w8("wPartyCount", count)
if not gx.run_away():
    gx.win_battle()
gx.settle()
gx.wait_ready(extra=20)

# ---------------------------------------------------------------- M. Mega Evolution
text = (REPO / "data/pokemon/mega_forms.asm").read_text()
forms = re.findall(r"^\t; MEGA_(\w+)\n\tdb (\w+), \w+\n\tdb\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+),\s+(\d+) ; atk def spd spa spd", text, re.M)
check("M: the Mega table has 20 forms", len(forms) == 20, len(forms))
bad = []
st = gx.addr("wLoadedMon")
dest = gx.addr("wBuffer")
for i, (name, base_sp, atk, de_, spd, spa, spdef) in enumerate(forms, 1):
    sp = C(base_sp)
    for n in (rng.randrange(25), 3, 15, 24):
        level = rng.choice((50, 100))
        dv = (rng.randrange(256), rng.randrange(256))
        evs = [rng.randrange(253) for _ in range(6)]
        for k, v in enumerate(evs):
            gx.set_mem(st + MON_EVS + k, v)
        gx.set_mem(st + MON_DVS, dv[0])
        gx.set_mem(st + MON_DVS + 1, dv[1])
        gx.set_mem(st + MON_NATURE, MARK | n)
        gx.w8("wCurEnemyLevel", 77)
        gx.call("ComputeMegaStats", {"A": i, "B": sp, "C": level, "D": (st + MON_EVS - 1) >> 8, "E": (st + MON_EVS - 1) & 255, "HL": dest})
        got = [gx.mem(dest + 2 * k) << 8 | gx.mem(dest + 2 * k + 1) for k in range(4)] + [gx.r8("wMegaTemp") << 8 | gx.r8("wMegaTemp", 1)]
        a_, d_, s_, spc = dvs_of(dv)[:4]
        nat = MARK | n
        want = [N.stat(int(atk), a_, evs[1], level, False, nat, 0), N.stat(int(de_), d_, evs[2], level, False, nat, 1),
                N.stat(int(spd), s_, evs[3], level, False, nat, 2), N.stat(int(spa), spc, evs[4], level, False, nat, 3),
                N.stat(int(spdef), spc, evs[5], level, False, nat, 4)]
        if got != want or gx.r8("wCurEnemyLevel") != 77:
            bad.append((name, n, level, got, want))
check("M: the 20 Megas x 4 natures: the form's base stats with the mon's DVs, EVs and nature (Sp. Def with its own EV and the SpD column)", not bad, bad[:3])

# ---------------------------------------------------------------- G. GEN 1 rules
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), True)
bad = []
for n in (15, 3, 0, 13):  # MODEST (+SpA), ADAMANT (-SpA), HARDY, JOLLY (-SpA)
    snap = wild(n, "ALAKAZAM", 50, dv=(0xA7, 0x58))
    want, _ = model(C("ALAKAZAM"), 50, snap["DVs"], [0] * 6, MARK | n)
    if snap["stats"] != want:
        bad.append((n, snap["stats"], want))
neutral_spc = model(C("ALAKAZAM"), 50, (0xA7, 0x58), [0] * 6, MARK)[0][4]
check("G: GEN 1 rules, wild ALAKAZAM: the enemy Special = the model with the Sp. Atk column (MODEST above, ADAMANT below the neutral "
      f"{neutral_spc}), the other stats too", not bad, bad[:2])
a = gx.mon_addr(0)
gx.set_mem(a + MON_NATURE, MARK | 15)
gx.set_evs(0, [0, 0, 0, 0, 100, 0])
refresh_party(0)
want, _ = party_model(0)
gx.w8("wCurOpponent", C("PIDGEY"))
gx.w8("wCurEnemyLevel", 5)
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
assert gx.battle_menu(), "no battle"
check("G: GEN 1 rules, a real battle: the battle mon's Special = the model with the nature (MODEST), all its stats too",
      read_stats("wPlayerMonUnmodified") == want, (read_stats("wPlayerMonUnmodified"), want))
if not gx.run_away():
    gx.win_battle()
gx.settle()
gx.set_bit("wOptions2", C("BIT_GEN1_BATTLE_RULES"), False)

gx.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
