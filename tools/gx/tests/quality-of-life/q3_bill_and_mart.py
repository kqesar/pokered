"""Phase 3, second part (video): Bill links his PC to the START menu (PC) after
the S.S. Ticket, once, without giving an item; the Celadon TM clerk sells one copy
of a TM, none if the player has it."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("q3_bill_and_mart", video=True)
gx.boot_debug()
gx.encounters = False
gx.watch("DisplayListMenuID", "HandleMenuInput", "DisplayTwoOptionMenu", "DisplayChooseQuantityMenu")
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def bag_qty(item):
    n = gx.r8("wNumBagItems")
    return sum(gx.r8("wBagItems", 2 * i + 1) for i in range(n) if gx.r8("wBagItems", 2 * i) == C(item))


def talk(cell, face):
    gx.walk_to(*cell)
    gx.press(face)
    gx.press("a", after=20)


# ---------------------------------------------------------------- Bill
gx.caption = "Bill: S.S. Ticket, then PC"
gx.set_event("EVENT_GOT_SS_TICKET", True)
gx.set_event("EVENT_GOT_BOX_LINK", False)
for toggle, show in (("TOGGLE_BILL_POKEMON", False), ("TOGGLE_BILL_1", True)):
    gx.w8("wToggleableObjectIndex", C(toggle))
    gx.call("ShowObject" if show else "HideObject")
x, y = gx.warp_door(0, "BILLS_HOUSE", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
bag0 = gx.r8("wNumBagItems")
prompts = gx.hits["WaitForTextScrollButtonPress"]
talk((4, 5), "up")                         # Bill stands at (4, 4)
gx.settle()
first = gx.hits["WaitForTextScrollButtonPress"] - prompts
gx.snap("01_bill")
check("Bill linked the PC", gx.event("EVENT_GOT_BOX_LINK") and gx.r8("wNumBagItems") == bag0,
      f"bag entries {bag0} -> {gx.r8('wNumBagItems')}")
gx.press("start")
assert gx.until_called("HandleMenuInput", None)
gx.tick(6)
check("PC in the START menu", "PC" in gx.start_menu_entries(), gx.start_menu_entries())
gx.press("b", after=20)
gx.settle()
prompts = gx.hits["WaitForTextScrollButtonPress"]
talk((4, 5), "up")
gx.settle()
second = gx.hits["WaitForTextScrollButtonPress"] - prompts
check("PC text only the first time", second < first, f"text waits {first} then {second}")

# ---------------------------------------------------------------- Celadon TM clerk
gx.caption = "Celadon 2F: one TM copy"
gx.w8("wPlayerMoney", 0x05)                # ¥50000
gx.w8("wPlayerMoney", 0x00, 1)
gx.w8("wPlayerMoney", 0x00, 2)
gx.give_machine("TM_DOUBLE_TEAM")
gx.fly_to("CELADON_CITY")
gx.walk_to(8, 13)                          # Dept. Store
gx.wait_ready(extra=30)
gx.walk_to(12, 1)                          # stairs to 2F (1F warp 5)
gx.wait_ready(extra=30)
print("map", gx.cur_map(), gx.pos())
talk((6, 4), "up")                         # TM clerk (6, 3)
gx.until_called("HandleMenuInput", max_frames=600)  # BUY / SELL / QUIT
gx.press("a")                              # BUY
gx.until_called("DisplayListMenuID")
gx.list_select(0)                          # TM_DOUBLE_TEAM: already owned
gx.press("a")
gx.tick(60)
gx.snap("02_already_have")
quantity = gx.hits["DisplayChooseQuantityMenu"]
gx.until_called("DisplayListMenuID")
check("no second copy of an owned TM", gx.hits["DisplayChooseQuantityMenu"] == quantity)
gx.list_select(1)                          # TM_REFLECT
gx.press("a")
gx.until_called("DisplayChooseQuantityMenu", None)
gx.tick(20)
gx.press("up", after=10)                   # try x2
gx.snap("03_quantity_max_1")
gx.press("a")
gx.until_called("DisplayTwoOptionMenu")
gx.until_called("HandleMenuInput", None, max_frames=120)
gx.press("a")                              # yes
gx.until_called("DisplayListMenuID")
money = "".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3))
check("bought one TM REFLECT at x2 price, in the TM case", gx.has_machine("TM_REFLECT")
      and bag_qty("TM_REFLECT") == 0 and money == "048000",
      f"in case {gx.has_machine('TM_REFLECT')}, in bag {bag_qty('TM_REFLECT')}, money {money}")
gx.press("b")
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
