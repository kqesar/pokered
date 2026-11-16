"""B5.11: the weekday and the time on the trainer card (START > the player's name). French
abbreviations DIM LUN MAR MER JEU VEN SAM and HH:MM, row 9 on both sides of the BADGES
title. The in-game time (RTC + start offset), all seven weekdays, the edges of the
periods (00:00, 03:59, 04:00, 09:59, 10:00, 17:59, 18:00, 23:59), every minute digit
shape, the start offset's carry into the day, the time frozen while the card is open
(static on open) and fresh the next time, the rest of the card intact (name, money,
play time of 3 digits, badges). Captures in ~/Images/pokemon-gx-tests/day-night/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_trainer_card_clock")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()
ABBR = ["DIM", "LUN", "MAR", "MER", "JEU", "VEN", "SAM"]
COLON = 0xD6


def open_card():
    gx.settle(stable=10)
    gx.start_menu(3)
    gx.tick(90)


def close_card():
    gx.press("b", after=30)
    gx.settle(stable=10)


def card_clock():
    """(weekday abbreviation, 'HH:MM', colon tile) as drawn on row 9."""
    day = gx.screen_text(1, 9, 3)
    t = gx.screen_text(15, 9, 2) + ":" + gx.screen_text(18, 9, 2)
    return day, t, gx.tile(17, 9)


def show(day, h, m, snap=None, s=0):
    gx.set_rtc(day, h, m, s)
    gx.tick(12)
    open_card()
    got = card_clock()
    if snap:
        gx.snap(snap)
    return got


# ---------------------------------------------------------------- every weekday
for day in range(7):
    got = show(day, 12, 0, snap=f"card_{ABBR[day].lower()}" if day in (0, 3, 6) else None)
    check(f"weekday {day}: {ABBR[day]} 12:00", got == (ABBR[day], "12:00", COLON), got)
    close_card()

# ---------------------------------------------------------------- edges of the periods and digit shapes
times = [(0, 0), (0, 1), (3, 59), (4, 0), (9, 59), (10, 0), (12, 0), (17, 59), (18, 0), (23, 59),
         (1, 11), (2, 22), (5, 5), (6, 40), (7, 8), (8, 9), (11, 10), (13, 33), (14, 50), (15, 15),
         (16, 16), (19, 19), (20, 20), (21, 21), (22, 7)]
for h, m in times:
    got = show(2, h, m, snap=f"card_{h:02d}{m:02d}" if (h, m) in ((0, 0), (9, 59), (18, 0), (23, 59)) else None)
    check(f"Tuesday {h:02d}:{m:02d}", got == ("MAR", f"{h:02d}:{m:02d}", COLON), got)
    close_card()
for m in range(0, 60, 7):
    got = show(5, 15, m)
    check(f"Friday 15:{m:02d}", got == ("VEN", f"15:{m:02d}", COLON), got)
    close_card()

# ---------------------------------------------------------------- the start offset (in-game time, not the RTC)
gx.w8("wStartDay", 3)                                      # Wednesday on RTC day 0
got = show(0, 12, 0)
check("start offset: RTC day 0 + 3 = MER", got[0] == "MER", got)
close_card()
gx.w8("wStartHour", 5)
got = show(0, 20, 30)                                      # 20:30 + 5:00 = 01:30 the day after
check("RTC 20:30 + 05:00 = 01:30 on Thursday (the carry changes the weekday)", got[:2] == ("JEU", "01:30"), got)
close_card()
gx.w8("wStartDay", 0)
gx.w8("wStartHour", 0)

# ---------------------------------------------------------------- the day-counter wrap
got = show(139, 23, 59, s=0)
check("day 139 (a Saturday): SAM 23:59", got[:2] == ("SAM", "23:59"), got)
close_card()
got = show(140, 0, 0)
check("day 140 wraps to 0: DIM 00:00 (the weekday goes on)", got[:2] == ("DIM", "00:00") and gx.get_rtc()[0] == 0, got)
close_card()

# ---------------------------------------------------------------- static on open, fresh on the next one
gx.set_rtc(1, 9, 58, 0)
gx.tick(12)
open_card()
first = card_clock()
gx.wait_seconds(150)                                       # 2.5 minutes of clock with the card open
check("the card is static while it is open (09:58 stays)", card_clock() == first == ("LUN", "09:58", COLON),
      (first, card_clock()))
close_card()
open_card()
got = card_clock()
check("the next opening reads the new time (about 10:00 or 10:01)", got[0] == "LUN" and got[1] in ("10:00", "10:01"), got)
gx.snap("card_reopened")
close_card()

# ---------------------------------------------------------------- the rest of the card
gx.w8("wPlayTimeHours", 123)
gx.w8("wPlayTimeMinutes", 45)
gx.set_rtc(4, 18, 30)
gx.tick(12)
open_card()
check("labels and values of the card intact (NOM/ ARG./ TEMPS/ and the play time)",
      gx.screen_text(2, 2, 4) == "NOM/" and gx.screen_text(2, 4, 5) == "ARG./" and gx.screen_text(2, 6, 6) == "TEMPS/"
      and gx.screen_text(9, 6, 3) == "123", [gx.screen_text(0, r, 20) for r in (2, 4, 6)])
check("the BADGES title is still on row 9 between the clock fields", gx.screen_text(7, 9, 6) == "BADGES",
      gx.screen_text(0, 9, 20))
check("the columns between the weekday and the title and between the title and the time are blank",
      gx.screen_text(4, 9, 2) == "  " and [gx.tile(c, 9) for c in (4, 5)] == [0x7F, 0x7F],
      [gx.tile(c, 9) for c in range(0, 20)])
check("nothing drawn on row 8 (between the box and the title)", gx.screen_text(0, 8, 20).strip() == "",
      gx.screen_text(0, 8, 20))
check("the clock: JEU 18:30", card_clock() == ("JEU", "18:30", COLON), card_clock())
gx.snap("card_full")
close_card()

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
