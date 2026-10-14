"""7b: PC BOX in the START menu (video). The entry appears once Bill linked his PC,
the menu box then takes the full screen height, the cursor wraps over 8 entries,
PC BOX opens Bill's PC over the map and comes back to the START menu, the entries
after it still open the right screen (with and without the POKéDEX), and Cable Club
rooms hide it."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("q7_pc_box", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "BillsPC_", "DisplayListMenuID", "LoadCurrentMapView")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def open_start():
    gx.settle(stable=10)
    gx.press("start")
    assert gx.until_called(MENU, None), "no START menu"
    gx.tick(6)
    return gx.start_menu_entries()


def close_start():
    gx.press("b", after=20)
    gx.settle()


def box_corners():
    return [gx.screen_text(c, r, 1) for c, r in ((10, 0), (19, 0), (10, gx.last_row), (19, gx.last_row))]


name = open_start()[3]                     # player's name, 4th entry without PC BOX
close_start()
base = ["POKéDEX", "POKéMON", "ITEM", name, "SAVE", "OPTION", "EXIT"]
full = ["POKéDEX", "POKéMON", "PC BOX", "ITEM", name, "SAVE", "OPTION", "EXIT"]

gx.caption = "START menu before Bill"
gx.set_event("EVENT_GOT_BOX_LINK", False)
entries = open_start()
gx.last_row = 15
check("no PC BOX before Bill", entries == base, entries)
check("box of 7 entries", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("1_menu_before")
close_start()

gx.caption = "START menu with PC BOX"
gx.set_event("EVENT_GOT_BOX_LINK", True)
entries = open_start()
gx.last_row = 17
check("PC BOX under POKéMON", entries == full, entries)
check("box takes the full height", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("2_menu_full")
gx.menu_select(0)
gx.press("up", after=10)
check("up from POKéDEX wraps to EXIT", gx.r8("wCurrentMenuItem") == 7, gx.r8("wCurrentMenuItem"))
gx.press("down", after=10)
check("down from EXIT wraps to POKéDEX", gx.r8("wCurrentMenuItem") == 0, gx.r8("wCurrentMenuItem"))

gx.caption = "PC BOX: Bill's PC over the map"
gx.menu_select(2)
pcs = gx.hits["BillsPC_"]
gx.press("a")
assert gx.until_called(MENU, None, max_frames=900), "no PC menu"
gx.tick(20)
screen = [gx.screen_text(0, r) for r in range(18)]
check("Bill's PC opened", gx.hits["BillsPC_"] == pcs + 1 and screen[2][2:10] == "WITHDRAW", screen[2])
check("START menu not behind the PC", not any(e in row for row in screen for e in ("OPTION", "EXIT", "PC BOX")),
      [row for row in screen if "OPTION" in row or "EXIT" in row])
gx.snap("3_pc_over_map")

gx.caption = "PC BOX: deposit, then back"
box0, party0 = gx.r8("wBoxCount"), gx.r8("wPartyCount")
gx.menu_select(1)                          # DEPOSIT
gx.press("a")
assert gx.until_called("DisplayListMenuID")
gx.list_select(1)
gx.press("a")
assert gx.until_called(MENU, None)         # DEPOSIT / STATS / CANCEL
gx.press("a")
assert gx.until_called("DisplayListMenuID")
gx.press("b")
assert gx.until_called(MENU, None, max_frames=900)
check("deposited", gx.r8("wBoxCount") == box0 + 1 and gx.r8("wPartyCount") == party0 - 1,
      f"box {box0} -> {gx.r8('wBoxCount')}")
gx.press("b")                              # SEE YA!
assert gx.until_called(MENU, None, max_frames=900), "START menu not back"
gx.tick(20)
entries = gx.start_menu_entries()
check("back to the START menu", entries == full, entries)
check("cursor still on PC BOX", gx.r8("wCurrentMenuItem") == 2, gx.r8("wCurrentMenuItem"))
check("box intact after the PC", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("4_back_to_start")

gx.caption = "ITEM after PC BOX"
gx.menu_select(3)
lists = gx.hits["DisplayListMenuID"]
gx.press("a")
check("ITEM opens the bag", gx.until(lambda: gx.hits["DisplayListMenuID"] > lists, None, max_frames=600))
gx.tick(20)
gx.snap("5_bag")
gx.press("b", after=20)
close_start()

gx.caption = "No POKéDEX: PC BOX 2nd"
gx.set_event("EVENT_GOT_POKEDEX", False)
entries = open_start()
check("menu without POKéDEX", entries == full[1:], entries)
gx.menu_select(1)
pcs = gx.hits["BillsPC_"]
gx.press("a")
assert gx.until_called(MENU, None, max_frames=900)
check("2nd entry opens the PC", gx.hits["BillsPC_"] == pcs + 1)
gx.press("b")
assert gx.until_called(MENU, None, max_frames=900)
gx.tick(10)
gx.menu_select(2)
lists = gx.hits["DisplayListMenuID"]
gx.press("a")
check("3rd entry opens the bag", gx.until(lambda: gx.hits["DisplayListMenuID"] > lists, None, max_frames=600))
gx.press("b", after=20)
close_start()
gx.set_event("EVENT_GOT_POKEDEX", True)

gx.caption = "Cable Club: no PC BOX"
gx.set_bit("wStatusFlags4", C("BIT_LINK_CONNECTED"), True)
entries = open_start()
check("hidden while link connected", entries == ["POKéDEX", "POKéMON", "ITEM", name, "RESET", "OPTION", "EXIT"], entries)
gx.snap("6_cable_club")
close_start()
gx.set_bit("wStatusFlags4", C("BIT_LINK_CONNECTED"), False)

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
