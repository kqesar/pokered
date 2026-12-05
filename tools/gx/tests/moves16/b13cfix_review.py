"""13c review fixes (Opus review of Lot 13c, ~/Pokemon-GX/reviews/b13c-review.md): one regression test per finding, each reproducing the review's repro.

  C1  MAGNITUDE / PRESENT draw once, when the move is USED (JDrawMovePower, from JohtoUsedMove), not on every load: a FIGHT-menu load does not move
      the link's shared random index; the power stays 1 on the load path; a use draws exactly once
  C2  BATON PASS in a link battle: the passer sends the chosen index (one LinkBattleExchangeData), the partner runs the same exchange before
      SwitchEnemyMon, and a trapped enemy passes too (the two-Game-Boy proof is b116_link_pair with the review's move sets)
  I1  SKETCH fails in a link battle, for a transformed user, against a substitute; and writes into the slot that holds SKETCH, not the slot used
  I2  the partner's PP are lowered on the enemy's turn in a link battle (battle copy and party struct), so ENCORE / SPITE read the same PP on both sides
  I3  ENDURE / FALSE SWIPE do not touch a confused Pokemon's own self-hit
  I4  LOCK-ON spares only the accuracy roll: DREAM EATER still misses an awake target
  I5  a wild battle has no enemy roster: BATON PASS fails, BEAT UP hits once, HEAL BELL heals the active Pokemon only
  minors  PROTECT fails when the foe WENT first, the Protect count restarts when the Pokemon did not move, PRESENT's heal rolls the hit test,
          SWAGGER at +6 says it, PERISH SONG and ANTI-BRUIT, SWAGGER and RUNE PROTECT, the ability rows of the new side effects
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import johto_moves_tools as T
from johto_moves_tools import Johto13c, TEXTS

T.install_text_capture()
from harness import GX

gx = GX("b13cfix_review")
gx.boot_debug()
gx.encounters = False
J = Johto13c(gx)
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def leave():
    if gx.in_battle():
        for k in range(28):
            gx.set_mem(gx.addr("wGXMoveBattleState") + k, 0)
        gx.w8("wLinkState", 0)
        gx.w8("wIsInBattle", C("WILD_BATTLE"))
        gx.run_away(tries=8)
    gx.settle(stable=40, max_frames=3000)


def said(*words):
    t = " | ".join(TEXTS)
    return all(w in t for w in words)


def idx():
    return gx.r8("wLinkBattleRandomNumberListIndex")


def load(move, side=0):
    mid = J.mv(move)
    who = "Player" if side == 0 else "Enemy"
    gx.w8(f"w{who}SelectedMove", mid & 0xFF)
    gx.w8(f"w{who}SelectedMoveHi", mid >> 8)
    gx.w8("hWhoseTurn", side)
    gx.call("GetCurrentMove")
    gx.w8("hWhoseTurn", side)


def used(side=0):
    gx.w8("hWhoseTurn", side)
    TEXTS.clear()
    gx.call("JohtoUsedMove")


gx.guard_species_hi()

# ---------------------------------------------------------------- C1
J.wild(["MAGNITUDE", "PRESENT", "TACKLE"], ["SPLASH"])
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wLinkBattleRandomNumberListIndex", 0)
for m in ("MAGNITUDE", "PRESENT", "TACKLE"):
    i0 = idx()
    for _ in range(3):  # the FIGHT menu loads the move on every cursor step
        load(m)
    check(f"C1 loading {m} three times does not touch the shared random list", idx() == i0, (i0, idx()))
    check(f"C1 {m}: the loaded copy keeps the row's power (1 / 1 / 35)", gx.r8("wPlayerMovePower") == (35 if m == "TACKLE" else 1), gx.r8("wPlayerMovePower"))
for m, draws in (("MAGNITUDE", 1), ("PRESENT", 1), ("TACKLE", 0)):
    load(m)
    i0 = idx()
    used(0)
    check(f"C1 using {m} draws {draws} time(s) from the shared list", idx() - i0 == draws, (i0, idx()))
# the same use on the enemy's side draws in the same way, and a second move with no draw leaves the index alone
load("MAGNITUDE", 1)
i0 = idx()
used(1)
check("C1 the enemy's MAGNITUDE draws once as well", idx() - i0 == 1, (i0, idx()))
gx.w8("wLinkState", 0)  # (in a link battle the draws come from the shared list, which this test leaves empty)
powers = set()
for _ in range(14):
    load("MAGNITUDE")
    used(0)
    powers.add(gx.r8("wPlayerMovePower"))
check("C1 a use sets one of the seven MAGNITUDE powers", powers <= {10, 30, 50, 70, 90, 110, 150} and len(powers) >= 3, powers)
cases = set()
for _ in range(20):
    load("PRESENT")
    used(0)
    cases.add("heal" if gx.r8("wPlayerMoveEffect") == C("PRESENT_HEAL_EFFECT") else gx.r8("wPlayerMovePower"))
check("C1 a use of PRESENT sets 40 / 80 / 120 or the healing effect", cases <= {40, 80, 120, "heal"} and len(cases) >= 2, cases)
# PEAU FEERIQUE: the loaded copy is Fairy with 6/5 of the row's power 1 (2); the drawn power gets the same raise
gx.w8("wPlayerAbility", C("ABILITY_PIXILATE"))
gx.w8("wOptions2", gx.r8("wOptions2") & ~(1 << C("BIT_GEN1_BATTLE_RULES")))  # MODERN rules: the abilities work
gx.w8("wLinkState", 0)
cases = set()
for _ in range(20):
    load("PRESENT")
    used(0)
    cases.add("heal" if gx.r8("wPlayerMoveEffect") == C("PRESENT_HEAL_EFFECT") else (gx.r8("wPlayerMovePower"), gx.r8("wPlayerMoveType")))
check("C1 PEAU FEERIQUE: PRESENT stays Fairy and its power is 6/5 of 40 / 80 / 120", cases <= {(48, C("FAIRY")), (96, C("FAIRY")), (144, C("FAIRY")), "heal"} and len(cases) >= 2, cases)
gx.w8("wPlayerAbility", 0)
leave()

# ---------------------------------------------------------------- I3
J.wild(["TACKLE"], ["ENDURE"])
gx.w16("wEnemyMonHP", 5)
gx.w16("wBattleMonHP", 200)
J.set_state("enemy", "FLAGS", 1 << T.MSF["ENDURING"])
gx.w16("wDamage", 30)
gx.w8("wCriticalHitOrOHKO", 0)
gx.w8("hWhoseTurn", 0)
TEXTS.clear()
gx.call("ApplyDamageToPlayerPokemon", max_frames=3000)
check("I3 the player's self-hit is not capped by the foe's ENDURE", gx.r16("wBattleMonHP") == 170 and not said("tient bon"), (gx.r16("wBattleMonHP"), TEXTS))
# the same on the enemy's side, and the real thing still works (the foe hits the endurer)
gx.w16("wEnemyMonHP", 200)
gx.w16("wBattleMonHP", 5)
J.set_state("player", "FLAGS", 1 << T.MSF["ENDURING"])
gx.w16("wDamage", 30)
gx.w8("hWhoseTurn", 1)
TEXTS.clear()
gx.call("ApplyDamageToEnemyPokemon", max_frames=3000)
check("I3 the enemy's self-hit is not capped by the player's ENDURE", gx.r16("wEnemyMonHP") == 170 and not said("tient bon"), (gx.r16("wEnemyMonHP"), TEXTS))
gx.w16("wBattleMonHP", 5)
gx.w16("wDamage", 30)
gx.w8("hWhoseTurn", 1)  # the enemy attacks the endurer
TEXTS.clear()
gx.call("ApplyDamageToPlayerPokemon", max_frames=3000)
check("I3 ENDURE still leaves 1 HP against a foe's hit", gx.r16("wBattleMonHP") == 1 and said("tient bon"), (gx.r16("wBattleMonHP"), TEXTS))
leave()
J.wild(["FALSE_SWIPE"], ["TACKLE"])
gx.w16("wBattleMonHP", 5)
gx.w16("wDamage", 30)
gx.w8("hWhoseTurn", 1)
gx.w8("wEnemyMoveEffect", 0)
gx.call("ApplyDamageToPlayerPokemon", max_frames=3000)
gx.w8("hWhoseTurn", 0)  # the player holds FALSE SWIPE and hurts itself: no cap on its own damage
load("FALSE_SWIPE")
gx.w16("wBattleMonHP", 20)
gx.w16("wDamage", 30)
gx.w8("hWhoseTurn", 0)
gx.call("ApplyDamageToPlayerPokemon", max_frames=3000)
check("I3 a FALSE SWIPE user's own self-hit is not capped at 1 HP", gx.r16("wBattleMonHP") == 0, gx.r16("wBattleMonHP"))
leave()

# ---------------------------------------------------------------- I4
J.wild(["DREAM_EATER"], ["SPLASH"])
gx.w8("wEnemyMonStatus", 0)
J.set_state("player", "FLAGS", 1 << T.MSF["LOCKED_ON"])
load("DREAM_EATER")
gx.w8("wMoveMissed", 0)
gx.call("MoveHitTest")
check("I4 LOCK-ON: DREAM EATER still misses an awake target", gx.r8("wMoveMissed") == 1, gx.r8("wMoveMissed"))
check("I4 ... and the lock is kept for the move that can use it", J.flag("player", "LOCKED_ON"))
gx.w8("wEnemyMonStatus", 3)  # asleep
gx.w8("wPlayerMoveAccuracy", 0)
gx.w8("wMoveMissed", 0)
gx.call("MoveHitTest")
check("I4 ... against a sleeper the lock spares the accuracy roll (accuracy 0) and is used up", gx.r8("wMoveMissed") == 0 and not J.flag("player", "LOCKED_ON"), (gx.r8("wMoveMissed"), J.flag("player", "LOCKED_ON")))
leave()

# ---------------------------------------------------------------- I5
J.wild(["BATON_PASS", "BEAT_UP", "HEAL_BELL"], ["BATON_PASS"])
gx.w8("wEnemyPartyCount", 3)  # the last trainer's team is still there
gx.w8("wEnemyMonPartyPos", 0)
for i in range(3):
    gx.w16("wEnemyMon1HP", 100, i * C("PARTYMON_STRUCT_LENGTH"))
    gx.w8("wEnemyMon1Status", 0x40, i * C("PARTYMON_STRUCT_LENGTH"))
gx.w8("wEnemyMonStatus", 0x40)
gx.w8("wIsInBattle", C("WILD_BATTLE"))
TEXTS.clear()
J.use("enemy", "BATON_PASS")
check("I5 a wild Pokemon's BATON PASS fails (no stale roster to send out)", said("chou") and gx.r8("wEnemyMonPartyPos") == 0, (TEXTS, gx.r8("wEnemyMonPartyPos")))
J.use("enemy", "HEAL_BELL")
check("I5 HEAL BELL heals the wild Pokemon only (the stale roster keeps its status)", gx.r8("wEnemyMonStatus") == 0 and gx.r8("wEnemyMon1Status") == 0x40 + 0 and gx.r8("wEnemyMon1Status", C("PARTYMON_STRUCT_LENGTH")) == 0x40,
      (gx.r8("wEnemyMonStatus"), gx.r8("wEnemyMon1Status"), gx.r8("wEnemyMon1Status", C("PARTYMON_STRUCT_LENGTH"))))
gx.w8("hWhoseTurn", 1)
gx.w8("wEnemyMonStatus", 0)
J.use("enemy", "BEAT_UP")
check("I5 a wild BEAT UP hits once (no multi-hit armed)", gx.r8("wEnemyNumAttacksLeft") == 0, gx.r8("wEnemyNumAttacksLeft"))
r = gx.call("JHasOtherMon", regs={"D": 1})
check("I5 JHasOtherMon says no other Pokemon in a wild battle", r["F"] & 0x80, r)
gx.w8("wIsInBattle", C("TRAINER_BATTLE"))
r = gx.call("JHasOtherMon", regs={"D": 1})
check("I5 ... and yes against a trainer who has them", not r["F"] & 0x80, r)
leave()

# ---------------------------------------------------------------- I2: the partner's PP in a link battle
J.wild(["TACKLE"], ["TACKLE", "SPLASH"], pp=20)
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wIsInBattle", C("TRAINER_BATTLE"))
gx.w8("wEnemyPartyCount", 1)
gx.w8("wEnemyMonPartyPos", 0)
L = C("PARTYMON_STRUCT_LENGTH")
for k in range(4):
    gx.w8("wEnemyMon1PP", 20, k)
gx.w8("wEnemyMoveListIndex", 0)
gx.w8("wEnemySelectedMove", C("TACKLE"))
gx.w8("wEnemySelectedMoveHi", 0)
used(1)
check("I2 the enemy's move lowers the partner's PP in the battle copy (link)", gx.r8("wEnemyMonPP", 0) == 19, gx.r8("wEnemyMonPP", 0))
check("I2 ... and in its party struct (a switch reloads from there)", gx.r8("wEnemyMon1PP", 0) == 19, gx.r8("wEnemyMon1PP", 0))
gx.w8("wEnemySelectedMove", C("STRUGGLE"))
used(1)
check("I2 STRUGGLE costs nothing", gx.r8("wEnemyMonPP", 0) == 19)
gx.w8("wEnemySelectedMove", C("TACKLE"))
gx.set_mem(gx.addr("wEnemyBattleStatus3"), gx.r8("wEnemyBattleStatus3") | 1 << C("TRANSFORMED"))
used(1)
check("I2 a transformed enemy lowers the battle copy only", gx.r8("wEnemyMonPP", 0) == 18 and gx.r8("wEnemyMon1PP", 0) == 19, (gx.r8("wEnemyMonPP", 0), gx.r8("wEnemyMon1PP", 0)))
gx.set_mem(gx.addr("wEnemyBattleStatus3"), gx.r8("wEnemyBattleStatus3") & ~(1 << C("TRANSFORMED")))
gx.w8("wEnemyMonPP", 0, 0)
used(1)
check("I2 a move with no PP left does not wrap around", gx.r8("wEnemyMonPP", 0) == 0, gx.r8("wEnemyMonPP", 0))
gx.w8("wLinkState", 0)
gx.w8("wEnemyMonPP", 20, 0)
used(1)
check("I2 outside a link battle the AI keeps its unlimited PP", gx.r8("wEnemyMonPP", 0) == 20, gx.r8("wEnemyMonPP", 0))
# SPITE in a link battle: the target's struct is lowered as the partner's own Game Boy lowers it
gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
gx.w8("wEnemyMonPP", 12, 0)
gx.w8("wEnemyMon1PP", 12, 0)
gx.w8("wEnemyUsedMove", C("TACKLE"))
gx.w8("wEnemyUsedMoveHi", 0)
J.set_state("player", "FLAGS", 0)
J.use("player", "SPITE")
lost = 12 - gx.r8("wEnemyMonPP", 0)
check("I2 SPITE lowers the enemy's PP by 2-5 and its party struct by the same", 2 <= lost <= 5 and gx.r8("wEnemyMon1PP", 0) == 12 - lost, (lost, gx.r8("wEnemyMon1PP", 0)))
leave()

# ---------------------------------------------------------------- I1: SKETCH
for case in ("link", "transformed", "substitute", "ok", "slot"):
    J.wild(["SKETCH", "TACKLE"] if case != "slot" else ["TACKLE", "SKETCH", "SPLASH"], ["SPLASH"])
    gx.w8("wEnemyUsedMove", C("SURF"))
    gx.w8("wEnemyUsedMoveHi", 0)
    if case == "link":
        gx.w8("wLinkState", C("LINK_STATE_BATTLING"))
    elif case == "transformed":
        gx.set_mem(gx.addr("wPlayerBattleStatus3"), gx.r8("wPlayerBattleStatus3") | 1 << C("TRANSFORMED"))
    elif case == "substitute":
        gx.set_mem(gx.addr("wEnemyBattleStatus2"), gx.r8("wEnemyBattleStatus2") | 1 << C("HAS_SUBSTITUTE_UP"))
    gx.w8("wPlayerMoveListIndex", 0 if case != "slot" else 0)  # (the slot that was used: for "slot", the TACKLE one, called by SLEEP TALK say)
    before = J.V.battle_moves("player")
    TEXTS.clear()
    J.use("player", "SKETCH")
    after = J.V.battle_moves("player")
    if case == "ok":
        check("I1 SKETCH works with none of the three guards (slot 0 becomes SURF)", after[0] == C("SURF") and after[1:] == before[1:], (before, after))
    elif case == "slot":
        check("I1 SKETCH called from another slot writes into the slot that holds SKETCH", after[1] == C("SURF") and after[0] == before[0] and after[2] == before[2], (before, after))
    else:
        # (a link battle's texts do not wait for a button: TEXTS stays empty there)
        check(f"I1 SKETCH fails ({case})", after == before and (case == "link" or said("chou")), (before, after, TEXTS))
    leave()

# ---------------------------------------------------------------- minor 3: a trapped enemy passes too (the player's pass ignores trapping)
J.wild(["SPLASH"], ["BATON_PASS"], hp=300, ehp=500)
gx.w8("wEnemyPartyCount", 2)
gx.w8("wIsInBattle", C("TRAINER_BATTLE"))
gx.w16("wEnemyMon1HP", 500, 0)
gx.w16("wEnemyMon1HP", 500, L)
gx.w8("wEnemyMonPartyPos", 0)
gx.w8("wEnemyPartySpecies", C("RATTATA"), 0)
gx.w8("wEnemyPartySpecies", C("RATTATA"), 1)
J.set_state("enemy", "FLAGS", 1 << T.MSF["TRAPPED"])
TEXTS.clear()
J.use("enemy", "BATON_PASS")
check("minor 3 a trapped enemy's BATON PASS goes through (the trap ends as it leaves)", gx.r8("wEnemyMonPartyPos") == 1 and not said("chou"), (gx.r8("wEnemyMonPartyPos"), TEXTS))
leave()

# ---------------------------------------------------------------- minor 6
# PROTECT fails when the foe went first, even if it did not use a move; the count restarts when the Pokemon did not move
J.wild(["PROTECT"], ["SPLASH"])
J.set_state("enemy", "MISC", 1 << 5)  # MSM_WENT
TEXTS.clear()
J.use("player", "PROTECT")
check("minor 6 PROTECT fails when the foe went first (it did not need to move)", not J.flag("player", "PROTECTED") and said("chou"), TEXTS)
J.set_state("enemy", "MISC", 0)
J.set_state("player", "PROTECT", 3)
J.set_state("player", "MISC", 0)  # it did not use a move this turn
gx.w8("hWhoseTurn", 0)
gx.call("JohtoEndTurn")
check("minor 6 a Pokemon that did not move starts its PROTECT count again", J.state("player", "PROTECT") == 0, J.state("player", "PROTECT"))
J.set_state("player", "PROTECT", 3)
J.set_state("player", "MISC", 1 << T.MSM["ACTED"])
gx.w8("hWhoseTurn", 0)
gx.call("JohtoEndTurn")
check("minor 6 ... and keeps it when it moved", J.state("player", "PROTECT") == 3, J.state("player", "PROTECT"))
leave()
# PRESENT's healing case rolls the hit test (PROTECT)
J.wild(["PRESENT"], ["SPLASH"])
gx.w16("wEnemyMonHP", 100)
J.set_state("enemy", "FLAGS", 1 << T.MSF["PROTECTED"])
load("PRESENT")
gx.w8("wPlayerMoveEffect", C("PRESENT_HEAL_EFFECT"))
gx.w8("wPlayerMoveAccuracy", 255)
gx.w8("wMoveMissed", 0)
TEXTS.clear()
gx.call("PresentHealEffect", max_frames=3000)
check("minor 6 PRESENT's heal does not reach a PROTECTed foe", gx.r16("wEnemyMonHP") == 100, gx.r16("wEnemyMonHP"))
leave()
# SWAGGER at +6
for attempt in range(12):  # SWAGGER has 85 % accuracy
    J.wild(["SWAGGER"], ["SPLASH"])
    gx.w8("wEnemyMonStatMods", 13, 0)
    TEXTS.clear()
    J.use("player", "SWAGGER")
    if gx.r8("wEnemyBattleStatus1") >> C("CONFUSED") & 1:
        break
    leave()
check("minor 6 SWAGGER on an Attack already at +6 says so (and the foe is still confused)", said("chou") and gx.r8("wEnemyBattleStatus1") >> C("CONFUSED") & 1 and gx.r8("wEnemyMonStatMods", 0) == 13, (TEXTS, gx.r8("wEnemyBattleStatus1")))
leave()
# PERISH SONG and ANTI-BRUIT (MODERN rules)
J.wild(["PERISH_SONG"], ["SPLASH"])
gx.w8("wOptions2", gx.r8("wOptions2") & ~(1 << C("BIT_GEN1_BATTLE_RULES")))
gx.w8("wEnemyAbility", C("ABILITY_SOUNDPROOF"))
J.use("player", "PERISH_SONG")
check("minor 6 PERISH SONG against an ANTI-BRUIT foe: stopped by the ability (nobody counts)", J.state("enemy", "PERISH") == 0 and J.state("player", "PERISH") == 0, (J.state("enemy", "PERISH"), J.state("player", "PERISH")))
leave()
J.wild(["PERISH_SONG"], ["SPLASH"])
gx.w8("wOptions2", gx.r8("wOptions2") & ~(1 << C("BIT_GEN1_BATTLE_RULES")))
gx.w8("wPlayerAbility", C("ABILITY_SOUNDPROOF"))
J.use("player", "PERISH_SONG")
check("minor 6 PERISH SONG by an ANTI-BRUIT user: the foe counts, the user does not", J.state("enemy", "PERISH") == 4 and J.state("player", "PERISH") == 0, (J.state("enemy", "PERISH"), J.state("player", "PERISH")))
leave()
# the ability rows of the new side effects
src = (T.REPO / "engine/battle/abilities.asm").read_text()
rules = src[src.index("AbilityEffectRules:"):src.index("AbilityShieldDustEffects:")]
shield = src[src.index("AbilityShieldDustEffects:"):src.index("AbilityEffectPre::")]
for eff in ("PARALYZE_100_EFFECT", "CONFUSION_100_EFFECT", "SWAGGER_EFFECT", "SNORE_EFFECT", "MUD_SLAP_EFFECT", "OCTAZOOKA_EFFECT"):
    check(f"minor 5 {eff} has an ability row", eff in rules)
for eff in ("PARALYZE_100_EFFECT", "CONFUSION_100_EFFECT", "SNORE_EFFECT", "MUD_SLAP_EFFECT", "OCTAZOOKA_EFFECT"):
    check(f"minor 5 ECRAN POUDRE stops {eff}", eff in shield)
check("minor 5 RUNE PROTECT stops SWAGGER's confusion", "SWAGGER_EFFECT, -1" in (T.REPO / "engine/battle/johto_move_hooks.asm").read_text())
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
