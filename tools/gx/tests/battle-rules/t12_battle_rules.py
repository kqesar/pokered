"""12 + B: modern battle rules, unit tests of each rule against the Gen 1 code
path (ROM routines called from the harness, rates measured over many calls)."""
import random
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

# Random sums rDIV into hRandomAdd / hRandomSub, and every call starts at the same point of a frame, so the rate of a
# ROM routine called 1000 times depended on how the boot happened to be timed (12.2 shifted it: SLASH 0.159 for 0.125).
# The state is drawn from a seeded generator before each call: the rates are the routine's own, the run repeatable.
rng = random.Random(0x7112)


def reroll():
    gx.w8("hRandomAdd", rng.randrange(256))
    gx.w8("hRandomSub", rng.randrange(256))

N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
gx = GX("t12_battle_rules")
gx.boot_debug()
GEN1 = gx.const("BIT_GEN1_BATTLE_RULES")
ok = True


def rules(modern):
    gx.set_bit("wOptions2", GEN1, not modern)


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def w16(name, v):
    gx.w16(name, v)


# ---------------------------------------------------------------- physical / special
w16("wBattleMonAttack", 11)
w16("wBattleMonSpecial", 222)
w16("wEnemyMonDefense", 33)
w16("wEnemyMonSpecial", 44)
w16("wEnemyMonSpDef", 55)
gx.w8("wCriticalHitOrOHKO", 0)
gx.w8("wEnemyBattleStatus3", 0)
gx.w8("wBattleMonLevel", 50)
for move, mtype, modern_expect, gen1_expect in [
        ("FIRE_PUNCH", "FIRE", (11, 33), (222, 44)),
        ("DARK_PULSE", "DARK", (222, 55), (11, 33)),
        ("THUNDERBOLT", "ELECTRIC", (222, 55), (222, 44)),
        ("CRUNCH", "DARK", (11, 33), (11, 33))]:
    gx.w8("wPlayerMoveNum", gx.const(move))
    gx.w8("wPlayerMovePower", 80)
    gx.w8("wPlayerMoveType", gx.const(mtype))
    for modern, expect in ((True, modern_expect), (False, gen1_expect)):
        rules(modern)
        r = gx.call("GetDamageVarsForPlayerAttack")
        got = (r["B"], r["C"])
        check(f"{move} {'modern' if modern else 'gen 1 '} stats", got == expect,
              f"attack/defense = {got}, expected {expect}")

# ---------------------------------------------------------------- critical hits
gx.w8("hWhoseTurn", 0)
gx.w8("wBattleMonSpecies", gx.const("MEWTWO"))
gx.w8("wPlayerMovePower", 80)
PUMPED = gx.const("GETTING_PUMPED")
for move, focus, modern_rate in [("TACKLE", False, 1 / 24), ("SLASH", False, 1 / 8),
                                 ("TACKLE", True, 1 / 2), ("SLASH", True, 1.0)]:
    gx.w8("wPlayerMoveNum", gx.const(move))
    gx.w8("wPlayerBattleStatus2", (1 << PUMPED) if focus else 0)
    rates = []
    for modern in (True, False):
        rules(modern)
        crits = 0
        for _ in range(N):
            reroll()
            gx.call("CriticalHitTest")
            crits += gx.r8("wCriticalHitOrOHKO")
        rates.append(crits / N)
    label = f"{move}{' + Focus Energy' if focus else ''}"
    tol = max(0.03, 3 * (modern_rate * (1 - modern_rate) / N) ** 0.5)
    check(f"crit {label}", abs(rates[0] - modern_rate) <= tol,
          f"modern {rates[0]:.3f} (expected {modern_rate:.3f}), gen 1 {rates[1]:.3f}")

# ---------------------------------------------------------------- 1/256 miss
gx.w8("wPlayerMoveEffect", 0)
gx.w8("wEnemyBattleStatus1", 0)
gx.w8("wEnemyBattleStatus2", 0)
gx.w8("wPlayerBattleStatus2", 0)
gx.w8("wPlayerMonAccuracyMod", 7)
gx.w8("wEnemyMonEvasionMod", 7)
misses = {}
for modern in (True, False):
    rules(modern)
    m = 0
    for _ in range(N * 4):
        gx.w8("wPlayerMoveAccuracy", 255)
        gx.w8("wMoveMissed", 0)
        reroll()
        gx.call("MoveHitTest")
        m += gx.r8("wMoveMissed")
    misses[modern] = m
check("100% accuracy", misses[True] == 0,
      f"modern {misses[True]} misses / {N * 4}, gen 1 {misses[False]} (expected ~{N * 4 // 256})")

