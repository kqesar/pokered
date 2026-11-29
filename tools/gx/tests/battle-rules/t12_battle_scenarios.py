"""12 + B in real battles (video): the BATTLE RULES option, waking up and moving
the same turn, thawing out, 1/8 poison damage, and a ball thrown with the modern
catch formula. Each scenario runs with MODERN then GEN 1 where it matters."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("t12_battle_scenarios", video=True)
gx.boot_debug()
GEN1 = gx.const("BIT_GEN1_BATTLE_RULES")
ACTED = ("EnemyCanExecuteMove", "EnemyCanExecuteChargingMove")
gx.watch(*ACTED)
ultra = gx.give_item("ULTRA_BALL", 10)
ok = True


def report(cond, text):
    global ok
    ok &= bool(cond)
    print(("OK   " if cond else "FAIL ") + text)


def rules(modern):
    gx.set_bit("wOptions2", GEN1, not modern)


def enemy_actions():
    return sum(gx.hits[a] for a in ACTED)


def start_battle(mon, level=100):
    gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
    gx.w8("wPartyMon1Status", 0)
    gx.w8("wCurEnemyLevel", level)
    gx.w8("wCurOpponent", gx.const(mon))
    assert gx.battle_menu(), "no battle"
    gx.w8("wBattleMonMoves", gx.const("GROWL"))  # harmless: the enemy survives
    gx.w8("wBattleMonPP", 40)          # (the party's PP carry over from battle to battle:
                                       # without PP, no turn, and no thaw check)


def end_battle():
    if gx.in_battle() and not gx.run_away():
        gx.win_battle()
    gx.settle()
    gx.wait_ready(extra=20)


# ---------------------------------------------------------------- option screen
gx.caption = "Options page 3"
report(gx.options_page(2), "options page 3 reached")
gx.tick(30)
gx.snap("01_options_page3")
gx.press("b", after=30)
gx.settle()

# ---------------------------------------------------------------- wake up and move
acted = {}
for modern in (True, False):
    rules(modern)
    gx.caption = f"Wake-up turn ({'MODERN' if modern else 'GEN 1'})"
    start_battle("SNORLAX")
    gx.w8("wEnemyMonStatus", 1)        # wakes up at the start of its next turn
    n = enemy_actions()
    gx.battle_turn()
    acted[modern] = enemy_actions() > n
    gx.snap(f"02_wake_{'modern' if modern else 'gen1'}")
    end_battle()
report(acted[True] and not acted[False],
       f"wake-up turn: enemy moved on waking up: modern {acted[True]}, gen 1 {acted[False]}")

# ---------------------------------------------------------------- poison 1/8
for modern in (True, False):
    rules(modern)
    gx.caption = f"Poison ({'MODERN' if modern else 'GEN 1'})"
    start_battle("SNORLAX")
    gx.w8("wEnemyMonStatus", 7)        # asleep: only the poison hurts Mewtwo
    gx.w8("wBattleMonStatus", 1 << gx.const("PSN"))
    hp0, maxhp = gx.r16("wBattleMonHP"), gx.r16("wBattleMonMaxHP")
    gx.battle_turn()
    lost = hp0 - gx.r16("wBattleMonHP")
    expect = 2 * (maxhp // 16) if modern else maxhp // 16   # modern: two 1/16 ticks, each rounded down
    report(lost == expect, f"poison {'modern' if modern else 'gen 1 '}: {lost} HP of {maxhp} "
                           f"(expected {expect})")
    gx.snap(f"03_poison_{'modern' if modern else 'gen1'}")
    gx.w8("wBattleMonStatus", 0)
    end_battle()

# ---------------------------------------------------------------- thaw out
rules(True)
gx.caption = "Thaw out (MODERN, 20%/turn)"
start_battle("SNORLAX")
gx.w8("wEnemyMonStatus", 1 << gx.const("FRZ"))
for turn in range(1, 41):               # 20%/turn: 0.8^40 = 0.01% of no thaw
    gx.battle_turn()
    if not gx.r8("wEnemyMonStatus") & (1 << gx.const("FRZ")):
        break
report(not gx.r8("wEnemyMonStatus") & (1 << gx.const("FRZ")), f"thawed out on turn {turn}")
gx.snap("04_thawed")
end_battle()

# ---------------------------------------------------------------- catch
rules(True)
gx.caption = "Ultra Ball, modern formula"
start_battle("PIDGEY", 5)
for throw in range(1, 11):          # about 2 throws in 3 catch (RNG): 10 throws, 3e-5 of none
    n = gx.hits["DisplayBattleMenu"]
    gx.press("down", after=10)         # ITEM
    gx.press("a", after=20)
    gx.until_called("DisplayListMenuID", None)
    gx.list_select(ultra)
    gx.press("a", after=20)
    gx.until(lambda: not gx.in_battle() or gx.hits["DisplayBattleMenu"] > n, max_frames=3000)
    if not gx.in_battle() or gx.on_screen("surnom"):  # caught: the nickname question follows
        break
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(10)
report(not gx.in_battle() or gx.on_screen("surnom"), f"Pidgey caught (throw {throw})")
gx.snap("05_catch")
gx.settle()
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
