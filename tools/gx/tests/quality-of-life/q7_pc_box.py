"""7b + B4.1: PC in the START menu (video). The entry appears once Bill linked his
PC, the menu box then takes the full screen height, the cursor wraps over 8 entries,
PC opens the Pokémon Center PC menu over the map (Pokémon in BILL's PC, items in the
player's PC), LOG OFF comes back to the START menu, the entries after it still open
the right screen (with and without the POKéDEX), and Cable Club rooms hide it."""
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


name = open_start()[3]                     # player's name, 4th entry without PC
close_start()
base = ["POKéDEX", "POKéMON", "OBJET", name, "SAUVER", "OPTION", "RETOUR"]
full = ["POKéDEX", "POKéMON", "PC", "OBJET", name, "SAUVER", "OPTION", "RETOUR"]

gx.caption = "START menu before Bill"
gx.set_event("EVENT_GOT_BOX_LINK", False)
entries = open_start()
gx.last_row = 15
check("no PC before Bill", entries == base, entries)
check("box of 7 entries", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("1_menu_before")
close_start()

gx.caption = "START menu with PC"
gx.set_event("EVENT_GOT_BOX_LINK", True)
entries = open_start()
gx.last_row = 17
check("PC under POKéMON", entries == full, entries)
check("box takes the full height", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("2_menu_full")
gx.menu_select(0)
gx.press("up", after=10)
check("up from POKéDEX wraps to EXIT", gx.r8("wCurrentMenuItem") == 7, gx.r8("wCurrentMenuItem"))
gx.press("down", after=10)
check("down from EXIT wraps to POKéDEX", gx.r8("wCurrentMenuItem") == 0, gx.r8("wCurrentMenuItem"))

gx.caption = "PC: the PC menu over the map"
gx.menu_select(2)
gx.press("a")
assert gx.until_called(MENU, None, max_frames=900), "no PC menu"
gx.tick(20)
pc_menu = [gx.screen_text(2, r, 13).replace("│", "").rstrip() for r in (2, 4, 6, 8, 10)]
pc_menu = pc_menu[:pc_menu.index("DECONNEXION") + 1] if "DECONNEXION" in pc_menu else pc_menu
check("the Pokémon Center PC menu (as in a Pokémon Center)",
      pc_menu[0] in ("PC DE LEO", "PC DE ???") and pc_menu[1] == f"PC DE {name}" and pc_menu[-1] == "DECONNEXION", pc_menu)
screen = [gx.screen_text(0, r) for r in range(18)]
check("START menu not behind the PC", not any(e in row for row in screen for e in ("OPTION", "RETOUR")),
      [row for row in screen if "OPTION" in row or "RETOUR" in row])
gx.snap("3_pc_over_map")

gx.caption = "PC: BILL's PC, deposit"
pcs = gx.hits["BillsPC_"]
gx.menu_select(0)
gx.press("a")
assert gx.until_called(MENU, max_frames=900), "no BILL's PC menu"   # (A through "Accessed BILL's PC.")
gx.tick(20)
check("BILL's PC opened", gx.hits["BillsPC_"] == pcs + 1 and gx.screen_text(2, 2, 7) == "RETIRER", gx.screen_text(0, 2))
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
gx.press("b")                              # SEE YA! -> the PC menu again
assert gx.until_called(MENU, None, max_frames=900)
gx.tick(20)

gx.caption = "PC: my PC, deposit an item"
items0, bag0 = len(gx.pc_items()), gx.r8("wNumBagItems")  # (the PC list is in SRAM since save v6)
gx.menu_select(1)                          # <player>'s PC
gx.press("a")
assert gx.until_called(MENU, max_frames=900), "no item PC menu"
gx.tick(20)
check("item storage menu", gx.screen_text(2, 2, 13) == "RETIRER OBJET", gx.screen_text(0, 2))
gx.menu_select(1)                          # DEPOSIT ITEM
gx.press("a")
assert gx.until_called("DisplayListMenuID", max_frames=900)
gx.list_select(0)                          # first item of the bag
gx.press("a")
gx.a_until(lambda: len(gx.pc_items()) == items0 + 1, 10, gap=30)
check("an item stored from anywhere", len(gx.pc_items()) == items0 + 1, f"PC items {items0} -> {len(gx.pc_items())}")
gx.snap("4_item_stored")
for _ in range(6):                         # out of the lists, back to the PC menu
    gx.tick(60)
    if [gx.screen_text(2, r, 13).replace("│", "").rstrip() for r in (2, 4)] == pc_menu[:2] \
            and gx.r8("wMaxMenuItem") == len(pc_menu) - 1:
        break
    gx.press("b", after=20)
gx.tick(30)
gx.menu_select(len(pc_menu) - 1)           # LOG OFF
gx.press("a")
assert gx.until_called(MENU, None, max_frames=900), "START menu not back"
gx.tick(20)
entries = gx.start_menu_entries()
check("LOG OFF: back to the START menu", entries == full, entries)
check("cursor still on PC", gx.r8("wCurrentMenuItem") == 2, gx.r8("wCurrentMenuItem"))
check("box intact after the PC", box_corners() == ["┌", "┐", "└", "┘"], box_corners())
gx.snap("5_back_to_start")

gx.caption = "ITEM after PC"
gx.menu_select(3)
lists = gx.hits["DisplayListMenuID"]
gx.press("a")
check("ITEM opens the bag", gx.until(lambda: gx.hits["DisplayListMenuID"] > lists, None, max_frames=600))
gx.tick(20)
gx.snap("6_bag")
gx.press("b", after=20)
close_start()

gx.caption = "No POKéDEX: PC 2nd"
gx.set_event("EVENT_GOT_POKEDEX", False)
entries = open_start()
check("menu without POKéDEX", entries == full[1:], entries)
gx.menu_select(1)
gx.press("a")
assert gx.until_called(MENU, None, max_frames=900)
gx.tick(20)
check("2nd entry opens the PC", gx.screen_text(2, 2, 12).rstrip() in ("PC DE LEO", "PC DE ???"), gx.screen_text(0, 2))
gx.press("b")                              # B on the PC menu logs off
assert gx.until_called(MENU, None, max_frames=900)
gx.tick(10)
gx.menu_select(2)
lists = gx.hits["DisplayListMenuID"]
gx.press("a")
check("3rd entry opens the bag", gx.until(lambda: gx.hits["DisplayListMenuID"] > lists, None, max_frames=600))
gx.press("b", after=20)
close_start()
gx.set_event("EVENT_GOT_POKEDEX", True)

gx.caption = "Cable Club: no PC"
gx.set_bit("wStatusFlags4", C("BIT_LINK_CONNECTED"), True)
entries = open_start()
check("hidden while link connected", entries == ["POKéDEX", "POKéMON", "OBJET", name, "QUITTER", "OPTION", "RETOUR"], entries)
gx.snap("7_cable_club")
close_start()
gx.set_bit("wStatusFlags4", C("BIT_LINK_CONNECTED"), False)

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
