"""B5.6: the clock-set screens at New Game (release ROM, video). After NEW GAME, before
Oak's first word, the player is asked the hour, the minute and the weekday, in French
(Zzz... Hein? Quoi?). Checks the texts on screen, the selector boxes with their arrows,
the wrap-around of each value (UP from the last, DOWN from 0), the NO answer (back to
the hour), then that the start offset makes the in-game clock equal to the chosen
time, that the "clock set" flag is on, and that Oak's speech goes on."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b56_clock_set_screen", debug=False, video=True)
MENU = "HandleMenuInput"
gx.watch(MENU, "InitClock", "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings", "DisplayTwoOptionMenu", "OverworldLoop")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text(col, row, n=18):
    return gx.screen_text(col, row, n).rstrip()


gx.caption = "New Game: set the clock"
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
check("no clock yet (flag off, start offset 0)", gx.r8("wRTCFlags") == 0 and gx.r8("wStartHour") == 0)
gx.set_rtc(0, 20, 0, 0)                       # the cartridge clock reads 20:00:00 on day 0
gx.press("a")                                 # NEW GAME
assert gx.until_called("InitClock", max_frames=3000), "no clock screen"
check("the clock screen comes before Oak's speech", gx.hits["ChoosePlayerName"] == 0)

# ---- the intro text: Oak woken up
gx.tick(40)
check("intro text: Zzz (screen_text decodes … as ⋯)", text(1, 14).startswith("⋯Zzz⋯ Hein?"), repr(text(1, 14)))
gx.snap("01_intro")
gx.press("a", after=60)
check("intro text: Quoi?", "Quoi?" in text(1, 14) or "Quoi?" in text(1, 16), (text(1, 14), text(1, 16)))
gx.hold_still(1)
assert gx.until(lambda: text(1, 14, 12) == "Quelle heure", "a", 600), "no hour question"
gx.tick(20)
check("hour question", text(1, 16, 7) == "est-il?", text(1, 16))
check("hour box: default 10:00, day, arrows on the border",
      text(5, 7, 10).replace("  ", " ") .startswith(" JOUR 10 h") and gx.tile(11, 6) == 1 and gx.tile(11, 8) == 0xEE,
      (text(5, 7, 10), gx.tile(11, 6), gx.tile(11, 8)))
# polish: the box is centered (columns 3-16) with a blank column inside each border, and
# the arrows point at the value (above / below its first digit), not between two words
check("hour box: centered, padded, the arrows over the hour's digits",
      gx.screen_text(3, 6, 1) == "┌" and gx.screen_text(16, 6, 1) == "┐" and gx.screen_text(3, 7, 1) == "│"
      and gx.screen_text(16, 7, 1) == "│" and text(4, 7, 1) == "" and text(15, 7, 1) == ""
      and gx.screen_text(11, 7, 2) == "10" and gx.tile(11, 6) == 1 and gx.tile(11, 8) == 0xEE,
      [gx.screen_text(3, r, 14) for r in (6, 7, 8)])
gx.snap("02_hour")

# ---- wrap-around of the hour, the period name changes with it
def box():
    return " ".join(text(5, 7, 10).split())


def press(button, n=1):
    for _ in range(n):
        gx.press(button, hold=3, after=3)


def expect_box(label, hour):
    check(f"hour box reads {label!r}", box() == label and gx.r8("wStartDay", 1) == hour, box())


press("down", 10)
expect_box("NUIT 00 h", 0)
press("down")
expect_box("NUIT 23 h", 23)
press("up")
expect_box("NUIT 00 h", 0)
press("up", 4)
expect_box("MATIN 04 h", 4)
press("up", 6)
expect_box("JOUR 10 h", 10)
press("up", 8)
expect_box("NUIT 18 h", 18)
gx.snap("03_hour_night")
press("up", 13)                                # 18 + 13 = 31: wraps 23 -> 0, lands on 7
expect_box("MATIN 07 h", 7)

# ---- confirm, answer NO: back to the hour question
gx.press("a", after=0)
assert gx.until(lambda: text(1, 14, 6) == "Il est", None, 300)
gx.tick(30)
check("hour confirmation", text(1, 14) == "Il est 7 h," and text(1, 16) == "c'est bien ça?", (text(1, 14), text(1, 16)))
gx.snap("04_hour_confirm")
gx.press("down", after=6)                     # NO
gx.press("a", after=0)
assert gx.until(lambda: text(1, 14, 12) == "Quelle heure", None, 300)
gx.tick(20)
check("NO: back to the hour question, the hour is kept", box() == "MATIN 07 h", box())
gx.press("a", after=0)
assert gx.until(lambda: text(1, 14, 6) == "Il est", None, 300)
gx.tick(30)
gx.press("a", after=0)                        # YES

# ---- minutes
assert gx.until(lambda: text(1, 14, 13) == "Et combien de", "a", 300)
gx.tick(20)
mbox = lambda: " ".join(text(5, 7, 10).split())
check("minute box: 00 min, the arrows over the minutes' digits",
      mbox() == "00 min" and gx.screen_text(7, 7, 2) == "00" and gx.tile(7, 6) == 1 and gx.tile(7, 8) == 0xEE,
      [gx.screen_text(3, r, 14) for r in (6, 7, 8)])
gx.press("down", hold=3, after=3)
check("minutes wrap 0 -> 59", mbox() == "59 min" and gx.r8("wStartDay", 2) == 59, mbox())
gx.press("up", hold=3, after=3)
check("minutes wrap 59 -> 0", mbox() == "00 min", mbox())
gx.snap("05_minutes")
for _ in range(30):
    gx.press("up", hold=3, after=3)
check("minutes: 30", mbox() == "30 min", mbox())
gx.press("a", after=0)
assert gx.until(lambda: text(1, 14, 3) == "Ah,", None, 300)
gx.tick(30)
check("minute confirmation", text(1, 14) == "Ah, 30 min?" and text(1, 16) == "C'est bien ça?", (text(1, 14), text(1, 16)))
gx.press("a", after=0)

# ---- weekday
assert gx.until(lambda: text(1, 14, 12) == "Et quel jour", "a", 300)
gx.tick(20)
dbox = lambda: text(6, 7, 8)
check("weekday box starts on LUNDI, arrows on the name", dbox() == "LUNDI" and gx.r8("wStartDay", 0) == 1
      and gx.tile(9, 6) == 1 and gx.tile(9, 8) == 0xEE, [gx.screen_text(3, r, 14) for r in (6, 7, 8)])
gx.snap("06_weekday")
names = []
for _ in range(7):
    gx.press("up", hold=3, after=3)
    names.append(dbox())
check("UP cycles through the week, Sunday after Saturday", names == ["MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE", "LUNDI"], names)
gx.press("down", hold=3, after=3)
check("DOWN from Monday: DIMANCHE (0)", dbox() == "DIMANCHE" and gx.r8("wStartDay", 0) == 0, dbox())
gx.press("down", hold=3, after=3)
check("DOWN from Sunday: SAMEDI (6)", dbox() == "SAMEDI" and gx.r8("wStartDay", 0) == 6, dbox())
for _ in range(3):
    gx.press("up", hold=3, after=3)
check("MARDI chosen (2)", dbox() == "MARDI" and gx.r8("wStartDay", 0) == 2, dbox())
gx.press("a", after=0)
assert gx.until(lambda: text(1, 14, 16) == "Nous sommes bien", None, 300)
gx.tick(30)
check("weekday confirmation", text(1, 16) == "MARDI?", text(1, 16))
gx.snap("07_weekday_confirm")
gx.press("a", after=0)                        # YES: InitTime
assert gx.until(lambda: gx.r8("wRTCFlags") & 1, None, 300), "clock not set"
rtc_set = gx.get_rtc()
check("flag 'clock set' on", gx.r8("wRTCFlags") == 1, gx.r8("wRTCFlags"))
start = [gx.r8(n) for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond")]
check("start offset: Tuesday 07:30:00 minus the RTC (20:00:xx day 0)",
      start[0] < 7 and start[1] < 24 and start[2] < 60 and start[3] < 60, start)
print("RTC", rtc_set, "start offset (day, h, m, s)", start)
# the response text of a morning hour
assert gx.until(lambda: text(1, 14, 5) == "Quoi,", None, 600), \
    f"no response: {[text(1, r) for r in range(12, 18)]}"
check("response text for the morning", text(1, 14) == "Quoi, déjà le" and "matin" in text(1, 16), (text(1, 14), text(1, 16)))
gx.snap("08_response")

# ---- Oak's speech goes on, then the game; the clock reads the chosen time + what passed
assert gx.until_called("ChoosePlayerName", max_frames=8000), "Oak's speech does not go on"
assert gx.until_called(MENU, None)
gx.menu_select(1)                               # a preset name
gx.press("a")
assert gx.until_called("ChooseRivalName", max_frames=3000), "no rival name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
assert gx.until_called("ChooseGameSettings", max_frames=3000), "no game settings"
assert gx.until_called("DisplayTwoOptionMenu"), "no difficulty menu"
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                                   # NORMAL
assert gx.until_called("DisplayTwoOptionMenu"), "no level cap question"
gx.until_called(MENU, None, max_frames=120)
gx.press("b")                                   # NO level cap
assert gx.until_called("OverworldLoop", max_frames=6000), "no game"
gx.settle()
rtc_now = gx.get_rtc()
gx.tick(5)
wd, h, m, s, tod = gx.clock()
elapsed = ((rtc_now[0] - rtc_set[0]) * 86400 + (rtc_now[1] - rtc_set[1]) * 3600
           + (rtc_now[2] - rtc_set[2]) * 60 + rtc_now[3] - rtc_set[3])
total = (2 * 86400 + 7 * 3600 + 30 * 60 + elapsed)       # Tuesday 07:30:00 + elapsed
exp = ((total // 86400) % 7, total // 3600 % 24, total // 60 % 60)
check("in-game clock = Tuesday 07:30 + the time since (within a minute)",
      (wd, h) == exp[:2] and abs(m - exp[2]) <= 1,
      f"game {wd} {h:02d}:{m:02d}:{s:02d}, expected {exp}, elapsed {elapsed} s")
check("wTimeOfDay: morning", tod == gx.const("MORN_F"), tod)
gx.snap("09_in_game")
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
sys.exit(0 if ok else 1)
