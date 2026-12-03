"""B9.8: in a link battle the abilities do nothing, even under the MODERN rules (docs/abilities.md "In battle"): the
cable partner may run a build that has none. wLinkState = LINK_STATE_BATTLING, abilities in both caches, and every
routine the Battle Core hooks is called: no stage, status, HP or move changes, no escape, no trap, no text."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from ability_battle import AbilityRun

ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


r = AbilityRun("b98_link_off")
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


live(p_ab="INTIMIDATE", e_ab="TRACE")
call("AbilityEntryPlayer")
call("AbilityEntryEnemy")
report(gx.r8("wEnemyMonAttackMod") == 7 and gx.r8("wPlayerMonAttackMod") == 7 and gx.r8("wEnemyAbility") == C("ABILITY_TRACE"),
       "link: the entry abilities do nothing")
live(p_ab="COMPOUND_EYES")
report(call("HeldAccuracy", B=100)["B"] == 100, "link: COMPOUND EYES leaves the accuracy")
live(e_ab="BATTLE_ARMOR")
report(not call("AbilityCritBlock")["F"] & CARRY, "link: BATTLE ARMOR blocks nothing")
live(e_ab="ARENA_TRAP", p_ab="RUN_AWAY")
report(call("AbilityEscape")["A"] == 0 and not call("AbilityTrap")["F"] & CARRY, "link: no escape, no trap")
live(p_ab="MAGIC_GUARD")
report(not call("AbilityResidual")["F"] & CARRY, "link: MAGIC GUARD skips nothing")
live(p_ab="LEVITATE")
gx.w8("hWhoseTurn", 1)
gx.w8("wEnemyMoveNum", C("EARTHQUAKE"))
gx.w8("wEnemyMovePower", 100)
gx.w8("wEnemyMoveType", C("GROUND"))
report(not call("AbilityHitTest")["F"] & CARRY, "link: the hit test lets a Ground move through LEVITATE")
report(not call("AbilityAI")["F"] & CARRY, "link: the AI hook says nothing")
live(p_ab="PIXILATE")
gx.w8("wPlayerMoveNum", C("TACKLE"))
gx.w8("wPlayerMovePower", 45)
gx.w8("wPlayerMoveType", C("NORMAL"))
call("AbilityMoveLoad")
report(gx.r8("wPlayerMoveType") == C("NORMAL") and gx.r8("wPlayerMovePower") == 45, "link: PIXILATE leaves the move")
live(p_ab="NATURAL_CURE", p_status=1 << C("PSN"))
gx.w8("wPartyMon1Status", 1 << C("PSN"))
call("AbilityWithdrawPlayer")
report(gx.r8("wPartyMon1Status") == 1 << C("PSN"), "link: NATURAL CURE does nothing")
live(p_ab="STURDY", e_ab="LEVITATE")
a = gx.r8("wPlayerAbility")
call("CacheBattleAbility", E=0)
call("CacheBattleAbility", E=1)
report((gx.r8("wPlayerAbility"), gx.r8("wEnemyAbility")) == (0, 0), "link: CacheBattleAbility stores 0")
# a whole turn keeps the link state's effect: the held items hooks and the abilities are all quiet
live(p_ab="LEVITATE", e_ab="LEVITATE")
report(call("AbilityEffectPre")["F"] & CARRY == 0, "link: AbilityEffectPre skips nothing")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
