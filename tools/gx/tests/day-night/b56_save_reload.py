"""B5.6: the time survives the save and the power cycle, and the clock goes on while the
cartridge is off (release ROM). From the pre-clock save: set Wednesday 14:30, play 90 s,
save through START > SAVE, "leave the cartridge off" 4 hours (the MBC3 clock keeps
counting on its battery: here set_rtc before the power cycle), CONTINUE: no question, the
time is Wednesday 18:3x and the period went from day to night while the game was off; the
clock keeps running (a minute later it reads a minute more)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

FIXTURE = REPO / "tools/gx/tests/save-compat/fixtures/b54ff977.sav"  # a save from before Batch 5
gx = GX("b56_save_reload", debug=False, sav=FIXTURE)
MENU = "HandleMenuInput"
gx.watch(MENU, "InitClock", "OverworldLoop", "SaveGameData")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def minutes(c):
    return c[1] * 60 + c[2]


def continue_game():
    gx.tick(400)
    assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
    gx.press("a")
    gx.tick(60)
    gx.press("a")


continue_game()
assert gx.until_called("InitClock", max_frames=1500)
gx.set_rtc(2, 9, 0, 0)                         # any RTC: the answer is what counts
assert gx.clock_ui(hour=14, minute=30, weekday=3), "clock not set"
assert gx.until_called("OverworldLoop", max_frames=3000)
gx.settle()
wd, h, m, s, tod = gx.clock()
check("Wednesday 14:30, the day", wd == 3 and (h, m) in ((14, 30), (14, 31)) and tod == gx.const("DAY_F"), (wd, h, m, tod))

# ---- play a while: the clock runs in the overworld
t0 = gx.clock()
gx.wait_seconds(90)
t1 = gx.clock()
check("90 s later the clock read 90 s more", 88 <= (minutes(t1) - minutes(t0)) * 60 + t1[3] - t0[3] <= 92,
      f"{t0[1]}:{t0[2]:02d}:{t0[3]:02d} -> {t1[1]}:{t1[2]:02d}:{t1[3]:02d}")

# ---- save, with the time in the file
saves = gx.hits["SaveGameData"]
assert gx.save_game(), "no save"
check("SaveGameData ran", gx.hits["SaveGameData"] > saves)
saved = (gx.r8("wStartDay"), gx.r8("wStartHour"), gx.r8("wStartMinute"), gx.r8("wStartSecond"), gx.r8("wRTCFlags"))
print("start offset saved:", saved)

# ---- cartridge off 4 hours: the battery keeps the clock
day, hour, minute, sec = gx.get_rtc()
total = (day * 24 + hour) * 3600 + minute * 60 + sec + 4 * 3600
gx.set_rtc(total // 86400, total // 3600 % 24, total // 60 % 60, total % 60)
gx.reboot()
check("the clock is still running after the power cycle", gx.rtc_flags() == (False, False))
rtc_back = gx.get_rtc()
check("... and kept its time (4 h later, within the seconds of the restart)",
      (rtc_back[0] * 24 + rtc_back[1]) * 60 + rtc_back[2] in ((total // 60), (total // 60) + 1, (total // 60) + 2), rtc_back)

# ---- CONTINUE: no question, the right time
continue_game()
assert gx.until_called("OverworldLoop", max_frames=3000), "no game"
check("no clock question after a save with a clock", gx.hits["InitClock"] == 0)
gx.settle()
gx.tick(5)
c = gx.clock()
check("Wednesday 18:3x: the 4 hours off count", c[0] == 3 and 18 * 60 + 31 <= minutes(c) <= 18 * 60 + 35, f"{c[0]} {c[1]}:{c[2]:02d}")
check("the period went from day to night while the game was off", c[4] == gx.const("NITE_F"), c[4])
gx.wait_seconds(60)
c2 = gx.clock()
check("the clock keeps running: one minute later", minutes(c2) - minutes(c) == 1 or (minutes(c2) - minutes(c) == 0 and c2[3] > c[3]),
      f"{c[2]}:{c[3]:02d} -> {c2[2]}:{c2[3]:02d}")
gx.close()
sys.exit(0 if ok else 1)
