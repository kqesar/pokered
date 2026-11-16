"""B5.6: wTimeOfDay from the MBC3 clock, in the overworld (debug ROM). Morning
04:00-09:59, day 10:00-17:59, night 18:00-03:59 (Crystal's TimesOfDay): all 24
hours, each boundary crossed by the running clock (3:59 -> 4:00, 9:59 -> 10:00,
17:59 -> 18:00, 23:59 -> 0:00), the start offset added to the clock (with the
minute / hour carries), and the refresh at 60 fps and while walking."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b56_time_of_day")
gx.boot_debug()
gx.encounters = False
MORN, DAY, NITE = gx.const("MORN_F", "DAY_F", "NITE_F")
NAMES = {MORN: "morning", DAY: "day", NITE: "night"}
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def expected(hour):
    return NITE if hour < 4 else MORN if hour < 10 else DAY if hour < 18 else NITE


check("period constants (Crystal: MORN_F 0, DAY_F 1, NITE_F 2)", (MORN, DAY, NITE) == (0, 1, 2), (MORN, DAY, NITE))
check("hours (4, 10, 18)", gx.const("MORN_HOUR", "DAY_HOUR", "NITE_HOUR") == [4, 10, 18])
check("no clock set: start offset 0", [gx.r8(n) for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond")] == [0] * 4)

# ---- every hour (the loop refreshes it while the player stands still)
bad = []
for hour in range(24):
    gx.set_rtc(0, hour, 30)
    gx.tick(8)
    wd, h, m, s, tod = gx.clock()
    if (h, m) != (hour, 30) or tod != expected(hour):
        bad.append((hour, h, m, tod))
check("all 24 hours at :30", not bad, bad or "ok")

# ---- boundaries crossed by the running clock: the period flips with the hour, in the
# same refresh (hours and period always agree), and we see both sides
for h0, before, after in ((3, NITE, MORN), (9, MORN, DAY), (17, DAY, NITE), (23, NITE, NITE)):
    gx.set_rtc(0, h0, 59, 57)
    gx.tick(6)
    seen, consistent = [], True
    for _ in range(gx.rtc_frames(5)):           # 5 s of clock time
        gx.tick()
        wd, h, m, s, tod = gx.clock()
        consistent &= tod == expected(h)
        if not seen or seen[-1][:2] != (h, tod):
            seen.append((h, tod, m, s))
    hours = [x[0] for x in seen]
    check(f"{h0}:59 -> {(h0 + 1) % 24}:00", hours[0] == h0 and hours[-1] == (h0 + 1) % 24
          and seen[0][1] == before and seen[-1][1] == after and consistent,
          f"{NAMES[before]} -> {NAMES[after]}, flip at {seen[-1][2]:02d}:{seen[-1][3]:02d}")
    # the flip happens at x:00:00 (seconds counted from the start of the new hour)
    check("  the first refresh of the new hour is within 2 s of :00", seen[-1][2] == 0 and seen[-1][3] <= 2, seen[-1])

# ---- start offset: in-game = RTC + wStart*, carry from seconds up to the day
gx.w8("wStartHour", 5)
gx.w8("wStartMinute", 40)
gx.set_rtc(0, 3, 30, 0)               # 03:30 + 05:40 = 09:10: morning
gx.tick(10)
wd, h, m, s, tod = gx.clock()
check("offset +5:40 on 03:30 = 09:10 (carry minutes -> hours)", (h, m) == (9, 10) and tod == MORN, (h, m, NAMES.get(tod)))
gx.set_rtc(0, 4, 20, 0)               # 10:00 exactly: day
gx.tick(10)
wd, h, m, s, tod = gx.clock()
check("offset +5:40 on 04:20 = 10:00 sharp, the day starts", (h, m) == (10, 0) and tod == DAY, (h, m, NAMES.get(tod)))
gx.set_rtc(0, 12, 19, 0)              # 18:00 - 1 min: day; +1 min later: night
gx.tick(10)
wd, h, m, s, tod = gx.clock()
check("offset +5:40 on 12:19 = 17:59, still day", (h, m) == (17, 59) and tod == DAY, (h, m, NAMES.get(tod)))
gx.set_rtc(0, 12, 20, 0)
gx.tick(10)
wd, h, m, s, tod = gx.clock()
check("offset +5:40 on 12:20 = 18:00, night", (h, m) == (18, 0) and tod == NITE, (h, m, NAMES.get(tod)))
gx.w8("wStartSecond", 45)
gx.set_rtc(0, 20, 20, 30)             # 20:20:30 + 5:40:45 = 26:01:15 -> 02:01:15 next day
gx.tick(6)                            # (a colour fade may be running: it refreshes the clock every 4 frames)
wd, h, m, s, tod = gx.clock()
check("seconds, minutes and hours all carry (20:20:30 + 5:40:45 = 02:01:15)", (h, m) == (2, 1) and tod == NITE
      and abs(s - 15) <= 2, (h, m, s, NAMES.get(tod)))
for n in ("wStartHour", "wStartMinute", "wStartSecond"):
    gx.w8(n, 0)

# ---- the loop refreshes at 60 fps and while walking too
gx.w8("wOptions3", 1)                 # 60 fps overworld
gx.set_rtc(0, 9, 59, 59)
gx.tick(2)
for d in ("down", "up") * 4:
    gx.step(d)
wd, h, m, s, tod = gx.clock()
check("60 fps, walking across 10:00: day", h == 10 and tod == DAY, (h, m, s, NAMES.get(tod)))
gx.w8("wOptions3", 0)
gx.set_rtc(0, 17, 59, 59)
for d in ("down", "up") * 4:
    gx.step(d)
wd, h, m, s, tod = gx.clock()
check("30 fps, walking across 18:00: night", h == 18 and tod == NITE, (h, m, s, NAMES.get(tod)))

# ---- the exposed routine: farcall UpdateTime refreshes without the overworld loop
with gx.stub("OverworldLoopDelay"):
    gx.set_rtc(0, 10, 0, 0)
    gx.tick(5)                        # the loop is stubbed: nothing refreshes the time
    before = gx.r8("wTimeOfDay")
    gx.call("UpdateTime")
    check("UpdateTime called from a test refreshes wTimeOfDay", before == NITE and gx.r8("wTimeOfDay") == DAY,
          (NAMES.get(before), NAMES.get(gx.r8("wTimeOfDay"))))

gx.close()
sys.exit(0 if ok else 1)
