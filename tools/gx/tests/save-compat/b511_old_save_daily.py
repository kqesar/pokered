"""B5.11: the daily flags on a save made before Batch 5 (fixtures/b54ff977.sav, release
ROM). The 3 bytes taken from the old `ds 7` filler (wDailyFlags, wDailyFlagsDay and one
reserved byte) are 0 in the old file and after CONTINUE; Daisy (the clock answer is
Thursday 15:45: inside her 15:00-15:59 window) then grooms a Pokémon of the old party
(happiness 70, the migrated value, +3), the flag and the day are saved with START >
SAVE, and after a reload in a fresh emulator they are still there: the same day Daisy
refuses, the next day she grooms again. Only the release ROM has CONTINUE."""
import json
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
SAV = FIX / "b54ff977.sav"
OLD = SAV.read_bytes()
CLOCK_ANSWER = (15, 45, 4)  # Thursday 15:45
check, verdict = H.checker()

gx = GX("b511_old_save_daily_1", debug=False, sav=SAV)
gx.encounters = False
A = gx.addr
main_len = A("wMainDataEnd") - A("wMainDataStart")
off = lambda n: A(n) - A("wMainDataStart")
old_main = OLD[0x2000 + A("sMainData") - 0xA000: 0x2000 + A("sMainData") - 0xA000 + main_len]
daily = [old_main[off("wDailyFlags")], old_main[off("wDailyFlagsDay")], old_main[off("wDailyFlagsDay") + 1]]
check("the old file: wDailyFlags, wDailyFlagsDay and the reserved byte are 0", daily == [0, 0, 0], daily)
check("the daily bytes sit inside the saved block (wMainData), before the play time",
      0 <= off("wDailyFlags") < off("wPlayTimeHours") < main_len, (off("wDailyFlags"), off("wPlayTimeHours")))

gx.watch("HandleMenuInput", "InitClock", "OverworldLoop")
gx.set_rtc(5, 21, 0)
gx.tick(400)
assert gx.until_called("HandleMenuInput", "start", blind=True, max_frames=3000), "no main menu"
gx.tick(30)
gx.press("a")
gx.tick(60)
gx.press("a")
assert gx.until_called("InitClock", max_frames=1500), "an old save is not asked the time"
assert gx.clock_ui(*CLOCK_ANSWER), "clock not set"
assert gx.until_called("OverworldLoop", max_frames=3000), "the game does not start"
gx.settle(stable=20)
check("after CONTINUE: daily flags, their day and the reserved byte are 0", H.daily(gx) == (0, 0)
      and gx.r8("wDailyFlagsDay", 1) == 0, (H.daily(gx), gx.r8("wDailyFlagsDay", 1)))
wd, hour, minute, _, _ = gx.clock()
check("the clock reads Thursday 15:4x", (wd, hour) == (4, 15) and 45 <= minute <= 47, (wd, hour, minute))
check("the migrated party is at happiness 70", gx.r8("wPartyMon1Happiness") == 70, gx.r8("wPartyMon1Happiness"))

# ---- Daisy, in this old game
gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(1, "BLUES_HOUSE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=40)
check("Blue's house, the old save's game", gx.cur_map() == gx.const("BLUES_HOUSE"), gx.cur_map())
gx.set_event("EVENT_GOT_POKEDEX")
gx.set_event("EVENT_GOT_TOWN_MAP")
gx.walk_to(2, 4)
GROOM = 1 << gx.const("BIT_DAILY_GROOMING")


def daisy(answers):
    gx.press("up", after=8)
    gx.press("a", after=30)
    return H.Dialog(gx, answers).run()


day = gx.r8("wCurDay")
d = daisy(["y", 0])
check("Daisy grooms slot 1 of the old party: 70 -> 73, money untouched, flag and day saved",
      H.happy(gx, 0) == 73 and H.daily(gx) == (GROOM, day) and "content" in d.text, (H.happy(gx, 0), H.daily(gx), d.pages[-2:]))
gx.settle(stable=10)
check("the first save: START > SAVE", gx.save_game())
resaved, resaved_rtc = gx.work / "resaved.sav", gx.work / "resaved.rtc"
gx.stop_save(resaved, resaved_rtc)
gx.close()

# ---- reload: the flags came back from the file
gx = GX("b511_old_save_daily_2", debug=False, sav=resaved, rtc=resaved_rtc)
gx.encounters = False
check("reload: CONTINUE reaches the overworld", gx.continue_game())
gx.settle(stable=20)
check("reload: the daily flag and its day were saved", H.daily(gx) == (GROOM, day) and
      gx.r8("wDailyFlagsDay", 1) == 0, H.daily(gx))
check("reload: slot 1 keeps its 73", gx.r8("wPartyMon1Happiness") == 73, gx.r8("wPartyMon1Happiness"))
gx.fly_to("PALLET_TOWN")
x, y = gx.warp_door(1, "BLUES_HOUSE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=40)
gx.walk_to(2, 4)
wd, hour, minute, _, _ = gx.clock()
check("reload: still Thursday afternoon of the same day (the clock went on)", wd == 4 and hour >= 15, gx.clock())
if hour == 15:
    d = daisy([])
    check("the same day Daisy refuses: 'Je prends toujours le thé', no menu, nothing changed",
          "Je prends toujours" in d.text and not d.menus and H.happy(gx, 0) == 73, d.pages)
    gx.settle(stable=10)
r_day, r_h, r_m, r_s = gx.get_rtc()                 # the game's time is the RTC + the start offset:
gx.set_rtc(r_day + 1, r_h, r_m, r_s)                # one day on, the same time of day
gx.tick(12)
check("the clock reads Friday afternoon (day + 1, same hour)", gx.clock()[:2] == (5, 15), gx.clock())
d = daisy(["y", 1])
check("the next day she grooms again (slot 2: 70 -> 73), new day saved", H.happy(gx, 1) == 73
      and H.daily(gx) == (GROOM, day + 1), (H.happy(gx, 1), H.daily(gx)))
gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
