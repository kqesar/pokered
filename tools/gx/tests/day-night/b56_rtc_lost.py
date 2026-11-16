"""B5.6: a lost clock (release ROM). If the MBC3 clock was halted, had overflowed (battery
lost, or the cartridge left off for over 511 days) or shows a time no clock can show
(registers never set, e.g. hours 30) when the game starts, StartClock notes it in
wRTCBootStatus, resets the RTC to day 0, 00:00:00 and leaves it halted: the stored
start offset no longer matches, so CONTINUE asks the time again, once, and the answer
starts the clock. Turned off before answering, the game asks again at the next boot
(the halt bit keeps the loss). With a healthy clock nothing is asked."""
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

# DH flags, or the S M H registers of a running clock that no clock can show (a blank chip)
CASES = (("halted (battery lost)", 0x40, None), ("overflowed (more than 511 days)", 0x80, None),
         ("both", 0xC0, None), ("hours 30 (registers never set)", 0x00, (5, 6, 30)),
         ("seconds 60 (registers never set)", 0x00, (60, 6, 7)))
for n, (label, dh, regs) in enumerate(CASES):
    if regs:
        gx._rtc_regs(write=(0x40, *regs, 0, 0))   # halt, S, M, H, DL, then DH 0: running
    else:
        gx.set_rtc_raw_dh(dh)
        check(f"{label}: the clock registers say so", gx.rtc_flags() == (bool(dh & 0x80), bool(dh & 0x40)), gx.rtc_flags())
    gx.reboot()
    gx.hits["InitClock"] = 0
    gx.hits["OverworldLoop"] = 0
    # at boot, StartClock ran: it noted the loss, reset the clock and keeps it halted
    gx.tick(400)
    check(f"{label}: StartClock noted it (wRTCBootStatus bit 0)", gx.r8("wRTCBootStatus") & 1 == 1, gx.r8("wRTCBootStatus"))
    check(f"{label}: and stopped the clock at day 0, 00:00:00 (halt, no overflow)",
          gx.rtc_flags() == (False, True) and gx.get_rtc() == (0, 0, 0, 0), (gx.rtc_flags(), gx.get_rtc()))
    if label == CASES[0][0]:
        # turned off at the title screen, before any answer: the next boot still knows
        gx.reboot()
        gx.tick(400)
        check(f"{label}: off before the answer: still noted at the next boot",
              gx.r8("wRTCBootStatus") & 1 == 1 and gx.rtc_flags()[1] is True, (gx.r8("wRTCBootStatus"), gx.rtc_flags()))
    assert gx.until_called(MENU, "start", blind=True, max_frames=3000)
    gx.press("a")
    gx.tick(60)
    check(f"{label}: the save has a clock (flag set)", gx.r8("wRTCFlags") == 1)
    gx.press("a")
    assert gx.until_called("InitClock", max_frames=1500), f"{label}: the time is not asked again"
    gx.snap(f"01_lost_{n}")
    gx.set_rtc_raw_dh(0xC0)                   # (still halted; an overflow too, to see the answer clear it)
    assert gx.clock_ui(hour=16, minute=20, weekday=5), "clock not set"
    assert gx.until_called("OverworldLoop", max_frames=3000)
    gx.settle()
    c = gx.clock()
    check(f"{label}: Friday 16:2x after the answer", c[0] == 5 and c[1] == 16 and 20 <= c[2] <= 25, c)
    check(f"{label}: the loss is forgotten (status 0, overflow bit cleared, clock running)",
          gx.r8("wRTCBootStatus") == 0 and gx.rtc_flags() == (False, False), (gx.r8("wRTCBootStatus"), gx.rtc_flags()))
    rtc = gx.get_rtc()
    check(f"{label}: the answer restarted the clock from day 0, 00:00 (valid registers)",
          rtc[0] == 0 and rtc[1] == 0 and rtc[2] < 5, rtc)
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
