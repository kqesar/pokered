"""B5.6: Down + Select + B on the title screen sets the clock of the saved game again,
without a password (release ROM). With a save: the clock-set screens come (Saturday
23:15 is answered), the new offset is written to the save, CONTINUE then does not ask
again and plays with the new time. Without a save, or with other buttons, nothing happens.
The combo must not disturb Up + Select + B (the save erasing dialogue)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO

FIXTURE = REPO / "tools/gx/tests/save-compat/fixtures/b54ff977.sav"  # a save from before Batch 5
MENU = "HandleMenuInput"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def boot_holding(gx, buttons, frames=3500):
    """Hold the buttons from the start of the boot until the title screen's end (the
    code reads them when the title screen is interrupted: Up / Down + Select + B held end
    it at once, any other combination needs START), release at the main menu / dialogue."""
    for b in buttons:
        gx.pb.button_press(b)
    ok = gx.until(lambda: gx.hits["ResetClockCombo"] or gx.hits["DoClearSaveDialogue"] or gx.hits["DisplayTitleScreen"], None, frames)
    if ok and not (gx.hits["ResetClockCombo"] or gx.hits["DoClearSaveDialogue"]):
        # the title screen waits for START (the keys stay held): press it until it ends
        for _ in range(60):
            gx.press("start", hold=4, after=36)
            if gx.hits["ResetClockCombo"] or gx.hits["DoClearSaveDialogue"] or gx.hits[MENU]:
                break
        ok = bool(gx.hits["ResetClockCombo"] or gx.hits["DoClearSaveDialogue"] or gx.hits[MENU])
    for b in buttons:
        gx.pb.button_release(b)
    return ok


# ---- with a save, the clock set once (the question of the old save)
gx = GX("b56_title_reset", debug=False, sav=FIXTURE)
gx.watch(MENU, "InitClock", "ResetClockCombo", "DoClearSaveDialogue", "OverworldLoop", "ClockSetAndSave", "DisplayTitleScreen")
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000)
gx.press("a")
gx.tick(60)
# polish: the CONTINUE info box is one column wider (3-19): "POKéDEX 193/193" keeps its space
info = [gx.screen_text(0, r, 20) for r in range(7, 17)]
check("CONTINUE info box: labels on column 4, a space before the Pokédex counts",
      [gx.screen_text(4, r, 6) for r in (9, 11, 13, 15)] == ["JOUEUR", "BADGES", "POKéDE", "TEMPS "]
      and gx.screen_text(4, 13, 8) == "POKéDEX " and gx.screen_text(15, 13, 1) == "/"
      and gx.screen_text(3, 7, 1) == "┌" and gx.screen_text(19, 7, 1) == "┐" and gx.screen_text(3, 16, 1) == "└", info)
gx.snap("continue_info")
gx.press("a")
assert gx.until_called("InitClock", max_frames=1500)
gx.set_rtc(10, 8, 0, 0)
assert gx.clock_ui(hour=9, minute=0, weekday=1)               # Monday 09:00
assert gx.until_called("OverworldLoop", max_frames=3000)
gx.settle()
first = [gx.r8(n) for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond")]
check("first answer: Monday 09:00", gx.clock()[0] == 1 and gx.clock()[1] == 9, gx.clock())
gx.reboot()

# ---- the combo
gx.hits["InitClock"] = 0
gx.hits["ResetClockCombo"] = 0
gx.hits[MENU] = 0
gx.hits["DoClearSaveDialogue"] = 0
assert boot_holding(gx, ["down", "select", "b"]), "the title screen did not end"
check("Down + Select + B: the reset is called", gx.hits["ResetClockCombo"] == 1 and gx.hits["DoClearSaveDialogue"] == 0)
assert gx.until_called("InitClock", None, max_frames=1500), "no clock question"
gx.tick(40)
gx.snap("01_title_reset")
check("the question comes before the main menu", gx.hits[MENU] == 0)
check("the old clock is not touched until the answer", gx.r8("wRTCFlags") == 1, gx.r8("wRTCFlags"))
gx.set_rtc(40, 17, 0, 0)
assert gx.clock_ui(hour=23, minute=15, weekday=6), "clock not set"    # Saturday 23:15
second = [gx.r8(n) for n in ("wStartDay", "wStartHour", "wStartMinute", "wStartSecond")]
check("a new start offset", second != first, (first, second))
# the screens end on the main menu, with the save intact
assert gx.until_called(MENU, "a", max_frames=2500), "no main menu after the reset"
gx.tick(30)
check("then the main menu (CONTINUE)", gx.screen_text(2, 2, 8).rstrip() == "CONTINUE", gx.screen_text(2, 2, 8))
check("checksum still good", gx.r8("wSaveFileStatus") == 2, gx.r8("wSaveFileStatus"))
gx.press("a")
gx.tick(60)
gx.press("a")
assert gx.until_called("OverworldLoop", max_frames=3000), "no game"
gx.settle()
gx.tick(5)
c = gx.clock()
check("CONTINUE plays with the new time: Saturday 23:1x", c[0] == 6 and c[1] == 23 and 15 <= c[2] <= 20, c)
check("night", c[4] == gx.const("NITE_F"), c[4])
check("and the question was not asked again", gx.hits["InitClock"] == 1, gx.hits["InitClock"])

# ---- the new answer is in the file, not only in RAM
gx.reboot()
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000)
gx.press("a")
gx.tick(60)
gx.press("a")
assert gx.until_called("OverworldLoop", max_frames=3000)
gx.settle()
check("after a power cycle: still Saturday, no question", gx.clock()[0] == 6 and gx.hits["InitClock"] == 0, gx.clock())
gx.close()

# ---- no save: nothing happens, the main menu offers NEW GAME
gx = GX("b56_title_reset_nosave", debug=False)
gx.watch(MENU, "InitClock", "ResetClockCombo", "DoClearSaveDialogue", "DisplayTitleScreen")
assert boot_holding(gx, ["down", "select", "b"]), "the title screen did not end"
check("no save: the combo is called, no question", gx.hits["ResetClockCombo"] == 1 and gx.hits["InitClock"] == 0)
assert gx.until_called(MENU, None, max_frames=1500), "no main menu"
gx.tick(30)
check("no save: the main menu has NOUVEAU JEU first", gx.screen_text(2, 2, 11) == "NOUVEAU JEU", gx.screen_text(2, 2, 11))
gx.close()

# ---- other combinations do not trigger it
for buttons in (["down", "select"], ["down", "b"], ["select", "b"]):
    gx = GX("b56_title_reset_other", debug=False, sav=FIXTURE)
    gx.watch(MENU, "InitClock", "ResetClockCombo", "DoClearSaveDialogue", "DisplayTitleScreen")
    assert boot_holding(gx, buttons), "the title screen did not end"
    check(f"{'+'.join(buttons)}: the question is not asked", gx.hits["InitClock"] == 0 and gx.hits["DoClearSaveDialogue"] == 0
          and gx.hits["ResetClockCombo"] == 0, dict(gx.hits))
    gx.close()

# ---- Up + Select + B is still the erase dialogue
gx = GX("b56_title_clear_save", debug=False, sav=FIXTURE)
gx.watch(MENU, "InitClock", "ResetClockCombo", "DoClearSaveDialogue", "DisplayTitleScreen")
assert boot_holding(gx, ["up", "select", "b"]), "the title screen did not end"
check("Up + Select + B: the erase dialogue, not the clock", gx.hits["DoClearSaveDialogue"] == 1 and gx.hits["ResetClockCombo"] == 0)
gx.close()
sys.exit(0 if ok else 1)
