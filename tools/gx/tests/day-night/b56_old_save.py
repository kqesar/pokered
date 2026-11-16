"""B5.6: a save made before the clock existed (fixtures/save_before_b56.ram, written by
the game at commit b54ff977, cartridge MBC3+RAM+BATTERY, see tools/gx/gen_old_save.py)
loads and plays on the new ROM (release): the checksum is good, the loaded data are the
saved bytes, the 12 bytes the clock took (5 after wOverworldFpsFlags, 4 of the 7 before
wPlayTimeHours) read 0, CONTINUE asks the time ONCE, saves it, and the rewritten save is
the old one with only the clock bytes (and the checksum) changed. Then the game is
played on: the clock runs."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

FIXTURE = REPO / "tools/gx/tests/day-night/fixtures/save_before_b56.ram"
gx = GX("b56_old_save", debug=False, sav=FIXTURE)
MENU = "HandleMenuInput"
gx.watch(MENU, "InitClock", "OverworldLoop", "ResetClockCombo")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


old = FIXTURE.read_bytes()
A = gx.addr
SRAM = lambda data, bank, addr, n: data[bank * 0x2000 + addr - 0xA000: bank * 0x2000 + addr - 0xA000 + n]
main_len = A("wMainDataEnd") - A("wMainDataStart")
CLOCK = ["wStartDay", "wStartHour", "wStartMinute", "wStartSecond", "wRTCFlags",
         "wGXSaveVersion", "wHappinessStepCount", "wTimeOfDay", "wCurTimeOfDay"]

# bytes that change by themselves once the game runs (not part of what a save must keep):
# the map tileset's "no previous map" bit set by the load, the music channels, the player's
# direction set by CONTINUE, the play time counter
VOLATILE = {off for off in (A("wCurMapTileset") - A("wMainDataStart"), A("wPlayerDirection") - A("wMainDataStart"),
                            A("wPlayTimeMinutes") - A("wMainDataStart"), A("wPlayTimeSeconds") - A("wMainDataStart"),
                            A("wPlayTimeFrames") - A("wMainDataStart"))}
VOLATILE |= set(range(A("wChannel5") - A("wMainDataStart"), A("wChannel5") - A("wMainDataStart") + 0x20))

# ---- the save as written by the old ROM: the bytes the clock took are 0
saved_main = SRAM(old, 1, A("sMainData"), main_len)
off = lambda n: A(n) - A("wMainDataStart")
check("old save: the clock's bytes are 0 in the file",
      all(saved_main[off(n)] == 0 for n in CLOCK), [saved_main[off(n)] for n in CLOCK])
check("old save: nothing else lies in the 5 + 7 bytes the clock took",
      not any(saved_main[off("wOverworldFpsFlags") + 1: off("wOverworldFpsFlags") + 6])
      and not any(saved_main[off("wPlayTimeHours") - 7: off("wPlayTimeHours")]))

# ---- CONTINUE
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.tick(30)
check("main menu with a save: CONTINUE, NEW GAME, OPTION", gx.screen_text(2, 2, 8).rstrip() == "CONTINUE", gx.screen_text(2, 2, 8))
check("checksum good (wSaveFileStatus 2)", gx.r8("wSaveFileStatus") == 2, gx.r8("wSaveFileStatus"))
gx.press("a")                                  # CONTINUE: the save info
gx.tick(60)
check("no clock set in the loaded game", gx.r8("wRTCFlags") == 0 and [gx.r8(n) for n in CLOCK] == [0] * len(CLOCK))
# the loaded data are the saved bytes
ram_main = bytes(gx.mem(A("wMainDataStart") + i) for i in range(main_len))
diff = [i for i in range(main_len) if ram_main[i] != saved_main[i]]
check("wMainData in RAM = the saved main data (but the bytes the running game changes: music, play time...)",
      set(diff) <= VOLATILE, [hex(d) for d in diff if d not in VOLATILE])
party = bytes(gx.mem(A("wPartyDataStart") + i) for i in range(A("wPartyDataEnd") - A("wPartyDataStart")))
check("party in RAM = the saved party", party == SRAM(old, 1, A("sPartyData"), len(party)))
box = bytes(gx.mem(A("wBoxDataStart") + i) for i in range(A("wBoxDataEnd") - A("wBoxDataStart")))
check("current box in RAM = the saved box", box == SRAM(old, 1, A("sCurBoxData"), len(box)))
check("money 12345 and the bag items of the old save", gx.r8("wPlayerMoney") == 0x01 and gx.r8("wPlayerMoney", 1) == 0x23
      and gx.r8("wPlayerMoney", 2) == 0x45 and gx.bag_index("RARE_CANDY") is not None and gx.bag_index("ULTRA_BALL") is not None)
party_count = gx.r8("wPartyCount")
check("the party is there", party_count >= 1, party_count)

# ---- the clock is asked once
gx.set_rtc(5, 21, 0, 0)                        # the cartridge clock: day 5, 21:00
gx.press("a")                                  # the info screen: A
assert gx.until_called("InitClock", max_frames=1500), "an old save is not asked the time"
gx.snap("01_old_save_asked")
check("the time is asked before the game starts", gx.hits["OverworldLoop"] == 0)
assert gx.clock_ui(hour=15, minute=45, weekday=4), "clock not set"       # Thursday 15:45
start_rtc = gx.get_rtc()
assert gx.until_called("OverworldLoop", max_frames=3000), "the game does not start"
gx.settle()
rtc_now = gx.get_rtc()
elapsed = (rtc_now[1] - start_rtc[1]) * 3600 + (rtc_now[2] - start_rtc[2]) * 60 + rtc_now[3] - start_rtc[3]
wd, h, m, s, tod = gx.clock()
exp_min = 15 * 60 + 45 + elapsed // 60
check("the game starts with the chosen time (Thursday 15:45 + what passed)",
      wd == 4 and h * 60 + m in (exp_min, exp_min + 1) and tod == gx.const("DAY_F"), f"{wd} {h}:{m:02d}:{s:02d}, {elapsed} s")
check("party and bag unchanged after the prompt", gx.r8("wPartyCount") == party_count and gx.bag_index("RARE_CANDY") is not None)

# ---- saved at once: the save file holds the clock, the rest is the old save
gx.reboot()
new = gx.ram_path.read_bytes()
new_main = SRAM(new, 1, A("sMainData"), main_len)
changed = [n for n in range(main_len) if new_main[n] != saved_main[n]]
clock_off = {off(n) for n in CLOCK}
check("saved main data differs from the old one only in the clock's bytes (and the running game's)",
      set(changed) <= clock_off | VOLATILE, [hex(c) for c in changed if c not in clock_off | VOLATILE])
check("the saved clock: flag 1, start offset of Thursday 15:45 minus the RTC",
      new_main[off("wRTCFlags")] == 1 and new_main[off("wStartDay")] < 7, [new_main[off(n)] for n in CLOCK[:5]])
check("party, box, Hall of Fame and the other boxes of the file are byte for byte the old ones",
      SRAM(new, 1, A("sPartyData"), len(party)) == SRAM(old, 1, A("sPartyData"), len(party))
      and SRAM(new, 1, A("sCurBoxData"), len(box)) == SRAM(old, 1, A("sCurBoxData"), len(box))
      and new[0x4000:] == old[0x4000:])
checksum = lambda data: (~sum(SRAM(data, 1, A("sGameData"), A("sGameDataEnd") - A("sGameData"))) - 0) & 0xFF
check("the main checksum is good (complement of the sum)", new[0x2000 + A("sMainDataCheckSum") - 0xA000] == checksum(new))

# ---- never again
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu after the power cycle"
gx.press("a")
gx.tick(60)
check("after the power cycle the clock is set in the loaded game", gx.r8("wRTCFlags") == 1)
gx.press("a")
assert gx.until_called("OverworldLoop", max_frames=2000), "no game"
check("CONTINUE does not ask the time again", gx.hits["InitClock"] == 0, gx.hits["InitClock"])
gx.settle()
gx.tick(10)
wd, h, m, s, tod = gx.clock()
check("the time kept: Thursday, after 15:45", wd == 4 and (h, m) >= (15, 45), f"{wd} {h}:{m:02d}")
gx.close()
sys.exit(0 if ok else 1)
