"""13c: the moves of the 70 that shape a hit (priority, power, side effects, multi-hit, Thief...), each in a scripted battle with the
user on BOTH sides (the other side knows SPLASH only, unless the test needs its move).

  priority   MACH PUNCH / EXTREMESPEED first, VITAL THROW and MIRROR COAT last, PROTECT first; QUICK ATTACK and COUNTER as before
  power      FLAIL / REVERSAL by the HP bar, MAGNITUDE (the draw, "Ampleur"), PRESENT (the four cases), FURY CUTTER and ROLLOUT doubling,
             PURSUIT x2 on a foe that just came in, TRIPLE KICK 1x / 2x / 3x, BEAT UP (one hit per healthy member), FALSE SWIPE leaves 1 HP
  effects    MUD-SLAP / OCTAZOOKA accuracy, ZAP CANNON / DYNAMICPUNCH 100 %, STEEL WING / ANCIENTPOWER stat rises, THIEF steals,
             RAPID SPIN frees from the trap, SNORE flinches and needs sleep, ROLLOUT locks the next turn, the thawing moves
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
from johto_moves_tools import Johto13c

gx = GX("b13c_effects_a")
gx.boot_debug()
gx.encounters = False
J = Johto13c(gx)
C = gx.const
ok = True
log = []


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def rec_used(_):
    t = gx.r8("hWhoseTurn")
    log.append(("E" if t else "P", gx.r8("wEnemyMoveNum" if t else "wPlayerMoveNum") | gx.r8("wEnemyMoveNumHi" if t else "wPlayerMoveNumHi") << 8))


bank, addr = gx.sym["DisplayUsedMoveText"]
gx.pb.hook_register(bank, addr, rec_used, None)


def battle_over():
    """Back to the overworld between scenarios (RUN; the state of the moves is cleared first, a trap would hold us)."""
    if gx.in_battle():
        for k in range(28):
            gx.set_mem(gx.addr("wGXMoveBattleState") + k, 0)
        gx.w8("wBattleMonStatus", 0)
        gx.run_away(tries=8)
    gx.settle(stable=40, max_frames=3000)


def duel(side, move, other="SPLASH", **kw):
    """`side` ("player" / "enemy") knows `move` (and the other one `other`); returns (user, foe) as the names of the sides."""
    foe = "enemy" if side == "player" else "player"
    pm, em = ([move], [other]) if side == "player" else ([other], [move])
    J.wild(pm, em, **kw)
    log.clear()
    return side, foe


def hp_of(side):
    return gx.r16("wBattleMonHP" if side == "player" else "wEnemyMonHP")


def set_hp(side, hp, maxhp=None):
    n = "wBattleMon" if side == "player" else "wEnemyMon"
    gx.w16(n + "HP", hp)
    if maxhp:
        gx.w16(n + "MaxHP", maxhp)


def moves_seq():
    return [(w, m) for w, m in log]


gx.guard_species_hi()
SM = "SPLASH"

for side in ("player", "enemy"):
    tag = f"[{side}] "
    user, foe = duel(side, "MACH_PUNCH", other="TACKLE", player="SNORLAX", enemy="PIDGEOT", plevel=30, level=50)
    J.turn(0)
    first = log[0] if log else None
    check(tag + "MACH PUNCH goes first against a faster foe", first and first[0] == side[0].upper() and first[1] == C("MACH_PUNCH"), log)
    battle_over()

    user, foe = duel(side, "TACKLE", other="MACH_PUNCH", player="SNORLAX", enemy="PIDGEOT", plevel=30, level=50)
    J.turn(0)
    check(tag + "the foe's MACH PUNCH goes first too", log and log[0][0] == foe[0].upper(), log)
    battle_over()

    user, foe = duel(side, "EXTREMESPEED", other="MACH_PUNCH", player="SNORLAX", enemy="PIDGEOT", plevel=30, level=50)
    J.turn(0)
    check(tag + "EXTREMESPEED (+2) beats MACH PUNCH (+1)", log and log[0][0] == side[0].upper(), log)
    battle_over()

    user, foe = duel(side, "VITAL_THROW", other="TACKLE", player="PIDGEOT", enemy="SNORLAX", plevel=50, level=30)
    J.turn(0)
    check(tag + "VITAL THROW (-1) moves last even for the faster Pokemon", log and log[-1][0] == side[0].upper() and log[0][0] == foe[0].upper(), log)
    battle_over()

    user, foe = duel(side, "PROTECT", other="QUICK_ATTACK", player="SNORLAX", enemy="PIDGEOT", plevel=30, level=50)
    J.turn(0)
    check(tag + "PROTECT (+3) beats QUICK ATTACK (+1)", log and log[0][0] == side[0].upper(), log)
    battle_over()

    user, foe = duel(side, "QUICK_ATTACK", other="TACKLE", player="SNORLAX", enemy="PIDGEOT", plevel=30, level=50)
    J.turn(0)
    check(tag + "QUICK ATTACK still goes first (Kanto parity)", log and log[0][0] == side[0].upper(), log)
    battle_over()

    # ---- FALSE SWIPE leaves 1 HP, FLAIL / REVERSAL by the HP bar
    user, foe = duel(side, "FALSE_SWIPE")
    set_hp(foe, 5)
    J.turn(0)
    check(tag + "FALSE SWIPE leaves 1 HP", hp_of(foe) == 1, hp_of(foe))
    battle_over()

    for mv in ("FLAIL", "REVERSAL"):
        powers = []
        for hp, expect in ((300, 20), (150, 40), (70, 80), (40, 100), (15, 150), (4, 200)):
            user, foe = duel(side, mv, hp=300)
            set_hp(user, hp, 300)
            gx.set_mem(gx.addr("wPlayerMovePower" if side == "player" else "wEnemyMovePower"), 0)
            J.turn(0)
            got = gx.r8("wPlayerMovePower" if side == "player" else "wEnemyMovePower")
            powers.append((hp, got, expect))
            battle_over()
        check(tag + f"{mv}: the power follows the HP bar (20 / 40 / 80 / 100 / 150 / 200)", all(g == e for _, g, e in powers), powers)

    # ---- the stage moves of the side effects
    user, foe = duel(side, "MUD_SLAP")
    J.turn(0)
    check(tag + "MUD-SLAP lowers the foe's accuracy by 1", J.stage(foe, 4) == 6, J.stage(foe, 4))
    battle_over()

    n = 0
    for _ in range(10):
        user, foe = duel(side, "OCTAZOOKA")
        J.turn(0)
        n += J.stage(foe, 4) == 6
        battle_over()
    check(tag + "OCTAZOOKA lowers accuracy about half of the time", 1 <= n <= 9, n)

    user, foe = duel(side, "ZAP_CANNON", player="SNORLAX", plevel=30)
    gx.w8("wPlayerMovePower" if False else "wBattleMonAccuracy", 0) if False else None
    done = False
    for _ in range(6):
        J.turn(0)  # 50 % accuracy: repeat until it hits
        if gx.r8("wEnemyMonStatus" if side == "player" else "wBattleMonStatus") & 0x40:
            done = True
            break
    check(tag + "ZAP CANNON paralyses when it hits (100 % side effect)", done)
    battle_over()

    user, foe = duel(side, "DYNAMICPUNCH")
    done = False
    for _ in range(8):  # 50 % accuracy
        J.turn(0)
        st = gx.r8("wEnemyBattleStatus1" if side == "player" else "wPlayerBattleStatus1")
        if st & 0x80:
            done = True
            break
    check(tag + "DYNAMICPUNCH confuses when it hits", done)
    battle_over()

print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
