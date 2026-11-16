"""B5.11 unit tests of what reads the happiness (no NPC, no dialogue): the six tiers
of GetHappinessTier at every value 0-255, the haircut brothers' data (open days,
prices, daily flag bits, odds) against an independent copy of Crystal's, HaircutRoll
on all 256 random bytes (the rows come out in Crystal's proportions), RefreshDailyFlags
(same day keeps, new day clears, the 139 -> 0 wrap clears, 140 days apart is the known
blind spot) and the layout of the saved bytes."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_units")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()


def rom(label, n, off=0):
    bank, addr = gx.sym[label]
    return [gx.pb.memory[bank, addr + off + i] for i in range(n)]


def weekdays(mask):
    return {d for d in range(7) if mask >> d & 1}


# ---------------------------------------------------------------- tiers
check("limits 50 / 100 / 150 / 200 / 250", rom("HappinessTierLimits", 5) == [50, 100, 150, 200, 250],
      rom("HappinessTierLimits", 5))
bad = []
for v in range(256):
    tier = sum(v >= t for t in (50, 100, 150, 200, 250))
    got = gx.call("GetHappinessTier", {"A": v})["A"]
    if got != tier:
        bad.append((v, got, tier))
check("GetHappinessTier is Crystal's ladder for every value 0-255", not bad, bad[:5])
for v in (0, 49, 50, 99, 100, 149, 150, 199, 200, 249, 250, 255):
    H.set_happy(gx, 0, v)
    e = gx.call("GetLeadHappinessTier")["E"]
    want = sum(v >= t for t in (50, 100, 150, 200, 250))
    check(f"GetLeadHappinessTier (follower) at {v}: tier in e", e == want, f"{e} want {want}")

# ---------------------------------------------------------------- brothers' data
DAYS = {"Older": {2, 4, 6}, "Younger": {0, 3, 5}}      # Tuesday Thursday Saturday / Sunday Wednesday Friday
PRICE = {"Older": [0x00, 0x05, 0x00], "Younger": [0x00, 0x03, 0x00]}
BIT = {"Older": "BIT_DAILY_OLDER_CUT", "Younger": "BIT_DAILY_YOUNGER_CUT"}
# Crystal's data/events/happiness_probabilities.asm: (threshold, event); `percent` = * $ff / 100
ODDS = {
    "Older": [(30 * 255 // 100, "HAPPINESS_OLDERCUT1"), (50 * 255 // 100 + 1, "HAPPINESS_OLDERCUT2"),
              (255, "HAPPINESS_OLDERCUT3")],
    "Younger": [(60 * 255 // 100 + 1, "HAPPINESS_YOUNGCUT1"), (30 * 255 // 100, "HAPPINESS_YOUNGCUT2"),
                (255, "HAPPINESS_YOUNGCUT3")],
}
NOMINAL = {"Older": (30, 50, 20), "Younger": (60, 30, 10)}   # Crystal's comments, in percent
for who in ("Older", "Younger"):
    d = f"{who}HaircutData"
    mask, flag = rom(d, 2)
    check(f"{who}: open days", weekdays(mask) == DAYS[who], sorted(weekdays(mask)))
    check(f"{who}: daily flag mask is bit {BIT[who]}", flag == 1 << C(BIT[who]), flag)
    check(f"{who}: price in BCD", rom(d, 3, 2) == PRICE[who], rom(d, 3, 2))
    odds = rom(f"{d}.odds", 6)
    check(f"{who}: odds table = Crystal's thresholds and events",
          odds == [x for t, e in ODDS[who] for x in (t, C(e))], odds)
    # every random byte through the real HaircutRoll
    counts = [0, 0, 0]
    odds_addr = gx.addr(f"{d}.odds")
    wrong = []
    for a in range(256):
        regs = gx.call("HaircutRoll", {"A": a, "HL": odds_addr})
        row, event = regs["B"], regs["E"]
        t = a
        want_row = 0
        for th, _ in ODDS[who]:
            t -= th
            if t < 0:
                break
            want_row += 1
        counts[row] += 1
        if row != want_row or event != C(ODDS[who][row][1]):
            wrong.append((a, row, event))
    check(f"{who}: HaircutRoll row and event for all 256 bytes", not wrong, wrong[:5])
    pct = [round(c * 100 / 256, 1) for c in counts]
    check(f"{who}: proportions {pct} within 1 point of Crystal's {NOMINAL[who]}",
          all(abs(p - n) < 1 for p, n in zip(pct, NOMINAL[who])), counts)
check("every weekday but Monday has one brother, none has both",
      DAYS["Older"] | DAYS["Younger"] == {0, 2, 3, 4, 5, 6} and not DAYS["Older"] & DAYS["Younger"])
check("three distinct daily bits", len({C(b) for b in list(BIT.values()) + ["BIT_DAILY_GROOMING"]}) == 3)

# ---------------------------------------------------------------- RefreshDailyFlags
def refresh(flags, flag_day, cur_day):
    gx.w8("wDailyFlags", flags)
    gx.w8("wDailyFlagsDay", flag_day)
    gx.w8("wCurDay", cur_day)
    gx.call("RefreshDailyFlags")
    return H.daily(gx)


check("same day: the flags stay", refresh(0b101, 7, 7) == (0b101, 7))
check("a new day clears them and takes the day", refresh(0b111, 7, 8) == (0, 8))
check("the day before (clock set back) clears too", refresh(0b111, 8, 7) == (0, 7))
check("day 0 and flags 0: nothing happens", refresh(0, 0, 0) == (0, 0))
check("an old save (flags 0, day 0) on day 100: flags 0, day 100", refresh(0, 0, 100) == (0, 100))
check("the 140-day wrap, 139 -> 0, clears", refresh(0b1, 139, 0) == (0, 0))
check("wrap, 139 -> 5 (Tuesday after the wrap) clears", refresh(0b1, 139, 5) == (0, 5))
for d in range(140):
    f, day = refresh(0b11, d, (d + 1) % 140)
    if f or day != (d + 1) % 140:
        check("every day change over a whole cycle clears", False, (d, f, day))
        break
else:
    check("every day change over a whole cycle (0-139, wrap included) clears", True)
# the one blind spot: wCurDay repeats only after exactly 140 days (documented)
check("known limit: the same day number 140 days later keeps the flags", refresh(0b1, 42, 42) == (1, 42))
gx.set_mem(gx.addr("wDailyFlagsDay") + 1, 0xAA)
refresh(1, 1, 2)
check("RefreshDailyFlags leaves the reserved byte alone", gx.mem(gx.addr("wDailyFlagsDay") + 1) == 0xAA)

# ---------------------------------------------------------------- layout
A = gx.addr
check("wDailyFlags, wDailyFlagsDay right after wCurTimeOfDay, in the old ds 3",
      A("wDailyFlags") == A("wCurTimeOfDay") + 1 and A("wDailyFlagsDay") == A("wCurTimeOfDay") + 2,
      (hex(A("wCurTimeOfDay")), hex(A("wDailyFlags")), hex(A("wDailyFlagsDay"))))
check("one reserved byte left before wPlayTimeHours", A("wPlayTimeHours") == A("wDailyFlagsDay") + 2,
      (hex(A("wDailyFlagsDay")), hex(A("wPlayTimeHours"))))
check("wGXSaveVersion is still 7 bytes before wPlayTimeHours", A("wGXSaveVersion") + 7 == A("wPlayTimeHours"))

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
