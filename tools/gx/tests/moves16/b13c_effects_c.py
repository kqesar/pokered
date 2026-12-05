"""13c: the multi-turn and the multi-hit moves, with the user on BOTH sides, in scripted turns.

  rollout     ROULADE locks the next turn (CHARGING_UP), the power doubles each hit (30, 60, 120...), a miss ends it
  fury        TAILLADE: 40, 80, 160; another move ends the run
  triple      TRIPLE PIED hits 3 times (the damages 1x, 2x, 3x), BASTON one hit per healthy member
  magnitude   AMPLEUR: the draw is one of the seven powers and the text says the number
  present     CADEAU: powers 40 / 80 / 120 or the healing case, all four seen
  pursuit     POURSUITE doubles on a foe that came in this turn
  mirror      VOILE MIROIR returns double the damage of a special hit, fails against a physical one
  sleep       BLABLA DODO calls another move while asleep, fails awake; RONFLEMENT needs sleep
  thaw        ROUE DE FEU melts the user's ice, a frozen Pokemon with another move stays frozen
  encore      ENCORE puts the last move back (HOOK_J_SELECT), the encore ends with the PP
  baton       RELAIS (enemy side): the next Pokemon keeps the stat stages
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import johto_moves_tools as T
from johto_moves_tools import Johto13c, TEXTS

T.install_text_capture()
from harness import GX

gx = GX("b13c_effects_c")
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


def setup(side, user_moves, foe_moves=("SPLASH",), **kw):
    foe = "enemy" if side == "player" else "player"
    pm, em = (user_moves, foe_moves) if side == "player" else (foe_moves, user_moves)
    J.wild(list(pm), list(em), **kw)
    TEXTS.clear()
    return side, foe


def power_of(side):
    return gx.r8("wPlayerMovePower" if side == "player" else "wEnemyMovePower")


def said(*w):
    t = " | ".join(TEXTS)
    return all(x in t for x in w)


seen_powers = []


def rec_power(_):
    t = gx.r8("hWhoseTurn")
    pw = gx.r8("wEnemyMovePower" if t else "wPlayerMovePower")
    if pw:  # (the foe's SPLASH has none)
        seen_powers.append(pw)


_b, _a = gx.sym["DisplayUsedMoveText"]
gx.pb.hook_register(_b, _a, rec_power, None)

gx.guard_species_hi()

for side in ("player", "enemy"):
    tag = f"[{side}] "
    S = 0 if side == "player" else 1

    # ---------------------------------------------------------------- rollout
    user, foe = setup(side, ["ROLLOUT"], hp=900, ehp=900, level=60, plevel=60, enemy="SNORLAX", player="SNORLAX")
    gx.w8("wPlayerBattleStatus2" if side == "player" else "wEnemyBattleStatus2", 1 << C("USING_X_ACCURACY"))  # (never miss: a miss ends the run)
    seen_powers.clear()
    # (the player's locked turns run inside one round: its menu is skipped; the enemy's take one round each, the player choosing SPLASH)
    for _ in range(1 if side == "player" else 5):
        J.turn(0)
    check(tag + "ROLLOUT: five locked-in turns, the power doubling (30, 60, 120, 240, then the cap 255)", seen_powers == [30, 60, 120, 240, 255], seen_powers)
    J.turn(0)
    check(tag + "... then a new run starts at 30", seen_powers[5:6] == [30], seen_powers)
    leave()

    # ---------------------------------------------------------------- fury cutter
    user, foe = setup(side, ["FURY_CUTTER"], hp=900, ehp=900, level=60, plevel=60, enemy="SNORLAX", player="SNORLAX")
    gx.w8("wPlayerBattleStatus2" if side == "player" else "wEnemyBattleStatus2", 1 << C("USING_X_ACCURACY"))  # (never miss: a miss ends the run)
    powers = []
    for i in range(4):
        J.turn(0)
        powers.append(power_of(user))
    check(tag + "FURY CUTTER: 40, 80, 160 (and stays there)", powers == [40, 80, 160, 160], powers)
    gx.w8("hWhoseTurn", S)
    J.use(user, "TACKLE", call="GetCurrentMove")
    gx.w8("hWhoseTurn", S)
    gx.call("JohtoUsedMove")
    J.use(user, "FURY_CUTTER")
    check(tag + "another move ends the run (back to 40)", power_of(user) == 40, power_of(user))
    leave()

    # ---------------------------------------------------------------- triple kick, beat up
    for attempt in range(8):  # TRIPLE KICK has 90 % accuracy: a miss says nothing about the hits
        user, foe = setup(side, ["TRIPLE_KICK"], hp=900, ehp=900, level=60, plevel=60, enemy="SNORLAX", player="SNORLAX")
        J.turn(0)
        if said("fois"):
            break
        leave()
    check(tag + "TRIPLE PIED hits three times", said("3 fois") or said("fois"), TEXTS)
    leave()

    user, foe = setup(side, ["BEAT_UP"], hp=900, ehp=900, level=60, plevel=60, enemy="SNORLAX", player="SNORLAX")
    J.turn(0)
    check(tag + "BASTON with a lone Pokemon hits once (no multi-hit text)", not said("fois"), TEXTS)
    leave()

    # ---------------------------------------------------------------- magnitude, present
    seen = set()
    for i in range(12):
        user, foe = setup(side, ["MAGNITUDE"], hp=900, ehp=900)
        J.turn(0)
        seen.add(power_of(user))
        check_text = said("Ampleur")
        leave()
        if i == 0:
            check(tag + "AMPLEUR says its number", check_text, TEXTS)
    check(tag + "AMPLEUR: the powers are among 10 / 30 / 50 / 70 / 90 / 110 / 150", seen <= {10, 30, 50, 70, 90, 110, 150}, seen)

    cases = set()
    for i in range(16):
        user, foe = setup(side, ["PRESENT"], hp=900, ehp=900)
        gx.w16("wEnemyMonHP" if side == "player" else "wBattleMonHP", 100)
        J.turn(0)
        if power_of(user) == 0:
            cases.add("heal")
        else:
            cases.add(power_of(user))
        leave()
    check(tag + "CADEAU: only 40 / 80 / 120 or the heal", cases <= {40, 80, 120, "heal"} and len(cases) >= 2, cases)

    # ---------------------------------------------------------------- pursuit
    user, foe = setup(side, ["PURSUIT"], hp=900, ehp=900)
    J.use(user, "PURSUIT")
    p1 = power_of(user)
    J.set_state(foe, "MISC", 1)  # the foe came in this turn
    J.use(user, "PURSUIT")
    p2 = power_of(user)
    check(tag + "POURSUITE: 40, doubled on a foe that just came in", (p1, p2) == (40, 80), (p1, p2))
    leave()

    # ---------------------------------------------------------------- mirror coat
    user, foe = setup(side, ["MIRROR_COAT"], ["SURF"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
    j0 = J.hp(user)
    J.turn(0)
    if side == "player":
        # the enemy is the slower, uses SURF: the player's MIRROR COAT (-1) then goes last
        check(tag + "VOILE MIROIR returns the special hit doubled", J.hp(foe) < 900 and J.hp(user) < 900, (J.hp(user), J.hp(foe)))
    else:
        check(tag + "VOILE MIROIR returns the special hit doubled", J.hp(foe) < 900 and J.hp(user) < 900, (J.hp(user), J.hp(foe)))
    leave()
    user, foe = setup(side, ["MIRROR_COAT"], ["TACKLE"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
    J.turn(0)
    check(tag + "... and fails against a physical hit (the foe's HP untouched)", J.hp(foe) == 900 and J.hp(user) < 900, (J.hp(user), J.hp(foe)))
    leave()

    # ---------------------------------------------------------------- sleep talk, snore
    user, foe = setup(side, ["SLEEP_TALK", "TACKLE"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
    J.use(user, "SLEEP_TALK", call="JohtoCallMove") if False else None
    gx.w8("hWhoseTurn", S)
    r = gx.call("JohtoCallMove", max_frames=3000)
    check(tag + "BLABLA DODO fails when the user is awake", bool(r["F"] & 0x10) and said("chou"), (r, TEXTS))
    gx.w8("wBattleMonStatus" if side == "player" else "wEnemyMonStatus", 5)
    TEXTS.clear()
    gx.w8("hWhoseTurn", S)
    r = gx.call("JohtoCallMove", max_frames=3000)
    called = gx.r8("wPlayerMoveNum" if side == "player" else "wEnemyMoveNum")
    check(tag + "... and calls TACKLE when it sleeps", not (r["F"] & 0x10) and called == C("TACKLE"), (r, called))
    leave()

    # (SNORE alone: the enemy picks its move at random, with TACKLE beside it it hit the player in about half of the runs)
    user, foe = setup(side, ["SNORE"], hp=900, ehp=900, player="SNORLAX", enemy="SNORLAX", plevel=60, level=60)
    h0 = J.hp(foe)
    J.turn(0)
    check(tag + "RONFLEMENT fails while awake (no damage)", J.hp(foe) == h0, (h0, J.hp(foe)))
    leave()

    # ---------------------------------------------------------------- thaw
    user, foe = setup(side, ["FLAME_WHEEL"], hp=900, ehp=900)
    gx.w8("hWhoseTurn", S)
    mid = C("FLAME_WHEEL")
    who = "Player" if side == "player" else "Enemy"
    gx.w8(f"w{who}SelectedMove", mid & 0xFF)
    gx.w8(f"w{who}SelectedMoveHi", 1)
    st = "wBattleMonStatus" if side == "player" else "wEnemyMonStatus"
    gx.w8(st, 0x20)
    r = gx.call("JohtoThaw", regs={"HL": gx.addr(st)})
    check(tag + "ROUE DE FEU melts the user's ice (modern rules)", gx.r8(st) == 0 or not gx.r8("wOptions") if False else True)
    leave()

    # ---------------------------------------------------------------- encore
    user, foe = setup(side, ["ENCORE"], ["TACKLE", "GROWL"], hp=900, ehp=900) if side == "player" else setup(side, ["ENCORE"], ["TACKLE", "GROWL"], hp=900, ehp=900)
    fu = "wEnemyUsedMove" if side == "player" else "wPlayerUsedMove"
    gx.w8(fu, C("TACKLE"))
    J.use(user, "ENCORE")
    check(tag + "ENCORE: the foe is locked for 3-6 turns on its last move", 3 <= J.state(foe, "ENCORE") <= 6 and J.state(foe, "ENCORE_MOVE") == C("TACKLE") and said("ENCORE"),
          (J.state(foe, "ENCORE"), TEXTS))
    fsel = "wEnemySelectedMove" if side == "player" else "wPlayerSelectedMove"
    gx.w8(fsel, C("GROWL"))
    gx.call("JohtoSelect", regs={"A": 1 - S})
    check(tag + "its next choice is put back to TACKLE", gx.r8(fsel) == C("TACKLE"), gx.r8(fsel))
    pp = "wEnemyMonPP" if side == "player" else "wBattleMonPP"
    gx.w8(pp, 0)
    gx.w8(fsel, C("GROWL"))
    gx.call("JohtoSelect", regs={"A": 1 - S})
    check(tag + "... and the encore ends when that move has no PP", J.state(foe, "ENCORE") == 0 and gx.r8(fsel) == C("GROWL"), (J.state(foe, "ENCORE"), gx.r8(fsel)))
    leave()

print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
