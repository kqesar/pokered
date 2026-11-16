"""G2: HARD mode and level cap (debug ROM): unit tests of the cap and the trainer
level bonus, Rare Candy at the cap, and a HARD trainer battle (levels, no items)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("g2_difficulty", video=True)
gx.boot_debug()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput")
ok = True
HARD, CAP = 1, 2


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def cap(settings, badges, level=5, hof=False):
    gx.w8("wGameSettings", settings)
    gx.w8("wObtainedBadges", badges)
    gx.set_event("EVENT_BEAT_ELITE_FOUR", hof)
    return gx.call("GetLevelCapFar", {"E": level})["D"]


# ---------------------------------------------------------------- unit tests
check("old saves ($ff): no cap", cap(0xFF, 0) == 100, cap(0xFF, 0))
check("cap off", cap(0, 0) == 100, cap(0, 0))
check("0 badges: Brock's Onix", cap(CAP, 0) == 14, cap(CAP, 0))
check("3 badges: Erika's Vileplume", cap(CAP, 0b111) == 29, cap(CAP, 0b111))
check("8 badges: the Champion", cap(CAP, 0xFF) == 65, cap(CAP, 0xFF))
check("HARD, 3 badges: +10%", cap(CAP | HARD, 0b111) == 31, cap(CAP | HARD, 0b111))
check("after the Hall of Fame: no cap", cap(CAP, 0xFF, hof=True) == 100, cap(CAP, 0xFF, hof=True))
check("a mon above the cap keeps its level", cap(CAP, 0, level=50) == 50, cap(CAP, 0, level=50))
for settings, level, expect in ((HARD, 50, 55), (HARD, 5, 6), (HARD, 95, 100), (0, 50, 50),
                                (0xFF, 50, 50)):
    gx.w8("wGameSettings", settings)
    gx.w8("wCurEnemyLevel", level)
    gx.call("HardModeTrainerLevel")
    got = gx.r8("wCurEnemyLevel")
    check(f"trainer level {level} ({['NORMAL', 'HARD'][settings == HARD]})", got == expect, got)

# ---------------------------------------------------------------- Rare Candy at the cap
gx.caption = "Level cap: Rare Candy"
gx.w8("wGameSettings", CAP)
gx.w8("wObtainedBadges", 0)
gx.set_event("EVENT_BEAT_ELITE_FOUR", False)
PIDGEY = 5
gx.w8("wPartyMon1Level", 14, PIDGEY * 44)
candy = gx.give_item("RARE_CANDY", 5)


def use_candy():
    gx.start_menu("OBJET")                       # ITEM
    assert gx.until_called("DisplayListMenuID", None)
    gx.list_select(candy)
    gx.press("a")
    assert gx.until_called("HandleMenuInput", None)  # USE / TOSS
    gx.press("a")
    assert gx.until_called("DisplayPartyMenu", None)
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.menu_select(PIDGEY)
    gx.press("a")
    gx.tick(120)
    gx.snap(f"candy_{gx.r8('wPartyMon1Level', PIDGEY * 44)}")
    gx.settle(stable=30)
    return gx.r8("wPartyMon1Level", PIDGEY * 44)


lv = use_candy()
check("Rare Candy refused at the cap (14)", lv == 14, f"Pidgey level {lv}")
gx.w8("wObtainedBadges", 1)                # Boulder Badge: cap 21
lv = use_candy()
check("Rare Candy works below the cap", lv == 15, f"Pidgey level {lv}")

# ---------------------------------------------------------------- HARD trainer battle
gx.caption = "HARD: Brock"
gx.w8("wGameSettings", HARD | CAP)        # the win also runs the capped exp code
gx.set_bit("wStatusFlags4", gx.const("BIT_NO_BATTLES"), False)
gx.w8("wTrainerNo", 1)
gx.w8("wCurOpponent", gx.const("OPP_BROCK"))
assert gx.battle_menu(), "no battle"
party = gx.enemy_party()
check("HARD Brock: levels +10% (12 -> 13, 14 -> 15)", [l for _, l in party] == [13, 15], party)
lists = gx.hits.get("DisplayListMenuID", 0)
gx.press("down", after=10)                 # ITEM
gx.press("a", after=60)
gx.snap("hard_no_items")
check("HARD: no items in trainer battles", gx.hits["DisplayListMenuID"] == lists,
      "the bag did not open")
gx.battle_menu()
gx.win_battle()
gx.settle()
check("exp gain with the cap on (Mewtwo stays 100, back on the map)",
      gx.r8("wPartyMon1Level") == 100 and gx.ready(), f"level {gx.r8('wPartyMon1Level')}")
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
