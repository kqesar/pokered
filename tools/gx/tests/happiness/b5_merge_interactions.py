"""Batch 5 interactions between steps that were built apart (friendship, clock, colors, save
migration, trainer card, daily flags). Four groups:
1. Espeon / Umbreon by Rare Candy in Pallet Town with the time-of-day colors on: the species
   follows the real clock, and the overworld is tinted again after the evolution screen
   (night tinted, day not).
2. The pre-Batch 5 save fixture on the release ROM: CONTINUE migrates it (version 2,
   happiness 70), and in a real battle Return deals power 28 and Frustration 74 (happiness 70).
3. The trainer card at night outdoors: its palettes are untinted whatever the palette style,
   its clock is right, and the map is tinted again when the card closes.
4. A day change that is also a period change (23:59 night -> 04:00 morning the next day): the
   overworld fades to the morning, wCurDay moves on, the daily flags are cleared on their
   first use; a period change inside the same day keeps them."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H
import evolution_tools as E
from tint import *

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures" / "b54ff977.sav"
check, verdict = H.checker()

# ---------------------------------------------------------------- 1 + 3 + 4: the debug ROM
gx = GX("b5_merge_interactions")
gx.boot_debug()
gx.encounters = False
C = gx.const
P = Pal(gx)
gx.watch("DisplayListMenuID", "DisplayPartyMenu", "HandleMenuInput", "DisplayBattleMenu")
MORN_F, DAY_F, NITE_F = C("MORN_F", "DAY_F", "NITE_F")

# 1. Espeon / Umbreon with the colors merged
print("--- Eevee, real clock, colors on")
check("Pallet Town (outdoors, tinted map)", gx.cur_map() == 0, gx.cur_map())
SLOT = 1
for style, sname in enumerate(CLASSIC):
    set_palette_style(gx, style)
    for hour, want, period in ((22, "UMBREON", NITE_F), (12, "ESPEON", DAY_F), (5, "ESPEON", MORN_F), (2, "UMBREON", NITE_F)):
        gx.caption = f"{sname} Eevee {hour}h"
        go_time(gx, hour)
        check(f"{sname} {hour}:30: period {period}, tint {'on' if hour != 12 else 'off'}",
              gx.r8("wTimeOfDay") == period and P.tint_on() == (0 if period == DAY_F else 1),
              (gx.r8("wTimeOfDay"), P.tint_on()))
        E.make_mon(gx, SLOT, "EEVEE", 20, 220)
        E.candy(gx, SLOT)
        gx.settle(stable=30, button="b")
        check(f"{sname} {hour}:30: Eevee 220 + Rare Candy -> {want}", E.species_of(gx, SLOT) == want and H.happy(gx, SLOT) == 222,
              (E.species_of(gx, SLOT), H.happy(gx, SLOT)))
        expect = FILTERS[{MORN_F: MORN, DAY_F: DAY, NITE_F: NITE}[period]]
        check(f"{sname} {hour}:30: back on the map, the palettes are the period's filter",
              P.tint_on() == (0 if period == DAY_F else 1) and P.bg() == P.expect_bg(expect) and P.spr() == P.expect_spr(expect),
              P.tint_on())
set_palette_style(gx, 0)

# 3. the trainer card at night, outdoors
print("--- trainer card tint")
WD = ["DIM", "LUN", "MAR", "MER", "JEU", "VEN", "SAM"]
for style, sname in enumerate(CLASSIC):
    set_palette_style(gx, style)
    for hour in (22, 6):
        go_time(gx, hour, 15)
        before = P.bg()
        filt = FILTERS[NITE if hour == 22 else MORN]
        check(f"{sname} {hour}:15: the map is tinted before the card", P.tint_on() == 1 and before == P.expect_bg(filt))
        gx.settle(stable=10)
        gx.start_menu(3)
        gx.tick(90)
        check(f"{sname} {hour}:15: card open, tint off, palettes untinted (BG = the palette data, only its own colors on screen)",
              P.tint_on() == 0 and P.bg() == P.bg_data()
              and P.screen_colors() <= {rgb(w) for w in P.bg_data() + P.spr_data()} | {rgb(0x7FFF), rgb(0)},
              (P.tint_on(), sorted(P.screen_colors() - {rgb(w) for w in P.bg_data() + P.spr_data()})[:4]))
        clock = gx.screen_text(1, 9, 3), gx.screen_text(15, 9, 2) + ":" + gx.screen_text(18, 9, 2)
        check(f"{sname} {hour}:15: the card shows the clock", clock == (WD[0], f"{hour:02d}:15"), clock)
        if style == 0 and hour == 22:
            gx.snap("card_night_untinted")
        gx.press("b", after=30)
        gx.settle(stable=10)
        gx.press("b", after=10)
        check(f"{sname} {hour}:15: the card closed, the map is tinted again",
              P.tint_on() == 1 and P.bg() == P.expect_bg(filt), P.tint_on())
set_palette_style(gx, 0)

# 4. a day change and a period change together
print("--- daily flags and the time of day")
BITS = 0x07
for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond"):
    gx.w8(n, 0)
gx.set_rtc(3, 23, 59, 0)
gx.tick(180)
check("day 3, 23:59: night, tinted", gx.r8("wCurDay") == 3 and gx.r8("wTimeOfDay") == NITE_F and P.tint_on() == 1,
      (gx.r8("wCurDay"), gx.r8("wTimeOfDay")))
gx.w8("wDailyFlags", BITS)
gx.w8("wDailyFlagsDay", 3)
gx.call("RefreshDailyFlags")
check("same day: the flags stay", H.daily(gx) == (BITS, 3), H.daily(gx))
gx.set_rtc(4, 4, 0, 0)                       # midnight passed and the morning began: one step for the game
gx.tick(200)
check("day 4, 04:00: the game moved to the morning (wCurDay, wTimeOfDay)",
      gx.r8("wCurDay") == 4 and gx.r8("wTimeOfDay") == MORN_F, (gx.r8("wCurDay"), gx.r8("wTimeOfDay")))
check("the fade ended on the morning filter (tint on, palettes = morning)",
      P.tint_on() == 1 and P.bg() == P.expect_bg(FILTERS[MORN]) and gx.r8("wCurTimeOfDay") == MORN_F, P.tint_on())
check("the flags are not cleared by the clock alone (lazy)", H.daily(gx) == (BITS, 3), H.daily(gx))
gx.call("RefreshDailyFlags")
check("first use on the new day: flags cleared, day recorded", H.daily(gx) == (0, 4), H.daily(gx))
gx.w8("wDailyFlags", BITS)
gx.set_rtc(4, 10, 5, 0)                      # a period change inside the same day
gx.tick(200)
gx.call("RefreshDailyFlags")
check("morning -> day inside day 4: tint off, flags kept", gx.r8("wTimeOfDay") == DAY_F and P.tint_on() == 0
      and H.daily(gx) == (BITS, 4), (gx.r8("wTimeOfDay"), H.daily(gx)))
gx.set_rtc(139, 23, 59, 0)                   # the wrap: 139 -> 0 with the period night -> morning
gx.tick(120)
gx.w8("wDailyFlags", BITS)
gx.w8("wDailyFlagsDay", 139)
gx.set_rtc(0, 4, 0, 0)
gx.tick(200)
gx.call("RefreshDailyFlags")
check("day 139 -> 0 and night -> morning together: morning tint, flags cleared",
      gx.r8("wCurDay") == 0 and gx.r8("wTimeOfDay") == MORN_F and P.tint_on() == 1 and H.daily(gx) == (0, 0),
      (gx.r8("wCurDay"), gx.r8("wTimeOfDay"), H.daily(gx)))
gx.close()

# ---------------------------------------------------------------- 2: the old save, release ROM
print("--- old save, Return")
gx = GX("b5_merge_old_save", debug=False, sav=FIX)
gx.encounters = False
check("CONTINUE on the pre-Batch 5 save", gx.continue_game())
gx.settle(stable=20)
C = gx.const
check("migrated: current version and every party mon at happiness 70",
      gx.r8("wGXSaveVersion") & 0x7F == C("GX_SAVE_VERSION") and all(h == 70 for h in H.all_happy(gx)), (gx.r8("wGXSaveVersion"), H.all_happy(gx)))
RETURN, FRUSTRATION = C("RETURN"), C("FRUSTRATION")
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurEnemyLevel", 5)
gx.w8("wCurOpponent", C("RATTATA"))
check("wild battle starts", gx.battle_menu())
check("the battle mon carries the migrated happiness", gx.r8("wBattleMonHappiness") == 70, gx.r8("wBattleMonHappiness"))
for move, want in ((RETURN, 28), (FRUSTRATION, 74)):
    gx.w8("wPlayerMovePower", 77)
    gx.w8("wPlayerMoveNum", move)
    gx.w8("hWhoseTurn", 0)
    gx.call("SetHappinessMovePower")
    check(f"old save, happiness 70: move ${move:02x} power {want}", gx.r8("wPlayerMovePower") == want, gx.r8("wPlayerMovePower"))
gx.run_away()
gx.close()
sys.exit(0 if verdict() else 1)