# ---------------------------------------------------------------- paralysis
for modern, expect in ((True, 100), (False, 50)):
    rules(modern)
    gx.w8("wEnemyMonStatus", 1 << gx.const("PAR"))
    w16("wEnemyMonSpeed", 200)
    gx.call("QuarterSpeedDueToParalysis")
    got = gx.r16("wEnemyMonSpeed")
    check(f"paralysis speed {'modern' if modern else 'gen 1 '}", got == expect, f"200 -> {got}")
gx.w8("wEnemyMonStatus", 0)

# ---------------------------------------------------------------- freeze thaw
FRZ = 1 << gx.const("FRZ")
for modern in (True, False):
    rules(modern)
    thaws = 0
    with gx.stub("PrintText"):  # "thawed out!" is checked in a real battle
        for _ in range(N):
            gx.w8("wEnemyMonStatus", FRZ)
            reroll()
            gx.call("ModernThawCheck", {"HL": gx.addr("wEnemyMonStatus")})
            thaws += gx.r8("wEnemyMonStatus") & FRZ == 0
    rate = thaws / N
    expect = 52 / 256 if modern else 0
    check(f"thaw {'modern' if modern else 'gen 1 '}", abs(rate - expect) <= 0.05,
          f"{rate:.3f} per turn (expected {expect:.3f})")
gx.w8("wEnemyMonStatus", 0)
gx.settle()

# ---------------------------------------------------------------- catch formula
rules(True)
CASES = [  # ball, catch rate, max HP, HP, status, expected capture probability
    ("POKE_BALL", 45, 300, 300, 0, 15 / 255),
    ("ULTRA_BALL", 45, 300, 1, 0, 90 / 255),
    ("ULTRA_BALL", 45, 300, 1, 2, 225 / 255),             # asleep: x2.5
    ("POKE_BALL", 45, 300, 300, 1 << gx.const("PAR"), 22 / 255),
    ("GREAT_BALL", 255, 120, 120, 0, 127 / 255),
    ("ULTRA_BALL", 3, 400, 400, 0, 2 / 255),
]
# The game's Random is frame-timed and correlated between calls made in a row, so a count over N calls is no binomial sample (it
# failed at 0.851 against 0.882 on one build and passed on the next, the formula untouched). The roll is exact instead: Random is
# replaced, for the calls made by ModernCatchCalc only (VBlank calls it too), by each of the 256 byte values in turn; a Pokémon
# is caught for exactly `a` of them (r < a, a >= 255 catches always), with `a` from the documented formula.
CALC = gx.sym["ModernCatchCalc"][1]
RANDOM_BANK, RANDOM_ADDR = gx.sym["Random"]
rf = gx.pb.register_file
forced = {"r": 0}


def forced_random(_):
    sp = rf.SP
    ret = gx.pb.memory[sp] | gx.pb.memory[sp + 1] << 8
    if CALC <= ret < CALC + 0x200:
        rf.A = forced["r"]
        rf.PC = ret
        rf.SP = sp + 2


gx.pb.hook_register(RANDOM_BANK, RANDOM_ADDR, forced_random, None)


def formula(ball, rate, maxhp, hp, status):
    """`a` of the header of engine/items/modern_catch.asm, stage by stage as the code floors it (HP above 255: divided by 4)."""
    if maxhp > 255:
        maxhp, hp = maxhp >> 2, hp >> 2
    maxhp = maxhp or 1
    halves = {"POKE_BALL": 2, "ULTRA_BALL": 4}.get(ball, 3)
    a = (3 * maxhp - 2 * hp) * rate * halves // maxhp // 3
    sleep_or_freeze = status & ((1 << gx.const("FRZ")) | gx.const("SLP_MASK"))
    return a * (2 if not status else 5 if sleep_or_freeze else 3) // 4


for ball, rate, maxhp, hp, status, expect in CASES:
    gx.w8("wCurItem", gx.const(ball))
    gx.w8("wEnemyMonActualCatchRate", rate)
    w16("wEnemyMonMaxHP", maxhp)
    w16("wEnemyMonHP", hp)
    gx.w8("wEnemyMonStatus", status)
    caught = 0
    for r in range(256):
        forced["r"] = r
        res = gx.call("ModernCatchCalc")
        caught += bool(res["F"] & 0x10)
    a = formula(ball, rate, maxhp, hp, status)
    want = 256 if a >= 255 else max(a, 1)
    check(f"catch {ball} rate {rate} HP {hp}/{maxhp} status {status:#x}",
          caught == want and abs(caught / 256 - expect) <= 0.02,
          f"caught {caught}/256 (a = {a}, wanted {want}; documented odds {expect:.3f})")
gx.pb.hook_deregister(RANDOM_BANK, RANDOM_ADDR)
gx.w8("wEnemyMonStatus", 0)

gx.close()
print("ALL OK" if ok else "FAILURES")
