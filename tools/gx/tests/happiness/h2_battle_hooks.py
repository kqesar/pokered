"""B5.5 happiness hooks in battle, played for real: level up (once per level-up, not
per level), an X item, the player's mon fainting (and fainting against a foe 30
levels above), a gym leader battle starting (fainted mons skipped, other trainers
nothing). Each at 50 / 150 / 220 and checked against Crystal's table. The
non-fighters, the PC and the other party mons never move."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h2_battle_hooks")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
PIDGEY = 5


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def finish_battle():
    gx.battle_menu()
    gx.win_battle()
    gx.settle()


# The lead is the level-5 Pidgey: it can level up and faint (Mewtwo is level 100).
H.swap_party(gx, 0, PIDGEY)
check("Pidgey leads", gx.species.get(gx.r8("wPartySpecies")) == "PIDGEY" and gx.r8("wPartyMon1Level") == 5)

# ---------------------------------------------------------------- level up
for value in H.BANDS:
    gx.caption = f"level up at {value}"
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    gx.w8("wPartyMon1Level", 5)
    H.set_exp(gx, 0, H.exp_for(6) - 1)        # one point from level 6
    gx.w8("wGameSettings", 0)
    H.start_wild(gx, "RATTATA", 3)
    gx.w8("wPartyGainExpFlags", 1)
    need(gx.r8("wPartyMon1Level") == 5, "level 5")
    gx.win_battle()
    gx.settle()
    lv = gx.r8("wPartyMon1Level")
    check(f"level up at {value}: level {lv}", lv >= 6, lv)
    check(f"level up at {value}: one GAINLEVEL event",
          H.happy(gx, 0) == H.expected("HAPPINESS_GAINLEVEL", value), f"{value} -> {H.happy(gx, 0)}")
    check(f"level up at {value}: the others untouched", all(H.happy(gx, i) == 33 for i in range(1, 6)), H.all_happy(gx))

# a big win: several levels at once are still one event
gx.caption = "several levels at once"
H.set_all_happy(gx, 33)
H.set_happy(gx, 0, 90)
gx.w8("wPartyMon1Level", 5)
H.set_exp(gx, 0, H.exp_for(5))
gx.w16("wPartyMon1HP", 19)
H.start_wild(gx, "RATTATA", 20)
H.enemy_always_hits(gx, "GROWL")
gx.w8("wPartyGainExpFlags", 1)
gx.win_battle()
gx.settle()
lv = gx.r8("wPartyMon1Level")
check("several levels in one win", lv >= 7, lv)
check("several levels: a single +5 (the event, not the level count)", H.happy(gx, 0) == 95, H.happy(gx, 0))

# a mon that did not fight gets nothing (EXP. SHARE is off)
gx.caption = "no level up, no change"
H.set_all_happy(gx, 150)
gx.w8("wPartyMon1Level", 30)
gx.w16("wPartyMon1HP", 19)
H.set_exp(gx, 0, H.exp_for(30))
H.start_wild(gx, "RATTATA", 2)
gx.w8("wPartyGainExpFlags", 1)
gx.win_battle()
gx.settle()
check("exp without a level up: no change", gx.r8("wPartyMon1Level") == 30 and H.all_happy(gx) == [150] * 6, H.all_happy(gx))

# ---------------------------------------------------------------- X item
for value in H.BANDS:
    gx.caption = f"X ATTACK at {value}"
    H.set_all_happy(gx, 33)
    H.set_happy(gx, 0, value)
    gx.w8("wPartyMon1Level", 30)
    gx.w16("wPartyMon1HP", 19)
    H.start_wild(gx, "SNORLAX", 5)
    item = gx.give_item("X_ATTACK", 2)
    gx.press("down", after=10)                # ITEM
    gx.press("a", after=20)
    need(gx.until_called("DisplayListMenuID", None), "battle bag")
    gx.list_select(item)
    turns = gx.hits["DisplayBattleMenu"]
    gx.press("a", after=20)
    need(gx.until(lambda: gx.hits["DisplayBattleMenu"] > turns, "a", max_frames=3000), "next turn")
    gx.until_called("HandleMenuInput", None, max_frames=120)
    gx.tick(30)
    check(f"X ATTACK at {value}", H.happy(gx, 0) == H.expected("HAPPINESS_USEDXITEM", value), f"{value} -> {H.happy(gx, 0)}")
    check(f"X ATTACK at {value}: the battle mon's copy follows",
          gx.r8("wBattleMonHappiness") == H.happy(gx, 0), gx.r8("wBattleMonHappiness"))
    check(f"X ATTACK at {value}: the others untouched", all(H.happy(gx, i) == 33 for i in range(1, 6)), H.all_happy(gx))
    gx.battle_menu()
    gx.run_away()
    gx.settle()
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)

# ---------------------------------------------------------------- the player's mon faints
for foe, event in ((20, "HAPPINESS_FAINTED"), (50, "HAPPINESS_BEATENBYSTRONGFOE")):
    for value in H.BANDS:
        gx.caption = f"faint vs level {foe} at {value}"
        H.set_all_happy(gx, 33)
        H.set_happy(gx, 0, value)
        gx.w8("wPartyMon1Level", 5)
        gx.w16("wPartyMon1HP", 1)
        H.start_wild(gx, "RATTATA", foe)
        H.enemy_always_hits(gx)
        gx.w16("wBattleMonHP", 1)
        need(gx.r8("wBattleMonLevel") == 5 and gx.r8("wEnemyMonLevel") == foe, "levels")
        parties = gx.hits["DisplayPartyMenu"]
        gx.press("a", after=10)                 # FIGHT, the first move
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.menu_select(0)
        gx.press("a", after=10)
        need(gx.a_until(lambda: gx.hits["DisplayPartyMenu"] > parties, 60, gap=40), "party menu after the faint")
        gx.tick(30)
        check(f"faint vs {foe} at {value}: {event[10:]}", gx.r16("wPartyMon1HP") == 0 and
              H.happy(gx, 0) == H.expected(event, value), f"{value} -> {H.happy(gx, 0)}")
        check(f"faint vs {foe} at {value}: the others untouched", all(H.happy(gx, i) == 33 for i in range(1, 6)), H.all_happy(gx))
        gx.until_called("HandleMenuInput", None, max_frames=120)
        gx.menu_select(1)
        gx.press("a", after=20)                 # the next mon
        gx.press("a", after=20)                 # SWITCH
        gx.battle_menu()
        gx.run_away()
        gx.settle()
        gx.w16("wPartyMon1HP", 19)

# ---------------------------------------------------------------- gym leader and other trainers
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wPartyMon1Level", 100)             # no level up to mix with the gym gain
H.set_exp(gx, 0, H.exp_for(100))
for value in H.BANDS:
    gx.caption = f"gym leader at {value}"
    H.set_all_happy(gx, value)
    gx.w16("wPartyMon1HP", 0, 2 * H.PARTY_STRUCT)      # mon 2 is fainted
    gx.w8("wTrainerNo", 1)
    gx.w8("wCurOpponent", C("OPP_BROCK"))
    need(gx.battle_menu(), "Brock")
    want = [H.expected("HAPPINESS_GYMBATTLE", value)] * 6
    want[2] = value
    check(f"Brock's battle starts at {value}: the party gains, the fainted mon not", H.all_happy(gx) == want, H.all_happy(gx))
    gx.w16("wPartyMon1HP", 100, 2 * H.PARTY_STRUCT)
    finish_battle()
    check(f"Brock beaten at {value}: no second gain", H.all_happy(gx) == want, H.all_happy(gx))

gx.caption = "a plain trainer"
H.set_all_happy(gx, 150)
gx.w8("wTrainerNo", 1)
gx.w8("wCurOpponent", C("OPP_YOUNGSTER"))
# Pinned: the foe may move before the KO'd enemy goes down, and a hit (or a crit) that faints the Level 5 lead costs 1
# happiness, so the result depended on the frames the boot took. A lead that cannot faint leaves only what the test is about.
gx.w16("wPartyMon1MaxHP", 300)
gx.w16("wPartyMon1HP", 300)
need(gx.battle_menu(), "youngster")
check("a Youngster battle: nothing", H.all_happy(gx) == [150] * 6, H.all_happy(gx))
finish_battle()
check("a Youngster beaten: nothing", H.all_happy(gx) == [150] * 6, H.all_happy(gx))

gx.close()
verdict()
