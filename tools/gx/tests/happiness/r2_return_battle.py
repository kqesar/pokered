"""B5.10 Return / Frustration in real battles: the damage dealt at happiness 0 / 70 / 255
(MODERN and GEN 1 rules), the FIGHT menu showing the real power and the French names,
the enemy using them (happiness 70 in a wild battle), Mirror Move copying one (the copier's
happiness counts), and Metronome picking the two new IDs (and refusing the IDs above).

Damage is checked against the formula within the random factor (217..255 / 255); critical
hits are stubbed out, the foe sleeps, its HP is refilled before each turn, and the stats are
set low enough to avoid the 4x scaling."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("r2_return_battle")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
C = gx.const
RETURN, FRUSTRATION, MIRROR_MOVE, METRONOME = C("RETURN"), C("FRUSTRATION"), C("MIRROR_MOVE"), C("METRONOME")
GEN1 = C("BIT_GEN1_BATTLE_RULES")
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
ret_power = lambda h: max(1, h * 10 // 25)
fru_power = lambda h: max(1, (255 - h) * 10 // 25)
power_of = {RETURN: ret_power, FRUSTRATION: fru_power}


def damage(level, power, atk, dfn):
    return min((2 * level // 5 + 2) * power * atk // dfn // 50, 997) + 2


def in_range(observed, expected):
    return expected * 217 // 255 <= observed <= expected


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what}")


def moves_of(*ids):
    for i in range(4):
        gx.w8("wBattleMonMoves", ids[i] if i < len(ids) else 0, i)
        gx.w8("wBattleMonPP", 20 if i < len(ids) else 0, i)


def set_stats():
    gx.w16("wBattleMonAttack", 150)
    gx.w16("wBattleMonDefense", 100)
    gx.w16("wEnemyMonAttack", 150)
    gx.w16("wEnemyMonDefense", 100)
    gx.w8("wBattleMonLevel", 100)
    gx.w8("wEnemyMonLevel", 100)
    gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
    gx.w16("wEnemyMonHP", 900)
    gx.w8("wEnemyMonItem", 0)           # (the wild RONFLEX holds RESTES since B9.5: it would heal)
    gx.w16("wEnemyMonMaxHP", 900)
    gx.w8("wEnemyMonStatus", 7)         # asleep: it does not act
    gx.w8("wBattleMonStatus", 0)
    gx.w8("wBattleMonType1", C("PSYCHIC_TYPE"))
    gx.w8("wBattleMonType2", C("PSYCHIC_TYPE"))   # no STAB for Normal moves
    gx.w8("wEnemyMonType1", C("WATER"))
    gx.w8("wEnemyMonType2", C("WATER"))   # neutral to Normal, no STAB for its Normal moves


def start(rules_gen1, enemy_moves=None):
    gx.set_bit("wOptions2", GEN1, rules_gen1)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurEnemyLevel", 100)
    gx.w8("wCurOpponent", C("SNORLAX"))
    need(gx.battle_menu(), "no battle")
    set_stats()
    if enemy_moves:
        gx.w8("wEnemyMonMoves", enemy_moves[0])
        for i in (1, 2, 3):
            gx.w8("wEnemyMonMoves", 0, i)
        gx.w8("wEnemyMonPP", 20)


def end():
    if gx.in_battle() and not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)


def pick(slot):
    """FIGHT menu: put the cursor on move `slot` (wCurrentMenuItem is 1-based there; the
    harness's menu_select reads it as 0-based, so it only suits a single-move list)."""
    for _ in range(8):
        if gx.r8("wCurrentMenuItem") == slot + 1:
            return
        gx.press("down", after=10)


def turn(slot=0):
    """From the battle menu: FIGHT, move `slot`, play the turn up to the next battle menu
    (True) or the end of the battle (False)."""
    n = gx.hits["DisplayBattleMenu"]
    gx.press("a", after=10)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
    pick(slot)
    gx.press("a", after=10)
    gx.until(lambda: gx.hits["DisplayBattleMenu"] > n or not gx.in_battle(), max_frames=4000)
    if gx.in_battle():
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.tick(10)
    return gx.in_battle()


def my_turn(slot=0):
    """One player turn; returns the HP lost by the foe (0 = missed: the caller retries)."""
    set_stats()
    hp0 = gx.r16("wEnemyMonHP")
    turn(slot)
    return hp0 - gx.r16("wEnemyMonHP")


gx.caption = "Return / Frustration in battle"
gx.set_bit("wOptions2", GEN1, False)
check("Mewtwo leads (level 100)", gx.r8("wPartyMon1Level") == 100)
stub = gx.stub("CriticalHitTest")
stub.__enter__()
gx.w8("wCriticalHitOrOHKO", 0)

# ---------------------------------------------------------------- the player's moves
for gen1 in (False, True):
    label = "GEN 1" if gen1 else "MODERN"
    start(gen1)
    moves_of(RETURN, FRUSTRATION)
    for happiness in (0, 70, 255):
        for slot, move in ((0, RETURN), (1, FRUSTRATION)):
            P = power_of[move](happiness)
            gx.w8("wBattleMonHappiness", happiness)
            gx.w8("wPartyMon1Happiness", happiness)
            lost = 0
            for _ in range(6):
                lost = my_turn(slot)
                if lost:
                    break
            exp = damage(100, P, 150, 100)
            name = "Return" if move == RETURN else "Frustration"
            check(f"{label}: {name} at {happiness} (power {P}) lost {lost} HP, expected {exp * 217 // 255}..{exp}",
                  in_range(lost, exp), (lost, exp))
            if (happiness, slot) == (255, 0):
                gx.snap(f"battle_{label.replace(' ', '').lower()}_return_255")
    check(f"{label}: the happiness itself is unchanged by using the moves", gx.r8("wPartyMon1Happiness") == 255)
    end()

# ---------------------------------------------------------------- FIGHT menu: real power, French names
start(False)
moves_of(RETURN, FRUSTRATION, C("TACKLE"))
gx.w8("wBattleMonHappiness", 70)
gx.press("a", after=10)                                  # FIGHT
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.tick(20)
rows = [gx.screen_text(0, r) for r in range(18)]
names = " ".join(rows)
check("FIGHT menu lists RETOUR, FRUSTRATION and CHARGE", "RETOUR" in names and "FRUSTRATION" in names and "CHARGE" in names, rows[12:18])
info = {}
for slot, label in ((0, "RETOUR"), (1, "FRUSTRATION"), (2, "CHARGE")):
    pick(slot)
    gx.tick(20)
    info[label] = gx.screen_text(0, 10, 12)
    gx.snap(f"fight_menu_70_{label.lower()}")
print("info rows:", info)
check("FIGHT menu: RETOUR at 70 shows P 28", info["RETOUR"].startswith("│P 28 100%"), info["RETOUR"])
check("FIGHT menu: FRUSTRATION at 70 shows P 74", info["FRUSTRATION"].startswith("│P 74 100%"), info["FRUSTRATION"])
check("FIGHT menu: CHARGE (Tackle) keeps its 40", info["CHARGE"].startswith("│P 40 100%"), info["CHARGE"])
gx.w8("wBattleMonHappiness", 255)                         # the info follows the happiness on the next cursor move
pick(1)
gx.press("down", after=20)                                # CHARGE
gx.press("down", after=20)                                # back to RETOUR
check("FIGHT menu: RETOUR at 255 shows 102", gx.screen_text(0, 10, 12).startswith("│P102 100%"), gx.screen_text(0, 10, 12))
gx.snap("fight_menu_255_retour")
pick(1)
gx.tick(20)
# power 1 reads "---" there, as for the fixed-damage moves (the menu cannot tell them apart)
check("FIGHT menu: FRUSTRATION at 255 (power 1) shows ---", gx.screen_text(0, 10, 12).startswith("│P--- 100%"), gx.screen_text(0, 10, 12))
gx.press("b", after=20)
gx.w8("wBattleMonHappiness", 70)
end()

# ---------------------------------------------------------------- the enemy uses them
for gen1 in (False, True):
    label = "GEN 1" if gen1 else "MODERN"
    for move in (RETURN, FRUSTRATION):
        start(gen1, [move])
        base_happiness = gx.r8("wEnemyMonHappiness")
        check(f"{label}: a wild battle mon starts at 70", base_happiness == 70, base_happiness)
        for happiness in (70, 0, 255):
            gx.w8("wEnemyMonHappiness", happiness)
            P = power_of[move](happiness)
            lost = 0
            for _ in range(6):
                set_stats()
                gx.w8("wEnemyMonStatus", 0)
                gx.w8("wBattleMonStatus", 7)               # the player sleeps: it is the foe's move
                gx.w8("wEnemyMonMoves", move)
                gx.w8("wEnemyMonPP", 20)
                gx.w16("wBattleMonHP", gx.r16("wBattleMonMaxHP"))
                hp0 = gx.r16("wBattleMonHP")
                turn(0)
                lost = hp0 - gx.r16("wBattleMonHP")
                if lost:
                    break
            exp = damage(100, P, 150, 100)
            check(f"{label}: enemy {'Return' if move == RETURN else 'Frustration'} at {happiness} (power {P}): "
                  f"{lost} HP of {exp * 217 // 255}..{exp}", in_range(lost, exp), (lost, exp))
        end()

# ---------------------------------------------------------------- Mirror Move copies the foe's move
start(False, [RETURN])
moves_of(MIRROR_MOVE, C("TACKLE"))
gx.w8("wBattleMonHappiness", 255)
gx.w8("wEnemyMonHappiness", 0)                            # the foe's own Return would be power 1
# turn 1: the foe is awake and uses Return (the player's Tackle is slower than nothing: it may or may not go first)
set_stats()
gx.w8("wEnemyMonStatus", 0)
turn(1)
check("the foe used Return", gx.r8("wEnemyUsedMove") == RETURN, gx.r8("wEnemyUsedMove"))
lost = 0
for _ in range(6):
    set_stats()
    hp0 = gx.r16("wEnemyMonHP")
    gx.w8("wEnemyMonStatus", 7)
    turn(0)                                                # Mirror Move
    lost = hp0 - gx.r16("wEnemyMonHP")
    if lost:
        break
exp = damage(100, ret_power(255), 150, 100)
check(f"Mirror Move copies Return with the copier's happiness (255 -> power 102): {lost}", in_range(lost, exp), (lost, exp))
end()

# ---------------------------------------------------------------- Metronome picks the new IDs
bank, addr = gx.sym["MetronomePickMove.pickMoveLoop"]
seq = []
rf = gx.pb.register_file


def force(_):
    if seq:
        rf.A = seq.pop(0)


gx.pb.hook_register(bank, addr + 3, force, None)          # right after `call BattleRandom`
start(False)
moves_of(METRONOME)
for chosen, name in ((RETURN, "Return"), (FRUSTRATION, "Frustration")):
    for happiness in (0, 255):
        gx.w8("wBattleMonHappiness", happiness)
        P = power_of[chosen](happiness)
        lost = 0
        for _ in range(6):
            seq[:] = [C("NUM_ATTACKS") + 1, 0xFF, chosen]  # IDs above NUM_ATTACKS are refused, then the chosen
            lost = my_turn(0)
            if lost:
                break
        exp = damage(100, P, 150, 100)
        check(f"Metronome -> {name} at {happiness} (power {P}): {lost} HP, expected {exp * 217 // 255}..{exp}; "
              f"the refused IDs were skipped", in_range(lost, exp) and not seq, (lost, exp, seq))
gx.snap("metronome_return")
# random picks: up to 60 turns that must never crash or freeze (about 1 % are the new moves)
gx.pb.hook_deregister(bank, addr + 3)
turns, seen = 0, set()
for t in range(60):
    set_stats()
    gx.w8("wBattleMonPP", 20)
    gx.w8("wBattleMonMoves", METRONOME)
    alive = turn(0)
    turns += 1
    seen.add(gx.r8("wPlayerMoveNum"))
    if not alive:                                          # Whirlwind, Teleport... end a wild battle: a new one, the 60 turns go on
        start(False)                                       # (pinned: one random draw out of 40 or so ended the first turns)
        moves_of(METRONOME)
        alive = True
check(f"{turns} random Metronome turns: every move picked is a real move", max(seen) <= C("NUM_ATTACKS"),
      sorted(seen))
# the battle either ended (a move like Whirlwind or Teleport: back on the map) or each of the 60 turns came
# back to the battle menu (`alive`): both are "the game still answers". Which one depends on the random draws,
# so it must not be asked to leave the battle here (end() below does it).
check("the game still answers after them", turns >= 3 and (alive or gx.settle()), turns)
end()

stub.__exit__(None, None, None)
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
