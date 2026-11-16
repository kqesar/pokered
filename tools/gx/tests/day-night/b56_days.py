"""B5.6: the day counter (debug ROM, overworld). Midnight rollover and the weekday (0 =
Sunday, wCurDay % 7), the weekday offset of the start (wStartDay), the carry from the
start offset's hours, the 140-day cycle of the MBC3 counter (FixDays: modulo 140, the
clock is rewritten, the weekday does not move because 140 = 20 weeks), the counter's
256 bit, and the overflow flag."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b56_days")
gx.boot_debug()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def settle(n=8):
    gx.tick(n)
    return gx.clock()


# ---- the weekday follows the RTC day with no start offset: day 0 is a Sunday
for day in range(0, 14):
    gx.set_rtc(day, 12, 0)
    wd = settle()[0]
    if wd != day % 7:
        check("weekday = day % 7", False, (day, wd))
        break
else:
    check("weekday = day % 7 over two weeks", True)

# ---- midnight: 23:59:58 -> 00:00:0x of the next day, the weekday moves with it
for day in (0, 3, 6):
    gx.set_rtc(day, 23, 59, 58)
    gx.tick(6)
    before = gx.clock()
    gx.wait_seconds(3)
    after = gx.clock()
    check(f"midnight after day {day}: {before[:3]} -> {after[:3]}",
          before[0] == day % 7 and before[1] == 23 and after[0] == (day + 1) % 7 and after[1] == 0 and after[2] == 0,
          (before, after))
    check("  night before and after midnight", before[4] == after[4] == gx.const("NITE_F"))

# ---- Saturday midnight -> Sunday
gx.set_rtc(6, 23, 59, 58)
gx.tick(6)
gx.wait_seconds(3)
check("Saturday 23:59 -> Sunday 00:00", gx.clock()[0] == 0 and gx.clock()[1] == 0, gx.clock())

# ---- start day: offset 3 (Wednesday on RTC day 0)
gx.w8("wStartDay", 3)
for day, expect in ((0, 3), (1, 4), (4, 0), (6, 2), (7, 3)):
    gx.set_rtc(day, 12, 0)
    check(f"wStartDay 3 + RTC day {day} = weekday {expect}", settle()[0] == expect, settle()[0])
# the hours of the start offset carry into the day
gx.w8("wStartHour", 5)
gx.set_rtc(0, 20, 0)                       # 20:00 + 05:00 = 01:00 the next day
w, h, m, s, tod = settle()
check("20:00 + 5 h = 01:00 the day after (weekday 3 -> 4)", (w, h, m) == (4, 1, 0), (w, h, m))
gx.w8("wStartDay", 0)
gx.w8("wStartHour", 0)

# ---- the 140-day cycle: the clock is rewritten
gx.set_rtc(139, 23, 59, 58)
gx.tick(6)
before = gx.clock()
check("day 139 (Saturday-based: 139 % 7 = 6)", before[0] == 6 and gx.get_rtc()[0] == 139, before)
gx.wait_seconds(3)
after = gx.clock()
rtc = gx.get_rtc()
check("day 139 -> 140: the weekday goes on (Sunday), 00:00",
      after[0] == 0 and after[1] == 0, after)
check("the RTC day counter was rewritten to 0 (140 days = 20 weeks)", rtc[0] == 0 and rtc[1] == 0, rtc)
for day, expect_rtc in ((140, 0), (141, 1), (279, 139), (280, 0), (300, 20), (511, 91)):
    gx.set_rtc(day, 12, 0)
    w = settle(10)[0]
    rtc = gx.get_rtc()
    check(f"RTC day {day}: weekday {day % 7}, counter rewritten to {expect_rtc}",
          w == day % 7 and rtc[0] == expect_rtc, (w, rtc))
check("the clock is running after the rewrite", gx.rtc_flags() == (False, False), gx.rtc_flags())
# the weekday is stable across the rewrite
gx.set_rtc(200, 8, 0)
w1 = settle(10)[0]
gx.tick(60)
check("weekday 200 % 7 = 4 before and after FixDays rewrote the counter", w1 == 4 and gx.clock()[0] == 4, (w1, gx.clock()[0]))

# ---- the counter's carry (more than 511 days): no overflow in the game's weekday after a reboot test
# (the lost clock case is in b56_rtc_lost.py)
gx.close()
sys.exit(0 if ok else 1)
