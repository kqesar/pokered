"""Lot 13c: in a link battle the 17 abilities of stage V do nothing, even under the MODERN rules (as b98_link_off.py for
the others): wLinkState = LINK_STATE_BATTLING, the ability in both caches, every routine that reaches them is called.
The GEN 1 rules half is in b13c_abilities.py (each ability's turn is played with modern=False)."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b13c_off")
gx = r.gx
C = r.C
CARRY = 0x10


def live(**kw):
    r.setup_ab("trainer", True, **kw)
    gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    gx.w8("hWhoseTurn", 0)


def call(label, **regs):
    r.held_rnd = []
    return gx.call(label, regs=regs or None)


# the routines the Battle Core hooks
live(p_ab="SUPER_LUCK")
report(call("CritBonusV")["A"] == 0, "link: CHANCEUX adds no critical stage")
live(e_ab="MAGMA_ARMOR")
report(not call("WeatherFreeze")["F"] & CARRY, "link: ARMUMAGMA does not stop a freeze")
live(p_ab="POISON_HEAL", p_status=1 << C("PSN"), p_hp=100)
gx.w8("hWhoseTurn", 0)
report(not call("AbilityResidual")["F"] & CARRY, "link: SOIN POISON skips nothing")
report(r.hp(0) == 100, "link: SOIN POISON heals nothing")
live(p_ab="PRANKSTER")
gx.w8("wPlayerSelectedMove", C("GROWL"))
gx.w8("wPlayerSelectedMoveHi", 0)
gx.w8("wEnemySelectedMove", C("TACKLE"))
gx.w8("wEnemySelectedMoveHi", 0)
report(call("PriorityV")["A"] == 0, "link: FARCEUR gives no priority (the speeds decide, as JohtoPriority)")
gx.w8("wPlayerSelectedMove", C("QUICK_ATTACK"))
report(call("PriorityV")["A"] == 1, "link: QUICK ATTACK still goes first (JohtoPriority)")

# the hit test, the effect hook, the end of the turn, the stat routine
for ab, mv, typ in (("SAP_SIPPER", "VINE_WHIP", "GRASS"), ("BULLETPROOF", "EGG_BOMB", "NORMAL"), ("ARMOR_TAIL", "QUICK_ATTACK", "NORMAL")):
    live(p_ab=ab)
    gx.w8("hWhoseTurn", 1)
    gx.w8("wEnemyMoveNum", C(mv))
    gx.w8("wEnemyMoveNumHi", 0)
    gx.w8("wEnemyMovePower", 40)
    gx.w8("wEnemyMoveType", C(typ))
    gx.w8("wEnemyMoveEffect", 0)
    report(not call("AbilityHitTest")["F"] & CARRY, f"link: {ab} stops nothing in the hit test")
for ab, mv, typ, eff in (("CONTRARY", "SWORDS_DANCE", "NORMAL", "ATTACK_UP2_EFFECT"), ("SUCTION_CUPS", "ROAR", "NORMAL", "SWITCH_AND_TELEPORT_EFFECT")):
    live(p_ab=ab, e_ab=ab)
    for side in (0, 1):
        gx.w8("hWhoseTurn", side)
        pre = "wPlayerMove" if side == 0 else "wEnemyMove"
        gx.w8(pre + "Num", C(mv))
        gx.w8(pre + "NumHi", 0)
        gx.w8(pre + "Power", 0)
        gx.w8(pre + "Effect", C(eff))
        report(not call("AbilityEffectPre")["F"] & CARRY and r.stage(side, "Attack") == 7, f"link: {ab} skips no effect (side {side})")
live(p_ab="SPEED_BOOST", e_ab="MOODY")
for side in (0, 1):
    gx.w8("hWhoseTurn", side)
    call("AbilityEndTurn")
report(r.stage(0, "Speed") == 7 and [r.stage(1, n) for n in ("Attack", "Defense", "Speed", "Special")] == [7] * 4, "link: TURBO and LUNATIQUE change no stage")
live(p_ab="CONTRARY", e_ab="CONTRARY")
gx.call("AbilityChangeStat", regs={"D": 0, "B": 0, "C": 1, "E": 1})
report(r.stage(0, "Attack") == 6, "link: AbilityChangeStat does not reverse the change (CONTESTATION is read as 0)")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
