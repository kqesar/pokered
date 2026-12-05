"""Lot 14v, menu family: loadmenu / verticalmenu / closewindow on the real converted maps (docs/script-vm.md "Lot 14v").

Goldenrod Dept. Store 6F: the vending machine (a vertical menu with prices over a text box: B leaves, an item costs money and gives
the item, the menu comes back)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b14v_menus")
gx = s.gx
check = s.check

s.warp("GOLDENROD_DEPT_STORE_6F", arrive=(9, 3))
# The Lass of the floor walks left and right on the vending machines' row: where she stands when A is pressed depends on the random
# draws (the sub-frame phase of the run): she may stand on the cell the test walks to (9, 2). Park her (picture id 0: the slot is skipped, as
# b122_render does): the machine is a bg event.
gx.w8("wNumSprites", 0)
for n in range(1, 16):
    gx.set_mem(gx.addr("wSpriteStateData1") + n * 16, 0)
s.set_money(1000)
before = s.bag("SODA_POP")
s.talk(9, 2, "up")
for _ in range(12):
    if s.on_screen("350"):
        break
    gx.press("a", hold=3, after=30)
check("the vending machine opens its menu: the prices are on screen", s.on_screen("200") and s.on_screen("300") and s.on_screen("350"), s.screen())
s.snap("vending_menu")
s.press("down")
s.press("a")
gx.tick(120)
check("choosing the second drink: the money went down by 300", s.money() == 700, s.money())
check("and the item is in the bag", s.bag("SODA_POP") == before + 1, (before, s.bag("SODA_POP")))
for _ in range(10):
    if s.on_screen("350") and s.active():
        break
    gx.press("a", hold=3, after=20)
check("the menu comes back after the drink", s.on_screen("350"), s.screen())
s.press("b")
gx.tick(60)
s.finish()
check("B leaves: the script is over and the money is as it was", not s.active() and s.money() == 700, s.money())
check("the screen was restored: no menu left", not s.on_screen("350"), s.screen())


# ------------------------------------------------------------------ Violet, Earl's Pokemon Academy: the blackboard's grid menu (_2dmenu)
s.warp("EARLS_POKEMON_ACADEMY", arrive=(3, 2))
s.stand(3, 1, "up")
s.press("a")
for _ in range(12):
    if s.on_screen("PSN") or not s.active():
        break
    gx.press("a", hold=3, after=24)
gx.tick(30)
check("the grid menu is on screen: three rows of two", s.on_screen("PSN") and s.on_screen("PAR") and s.on_screen("SOM") and s.on_screen("BRU")
      and s.on_screen("GEL") and s.on_screen("RET"), s.screen(range(0, 10)))
rows = [gx.screen_text(0, r, 20) for r in range(0, 10)]
check("the cursor is on the first item (PSN)", any("\u25b6PSN" in r for r in rows), rows)
s.snap("academy_grid")
s.press("right")
s.press("down")
rows = [gx.screen_text(0, r, 20) for r in range(0, 10)]
check("right then down: the cursor is on BRU (row 2, column 2)", any("\u25b6BRU" in r for r in rows), rows)
s.press("a")  # BRU = the fourth item: the Burn text, then the menu again
gx.tick(90)
check("A on BRU: the burn text is on screen and the grid is gone", s.active() and not s.on_screen("PAR"), s.screen(range(0, 18)))
for _ in range(10):  # the text's waitbutton, then the grid comes back
    if s.on_screen("PAR"):
        break
    gx.press("a", hold=3, after=24)
check("the grid menu comes back (the script loops)", s.on_screen("PAR"), s.screen(range(0, 10)))
s.press("b")  # B in the menu answers 0: the script closes
gx.tick(60)
s.finish()
check("B on the grid ends the script", not s.active())

s.done()
