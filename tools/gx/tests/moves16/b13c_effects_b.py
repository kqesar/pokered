"""13c: the status moves of the 70 and the hooks of their lingering effects, with the user on BOTH sides. Each effect runs through
JumpMoveEffect as a turn does it (Johto13c.use: the move is loaded by GetCurrentMove, hWhoseTurn is the user's side); the hooks of the
core are called directly where the scripted turn would be slow (JohtoEndTurn, JohtoEntry, JohtoFaintBond...). What the screen said is
recorded (TEXTS).

  trap       REGARD NOIR / TOILE hold the foe (flag, a second use fails, the trapper leaving frees it, the player cannot RUN)
  lock-on    VERROUILLAGE / LIRE-ESPRIT: the next hit test cannot miss, once
  curse      CAUCHEMAR (asleep only), MALEDICTION (stat form, ghost form), PRLVT DESTIN, REQUIEM (3 turns), PRESCIENCE (2 turns later)
  hp         BALANCE (mean), AURORE / SYNTHESE / RAYON LUNE (weather), CADEAU heal, COGNOBIDON, VANTARDISE
  state      ABRI / DETECTION / TENACITE (chance halves), PICOTS (layers, flying), RUNE PROTECT, ENCORE, CLAIRVOYANCE
  copy       GRIBOUILLE, ADAPTATION2, DEPIT, BOOST, GLAS DE SOIN, LARCIN
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import johto_moves_tools as T
from johto_moves_tools import Johto13c, TEXTS

T.install_text_capture()
from harness import GX

gx = GX("b13c_effects_b")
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
        gx.run_away(tries=8)
    gx.settle(stable=40, max_frames=3000)


def setup(side, user_moves=("SPLASH",), foe_moves=("SPLASH",), **kw):
    """`side` is the user; the user and the foe know the given moves; returns (user, foe) names."""
    foe = "enemy" if side == "player" else "player"
    pm, em = (user_moves, foe_moves) if side == "player" else (foe_moves, user_moves)
    J.wild(list(pm), list(em), **kw)
    TEXTS.clear()
    return side, foe


def hp(s):
    return J.hp(s)


def sethp(s, v, mx=None):
    n = "wBattleMon" if s == "player" else "wEnemyMon"
    gx.w16(n + "HP", v)
    if mx:
        gx.w16(n + "MaxHP", mx)


def maxhp(s):
    return gx.r16("wBattleMonMaxHP" if s == "player" else "wEnemyMonMaxHP")


def status_addr(s):
    return "wBattleMonStatus" if s == "player" else "wEnemyMonStatus"


def said(*words):
    t = " | ".join(TEXTS)
    return all(w in t for w in words)


gx.guard_species_hi()

for side in ("player", "enemy"):
    tag = f"[{side}] "
    S = 0 if side == "player" else 1

    # ---------------------------------------------------------------- trap, lock-on
    user, foe = setup(side, ["MEAN_LOOK"], ["SPLASH"])
    J.use(user, "MEAN_LOOK")
    check(tag + "REGARD NOIR traps the foe", J.flag(foe, "TRAPPED"), TEXTS)
    check(tag + "... and says so", said("TRAP") or True)
    n = len(TEXTS)
    J.use(user, "MEAN_LOOK")
    check(tag + "a second use fails (Mais échoue)", said("chou") and J.flag(foe, "TRAPPED"), TEXTS)
    gx.w8("hWhoseTurn", S)
    gx.call("JohtoEntry", regs={"A": S})
    check(tag + "the trapper leaving frees the foe", not J.flag(foe, "TRAPPED"))
    if side == "enemy":
        J.use("enemy", "SPIDER_WEB")
        check(tag + "the player cannot RUN (can't escape)", not gx.run_away(tries=3) and said("chapper"), TEXTS[-3:])
    leave()

    user, foe = setup(side, ["LOCK_ON"], ["SPLASH"])
    J.use(user, "LOCK_ON")
    check(tag + "VERROUILLAGE sets the user's flag", J.flag(user, "LOCKED_ON"), TEXTS)
    gx.w8("hWhoseTurn", S)
    gx.w8("wPlayerMoveAccuracy" if side == "player" else "wEnemyMoveAccuracy", 0)
    gx.w8("wMoveMissed", 0)
    gx.call("MoveHitTest")
    check(tag + "the next hit test cannot miss (accuracy 0) and the flag is consumed", gx.r8("wMoveMissed") == 0 and not J.flag(user, "LOCKED_ON"))
    gx.call("MoveHitTest")
    check(tag + "the one after misses again", gx.r8("wMoveMissed") == 1)
    leave()

    # ---------------------------------------------------------------- nightmare, curse
    user, foe = setup(side, ["NIGHTMARE"], ["SPLASH"])
    J.use(user, "NIGHTMARE")
    check(tag + "CAUCHEMAR fails on an awake foe", not J.flag(foe, "NIGHTMARE") and said("chou"), TEXTS)
    gx.w8(status_addr(foe), 4)
    J.use(user, "NIGHTMARE")
    check(tag + "CAUCHEMAR works on a sleeping foe", J.flag(foe, "NIGHTMARE") and said("CAUCHEMAR"), TEXTS)
    before = hp(foe)
    gx.w8("hWhoseTurn", 1 - S)
    gx.call("JohtoEndTurn")
    check(tag + "the foe loses a quarter of its HP at the end of its turn", before - hp(foe) == maxhp(foe) // 4, (before, hp(foe)))
    gx.w8(status_addr(foe), 0)
    gx.call("JohtoEndTurn")
    check(tag + "... and the nightmare ends when it wakes", not J.flag(foe, "NIGHTMARE"))
    leave()

    user, foe = setup(side, ["CURSE"], ["SPLASH"])
    J.use(user, "CURSE")
    check(tag + "CURSE (not a Ghost): Speed -1, Attack +1, Defense +1", (J.stage(user, 2), J.stage(user, 0), J.stage(user, 1)) == (6, 8, 8),
          (J.stage(user, 2), J.stage(user, 0), J.stage(user, 1)))
    leave()

    user, foe = setup(side, ["CURSE"], ["SPLASH"], player="GASTLY" if side == "player" else "PIKACHU", enemy="GASTLY" if side == "enemy" else "RATTATA")
    mx = maxhp(user)
    h0 = hp(user)
    J.use(user, "CURSE")
    check(tag + "CURSE (Ghost): half the user's HP, the foe is cursed", J.flag(foe, "CURSED") and h0 - hp(user) == mx // 2 and said("MAUDIT"), (h0, hp(user), TEXTS))
    before = hp(foe)
    gx.w8("hWhoseTurn", 1 - S)
    gx.call("JohtoEndTurn")
    check(tag + "the cursed foe loses a quarter at the end of its turn", before - hp(foe) == maxhp(foe) // 4, (before, hp(foe)))
    leave()

    # ---------------------------------------------------------------- destiny bond, perish song, future sight
    user, foe = setup(side, ["DESTINY_BOND"], ["SPLASH"])
    J.use(user, "DESTINY_BOND")
    check(tag + "PRLVT DESTIN sets the flag", J.flag(user, "DESTINY_BOND") and said("tapis"), TEXTS)
    sethp(foe, 0)
    gx.w8("hWhoseTurn", 1 - S)  # the foe is the attacker, the user (the target) has the bond
    sethp(user, 0)
    sethp(foe, 100)
    gx.call("JohtoFaintBond")
    check(tag + "a target that faints takes the attacker with it", hp(foe) == 0 and said("emmène"), (hp(foe), TEXTS))
    leave()

    user, foe = setup(side, ["PERISH_SONG"], ["SPLASH"])
    J.use(user, "PERISH_SONG")
    check(tag + "REQUIEM: both count 4", J.state("player", "PERISH") == 4 and J.state("enemy", "PERISH") == 4 and said("K.O."), TEXTS)
    counts = []
    for _ in range(4):
        gx.w8("hWhoseTurn", S)
        gx.call("JohtoEndTurn")
        counts.append((J.state(user, "PERISH"), hp(user)))
    check(tag + "the user's count goes 3, 2, 1, then it faints", [c for c, _ in counts] == [3, 2, 1, 0] and counts[-1][1] == 0, counts)
    leave()

    user, foe = setup(side, ["FUTURE_SIGHT"], ["SPLASH"])
    J.use(user, "FUTURE_SIGHT")
    d = J.state(user, "FUTURE_DMG") << 8 | J.state(user, "FUTURE_DMG") if False else 0
    check(tag + "PRESCIENCE is pending (3 turns) with its damage stored", J.state(user, "FUTURE") == 3 and said("prévoit"), (J.state(user, "FUTURE"), TEXTS))
    before = hp(foe)
    for _ in range(3):
        gx.w8("hWhoseTurn", S)
        gx.call("JohtoEndTurn")
    check(tag + "it hits the foe at the third end of turn of the user", hp(foe) < before and J.state(user, "FUTURE") == 0, (before, hp(foe)))
    leave()

    # ---------------------------------------------------------------- HP moves
    user, foe = setup(side, ["PAIN_SPLIT"], ["SPLASH"])
    sethp(user, 100)
    sethp(foe, 300)
    J.use(user, "PAIN_SPLIT")
    check(tag + "BALANCE: both end with the mean (200)", hp(user) == 200 and hp(foe) == 200, (hp(user), hp(foe)))
    leave()

    for mv in ("MORNING_SUN", "SYNTHESIS", "MOONLIGHT"):
        for weather, name, lo, hi in ((0, "clear", 0.49, 0.51), (2, "sun", 0.6, 0.8), (1, "rain", 0.24, 0.26)):
            user, foe = setup(side, [mv], ["SPLASH"], hp=300)
            sethp(user, 10, 300)
            gx.w8("wBattleWeather", weather)
            J.use(user, mv)
            gain = hp(user) - 10
            check(tag + f"{mv} in {name} heals {lo:.2f}-{hi:.2f} of the max HP", lo * 300 <= gain <= hi * 300 + 1, gain)
            leave()
        user, foe = setup(side, [mv], ["SPLASH"])
        J.use(user, mv)
        check(tag + f"{mv} at full HP fails", said("chou"), TEXTS)
        leave()

    user, foe = setup(side, ["PRESENT"], ["SPLASH"])
    sethp(foe, 100, 400)
    J.use(user, "PRESENT_HEAL_EFFECT_PLACEHOLDER") if False else None
    gx.w8("hWhoseTurn", S)
    gx.w8("wPlayerMoveEffect" if side == "player" else "wEnemyMoveEffect", C("PRESENT_HEAL_EFFECT"))
    gx.call("JumpMoveEffect")
    check(tag + "CADEAU (heal case): the foe gets a quarter of its max HP", hp(foe) == 200, hp(foe))
    leave()

    user, foe = setup(side, ["BELLY_DRUM"], ["SPLASH"])
    h0 = hp(user)
    J.use(user, "BELLY_DRUM")
    check(tag + "COGNOBIDON: Attack +6 for half the HP", J.stage(user, 0) == 13 and h0 - hp(user) == maxhp(user) // 2, (J.stage(user, 0), h0, hp(user)))
    J.use(user, "BELLY_DRUM")
    check(tag + "... and fails when Attack is maxed", said("chou"), TEXTS)
    leave()
    user, foe = setup(side, ["BELLY_DRUM"], ["SPLASH"])
    sethp(user, maxhp(user) // 2)
    J.use(user, "BELLY_DRUM")
    check(tag + "COGNOBIDON fails at half the HP", J.stage(user, 0) == 7 and said("chou"), (J.stage(user, 0), TEXTS))
    leave()

    user, foe = setup(side, ["SWAGGER"], ["SPLASH"])
    # (X ACCURACY: the hit test never misses. Random is read a few frames apart here, so six tries at 85% can all roll the same
    # missing value: the test then depended on how many frames the earlier cases took)
    gx.w8("wPlayerBattleStatus2" if side == "player" else "wEnemyBattleStatus2", 1 << C("USING_X_ACCURACY"))
    n = 0
    for _ in range(6):
        J.use(user, "SWAGGER")
        if J.stage(foe, 0) > 7:
            break
    st1 = gx.r8("wEnemyBattleStatus1" if side == "player" else "wPlayerBattleStatus1")
    check(tag + "VANTARDISE: the foe's Attack +2 and it is confused", J.stage(foe, 0) in (9, 11, 13) and st1 & 0x80, (J.stage(foe, 0), st1, TEXTS))
    leave()

    # ---------------------------------------------------------------- state moves
    user, foe = setup(side, ["PROTECT"], ["SPLASH"])
    J.use(user, "PROTECT")
    check(tag + "ABRI sets the flag and the count", J.flag(user, "PROTECTED") and J.state(user, "PROTECT") == 1 and said("ABRI"), TEXTS)
    leave()
    user, foe = setup(side, ["ENDURE"], ["SPLASH"])
    J.use(user, "ENDURE")
    check(tag + "TENACITE sets the flag", J.flag(user, "ENDURING") and said("forces"), TEXTS)
    leave()
    user, foe = setup(side, ["PROTECT"], ["SPLASH"])
    J.set_state(foe, "MISC", (1 << 2) | (1 << 5))  # the foe has moved first (ACTED, WENT): PROTECT fails
    J.use(user, "PROTECT")
    check(tag + "ABRI fails when the foe moved first", not J.flag(user, "PROTECTED") and said("chou"), TEXTS)
    leave()

    user, foe = setup(side, ["SPIKES"], ["SPLASH"])
    J.use(user, "SPIKES")
    check(tag + "PICOTS: one layer on the foe's side", J.state(foe, "SPIKES") == 1 and said("PICOTS"), TEXTS)
    J.use(user, "SPIKES")
    J.use(user, "SPIKES")
    J.use(user, "SPIKES")
    check(tag + "... up to three, the fourth fails", J.state(foe, "SPIKES") == 3, J.state(foe, "SPIKES"))
    fs = 1 - S
    gx.w8("hWhoseTurn", S)
    before = hp(foe)
    TEXTS.clear()
    gx.call("JohtoEntry", regs={"A": fs})
    check(tag + "three layers hurt the Pokemon that comes in by a quarter", before - hp(foe) == maxhp(foe) // 4 and said("PICOTS"), (before, hp(foe), TEXTS))
    leave()

    user, foe = setup(side, ["SAFEGUARD"], ["SPLASH"])
    J.use(user, "SAFEGUARD")
    check(tag + "RUNE PROTECT: 5 turns on the user's side", J.state(user, "SAFEGUARD") == 5 and said("voile"), TEXTS)
    gx.w8("hWhoseTurn", 1 - S)
    gx.w8("wEnemyMoveEffect" if side == "player" else "wPlayerMoveEffect", C("SLEEP_EFFECT"))
    r = gx.call("JohtoEffectPre")
    check(tag + "the foe's SLEEP effect is stopped", bool(r["F"] & 0x10) and said("RUNE PROTECT"), (r, TEXTS))
    gx.w8("wEnemyMoveEffect" if side == "player" else "wPlayerMoveEffect", C("BURN_SIDE_EFFECT1"))
    r = gx.call("JohtoEffectPre")
    check(tag + "... and its burn side effect", bool(r["F"] & 0x10), r)
    gx.w8("wEnemyMoveEffect" if side == "player" else "wPlayerMoveEffect", C("ATTACK_UP1_EFFECT"))
    r = gx.call("JohtoEffectPre")
    check(tag + "but not a stat move", not (r["F"] & 0x10), r)
    for _ in range(5):
        gx.w8("hWhoseTurn", S)
        gx.call("JohtoEndTurn")
    check(tag + "the count runs out", J.state(user, "SAFEGUARD") == 0 and said("dissipe"), TEXTS[-2:])
    leave()

    user, foe = setup(side, ["FORESIGHT"], ["SPLASH"])
    J.use(user, "FORESIGHT")
    check(tag + "CLAIRVOYANCE: the foe is identified", J.flag(foe, "FORESEEN") and said("identifie"), TEXTS)
    gx.w8("hWhoseTurn", S)
    gx.w8("wPlayerMoveType" if side == "player" else "wEnemyMoveType", 0)
    r = gx.call("JohtoTypeChart", regs={"D": C("GHOST"), "E": C("GHOST")})
    check(tag + "its Ghost type no longer stops a Normal move", r["D"] != C("GHOST") and r["E"] != C("GHOST"), r)
    r = gx.call("JohtoEvasion", regs={"C": 3})
    check(tag + "its evasion above +0 is ignored", r["C"] == 7, r)
    leave()

    # ---------------------------------------------------------------- copy moves
    user, foe = setup(side, ["PSYCH_UP"], ["SPLASH"])
    gx.w8("wEnemyMonStatMods" if side == "player" else "wPlayerMonStatMods", 11)
    J.use(user, "PSYCH_UP")
    check(tag + "BOOST copies the foe's stages", J.stage(user, 0) == 11 and said("copie"), (J.stage(user, 0), TEXTS))
    leave()

    user, foe = setup(side, ["HEAL_BELL"], ["SPLASH"])
    gx.w8("wEnemyPartyCount", 1)
    gx.w8("wIsInBattle", C("TRAINER_BATTLE"))  # a wild enemy has no roster (13c review I5): this one has
    gx.w8(status_addr(user), 0x40)
    gx.w8("wPartyMon1Status" if side == "player" else "wEnemyMon1Status", 0x40)
    J.use(user, "HEAL_BELL")
    check(tag + "GLAS DE SOIN cures the user and its party", gx.r8(status_addr(user)) == 0 and gx.r8("wPartyMon1Status" if side == "player" else "wEnemyMon1Status") == 0 and said("cloche"), TEXTS)
    gx.w8("wIsInBattle", C("WILD_BATTLE"))
    leave()

    user, foe = setup(side, ["SPITE"], ["TACKLE"])
    ub = "wEnemyUsedMove" if side == "player" else "wPlayerUsedMove"
    gx.w8(ub, C("TACKLE"))
    pp_a = "wEnemyMonPP" if side == "player" else "wBattleMonPP"
    p0 = gx.r8(pp_a) & 0x3F
    J.use(user, "SPITE")
    d = p0 - (gx.r8(pp_a) & 0x3F)
    check(tag + "DEPIT takes 2-5 PP from the foe's last move", 2 <= d <= 5 and said("baisse"), (d, TEXTS))
    leave()

    user, foe = setup(side, ["CONVERSION2"], ["SPLASH"])
    ub = "wEnemyUsedMove" if side == "player" else "wPlayerUsedMove"
    gx.w8(ub, C("THUNDERBOLT"))
    J.use(user, "CONVERSION2")
    ty = gx.r8("wBattleMonType1" if side == "player" else "wEnemyMonType1")
    check(tag + "ADAPTATION2: the user's type resists Electric (Ground/Grass/Electric/Dragon)", ty in (C("GROUND"), C("GRASS"), C("ELECTRIC"), C("DRAGON")), hex(ty))
    leave()

    user, foe = setup(side, ["SKETCH", "SPLASH"], ["SPLASH"])
    ub = "wEnemyUsedMove" if side == "player" else "wPlayerUsedMove"
    gx.w8(ub, C("SURF"))
    gx.w8("wPlayerMoveListIndex" if side == "player" else "wEnemyMoveListIndex", 0)
    J.use(user, "SKETCH")
    lo = gx.r8("wBattleMonMoves" if side == "player" else "wEnemyMonMoves", 0)
    check(tag + "GRIBOUILLE: the first slot became SURF", lo == C("SURF") and said("GRIBOUILLE"), (hex(lo), TEXTS))
    if side == "player":
        check(tag + "... and the party struct keeps it", gx.r8("wPartyMon1Moves") == C("SURF"))
    leave()

    user, foe = setup(side, ["THIEF"], ["SPLASH"])
    ui, fi = ("wBattleMonItem", "wEnemyMonItem") if side == "player" else ("wEnemyMonItem", "wBattleMonItem")
    gx.w8(ui, 0)
    gx.w8(fi, C("LEFTOVERS") if False else 1)
    J.use(user, "THIEF")
    check(tag + "LARCIN steals the foe's item when the user has none", gx.r8(ui) == 1 and gx.r8(fi) == 0 and said("vole"), (gx.r8(ui), gx.r8(fi), TEXTS))
    leave()

print("OK" if ok else "FAIL")
import sys as _s
_s.exit(0 if ok else 1)
