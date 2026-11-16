"""B5.6: a lost clock (release ROM). If the MBC3 clock was halted or had overflowed when
the game started (battery lost, or the cartridge left off for over 511 days), StartClock
notes it in wRTCBootStatus and starts the clock; the stored start offset no longer
matches, so CONTINUE asks the time again, once. With a healthy clock nothing is asked.
The overflow flag is cleared by the new answer."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

FIXTURE = REPO / "tools/gx/tests/save-compat/fixtures/b54ff977.sav"  # a save from before Batch 5
MENU = "HandleMenuInput"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def to_continue(gx):
    gx.tick(400)
    assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
    gx.press("a")
    gx.tick(60)
    gx.press("a")


gx = GX("b56_rtc_lost", debug=False, sav=FIXTURE)
gx.watch(MENU, "InitClock", "OverworldLoop")
# the old save asks once: Monday 10:00
to_continue(gx)
assert gx.until_called("InitClock", max_frames=1500)
assert gx.clock_ui(hour=10, minute=0, weekday=1)
assert gx.until_called("OverworldLoop", max_frames=3000)
gx.settle()
check("healthy clock at the start: StartClock noted nothing", gx.r8("wRTCBootStatus") == 0)

for label, dh in (("halted (battery lost)", 0x40), ("overflowed (more than 511 days)", 0x80), ("both", 0xC0)):
    gx.set_rtc_raw_dh(dh)
    check(f"{label}: the clock registers say so", gx.rtc_flags() == (bool(dh & 0x80), bool(dh & 0x40)), gx.rtc_flags())
    gx.reboot()
    gx.hits["InitClock"] = 0
    gx.hits["OverworldLoop"] = 0
    # at boot, StartClock ran: it noted the loss and started the clock
    gx.tick(400)
    check(f"{label}: StartClock noted it (wRTCBootStatus bit 0)", gx.r8("wRTCBootStatus") & 1 == 1, gx.r8("wRTCBootStatus"))
    check(f"{label}: and started the clock (no halt)", gx.rtc_flags()[1] is False, gx.rtc_flags())
    assert gx.until_called(MENU, "start", blind=True, max_frames=3000)
    gx.press("a")
    gx.tick(60)
    check(f"{label}: the save has a clock (flag set)", gx.r8("wRTCFlags") == 1)
    gx.press("a")
    assert gx.until_called("InitClock", max_frames=1500), f"{label}: the time is not asked again"
    gx.snap(f"01_lost_{dh:02x}")
    gx.set_rtc_raw_dh(dh & 0x80)              # the clock runs now; keep the overflow to see the answer clear it
    assert gx.clock_ui(hour=16, minute=20, weekday=5), "clock not set"
    assert gx.until_called("OverworldLoop", max_frames=3000)
    gx.settle()
    c = gx.clock()
    check(f"{label}: Friday 16:2x after the answer", c[0] == 5 and c[1] == 16 and 20 <= c[2] <= 25, c)
    check(f"{label}: the loss is forgotten (status 0, overflow bit cleared)",
          gx.r8("wRTCBootStatus") == 0 and gx.rtc_flags()[0] is False, (gx.r8("wRTCBootStatus"), gx.rtc_flags()))
    # a clean boot after that asks nothing
    gx.reboot()
    gx.hits["InitClock"] = 0
    to_continue(gx)
    assert gx.until_called("OverworldLoop", max_frames=3000)
    check(f"{label}: next time, no question", gx.hits["InitClock"] == 0 and gx.r8("wRTCBootStatus") == 0)
    gx.settle()
    gx.set_rtc(gx.get_rtc()[0], gx.get_rtc()[1], gx.get_rtc()[2], gx.get_rtc()[3])  # (clean flags for the next round)
gx.close()
sys.exit(0 if ok else 1)
