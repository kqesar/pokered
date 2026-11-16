"""B5.6: the clock-set screens, many answers (debug ROM: InitClock is called from the
overworld, answers scripted). Each answer must give back the chosen weekday / hour /
minute through the start offset whatever the RTC reads: the borrows of InitTime (seconds,
minutes, hours, days) with the RTC at awkward values, and the response text of each
period of the day (night / morning / day)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b56_clock_variants")
gx.boot_debug()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text(col, row, n=18):
    return gx.screen_text(col, row, n).rstrip()


def run(rtc, hour, minute, weekday, no_first=False):
    """Set the RTC, run InitClock with these answers; returns the in-game
    (weekday, hour, minute, second) read right after (UpdateTime), the response
    text's first line, and the start offset."""
    gx.set_rtc(*rtc)
    gx.w8("wRTCFlags", 0)
    for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond"):
        gx.w8(n, 0)
    done = gx.call_async("InitClock")
    assert gx.clock_ui(hour, minute, weekday, no_first), "clock not set"
    first = None
    for _ in range(600):                       # the response text, then the end of the screen
        if done():
            break
        if first is None and text(1, 14) and not text(1, 14).startswith("Nous sommes"):
            first = text(1, 14)
        if gx.hits["WaitForTextScrollButtonPress"] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
        gx.tick()
    assert done(), "InitClock did not return"
    gx.call("UpdateTime")
    return (gx.r8("wCurDay") % 7, gx.r8("hHours"), gx.r8("hMinutes"), gx.r8("hSeconds")), first, \
        [gx.r8(n) for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond")]


# ---- awkward RTC values for the borrows: everything the offset must absorb
CASES = [
    ((0, 0, 0, 0), 10, 10, 1),          # RTC at the origin
    ((0, 23, 59, 59), 0, 5, 0),          # RTC just before midnight, wanted time just after: all borrows
    ((3, 12, 30, 45), 12, 30, 3),        # wanted = RTC but for the seconds (borrow from the minutes)
    ((100, 5, 59, 59), 6, 0, 6),         # minutes borrow, hours borrow
    ((139, 23, 59, 59), 1, 1, 2),        # last second of the 140-day cycle
    ((6, 0, 0, 0), 23, 59, 1),           # wanted weekday before the RTC day: days borrow
    ((127, 18, 45, 30), 9, 15, 5),
]
for rtc, hour, minute, weekday in CASES:
    got, first, start = run(rtc, hour, minute, weekday)
    # a few seconds pass between the confirmation and the reading
    ok_time = got[0] == weekday and got[1] == hour and minute <= got[2] <= minute + 1
    check(f"RTC {rtc} -> wanted weekday {weekday} {hour:02d}:{minute:02d}: game reads {got[0]} {got[1]:02d}:{got[2]:02d}:{got[3]:02d}",
          ok_time, f"start offset {start}")
    check("  start offset in range (weekday 0-6, hour < 24, minute and second < 60)",
          start[0] < 7 and start[1] < 24 and start[2] < 60 and start[3] < 60, start)

# ---- every weekday, every hour (minute 10 keeps the reading away from an hour edge)
bad = []
for weekday in range(7):
    got, first, start = run((37, 14, 20, 10), 12, 10, weekday)
    if got[0] != weekday or got[1] != 12:
        bad.append((weekday, got))
check("all 7 weekdays", not bad, bad or "ok")
bad = []
for hour in (0, 1, 3, 4, 7, 9, 10, 12, 17, 18, 22, 23):
    got, first, start = run((37, 14, 20, 10), hour, 10, 3)
    if got[0] != 3 or got[1] != hour or not 10 <= got[2] <= 11:
        bad.append((hour, got))
check("hours across the day (borders of each period included)", not bad, bad or "ok")

# ---- the response text of each period: night 0-3, morning 4-9, day 10-17, night 18-23
# (screen_text decodes … as ⋯)
FIRST = {"night": "Il fait si noir⋯", "morning": "Quoi, déjà le", "day": "Mince! J'ai dormi"}
period = lambda h: "night" if h < 4 or h >= 18 else "morning" if h < 10 else "day"
bad = []
for hour in (0, 3, 4, 9, 10, 17, 18, 23):
    got, first, start = run((0, 8, 0, 0), hour, 10, 1)
    if first != FIRST[period(hour)]:
        bad.append((hour, first))
check("response text by period (3 / 4, 9 / 10, 17 / 18 are the borders)", not bad, bad or "ok")

# ---- answering NO to the hour confirmation changes nothing but costs one more round
got, first, start = run((0, 8, 0, 0), 15, 45, 5, no_first=True)
check("NO to the hour confirmation, then the answers: Friday 15:45", got[0] == 5 and got[1] == 15 and 45 <= got[2] <= 46, got)

gx.close()
sys.exit(0 if ok else 1)
