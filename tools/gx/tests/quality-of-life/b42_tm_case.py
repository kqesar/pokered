"""B4.2: TM case (video). Machines received (GiveItem, as from a gift, a mart or a
ball on the ground) go to the TM case, not the bag; the TM CASE key item comes with
the first one, once. Machines left in the bag by an older save move to the case
when the bag opens. TM CASE > USE lists the machines (TMs by number, then HMs) with
the move info box; a machine is taught from there and the list comes back; NO to
"Teach ...?" leaves no text behind; B goes back to the bag. An empty case says so.
The case bits are in the saved data."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("b42_tm_case", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
LIST, MENU = "DisplayListMenuID", "HandleMenuInput"
gx.watch(LIST, MENU, "DisplayTwoOptionMenu", "DisplayPartyMenu", "TMCaseMenu")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def need(cond, what):
    if not cond:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"FAIL {what} (caption {gx.caption!r})")


def bag():
    return [gx.r8("wBagItems", 2 * i) for i in range(gx.r8("wNumBagItems"))]


def case_list():
    p = gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8
    return [gx.mem(p + 1 + i) for i in range(gx.mem(p))]


def bottom():
    return [gx.screen_text(0, r) for r in range(12, 18)]


def on_case_list():
    return gx.hits["TMCaseMenu"] and gx.r8("wListMenuID") == C("MACHINELISTMENU")


lo, hi = gx.addr("wMainDataStart"), gx.addr("wMainDataEnd")
check("case bits in the saved data", lo <= gx.addr("wTMCaseFlags") and gx.addr("wTMCaseFlags") + 7 <= hi and gx.addr("wTMCaseFlags2") + 5 <= hi)
check("starts empty, no TM CASE", all(not gx.r8("wTMCaseFlags", i) for i in range(7)) and all(not gx.r8("wTMCaseFlags2", i) for i in range(5))
      and C("TM_CASE") not in bag(), bag())

# ---------------------------------------------------------------- receiving
gx.caption = "Receiving machines"
n0 = len(bag())
r = gx.game_give_machine("TM_DOUBLE_TEAM")
check("GiveItem TM: success (carry)", r["F"] & 0x10, r["F"])
check("TM in the case, not in the bag", gx.has_machine("TM_DOUBLE_TEAM") and C("ITEM_MACHINE") not in bag())
check("TM CASE added with the first machine", bag().count(C("TM_CASE")) == 1 and len(bag()) == n0 + 1, bag())
for item in ("HM_SURF", "TM_THUNDERBOLT", "TM_MEGA_PUNCH", "HM_CUT"):
    gx.game_give_machine(item)
check("more machines: still one TM CASE, bag unchanged", bag().count(C("TM_CASE")) == 1 and len(bag()) == n0 + 1)
check("all of them in the case", all(gx.has_machine(m) for m in ("HM_SURF", "TM_THUNDERBOLT", "TM_MEGA_PUNCH", "HM_CUT")))

# ---------------------------------------------------------------- (Lot 15d: an older save's machines are moved at the load, b15d_machines_v7)
gx.give_machine("TM_THUNDER")
gx.give_machine("HM_FLASH")
gx.start_menu("OBJET")
need(gx.until_called(LIST, None), "bag")
gx.tick(20)
gx.snap("1_bag")
gx.press("b", after=20)
gx.settle()

# ---------------------------------------------------------------- the list
gx.caption = "TM CASE: the list"
gx.open_tm_case()
need(on_case_list(), "case list")
expect = [gx.machine_number(m) for m in ("TM_MEGA_PUNCH", "TM_THUNDERBOLT", "TM_THUNDER", "TM_DOUBLE_TEAM",
                                         "HM_CUT", "HM_SURF", "HM_FLASH")]
check("TMs by number, then HMs", case_list() == expect, [hex(x) for x in case_list()])
names = [gx.screen_text(6, r, 4) for r in (4, 6, 8, 10)]
check("names CT01 CT24 CT25 CT32", names == ["CT01", "CT24", "CT25", "CT32"], names)
check("info box under the list", gx.screen_text(1, 13, 11) == "ULTIMAPOING" and "TYPE/" in gx.screen_text(1, 14),
      bottom()[1:3])
check("no quantity / price column", gx.screen_text(14, 5, 5).strip() == "", repr(gx.screen_text(14, 5, 5)))
gx.snap("2_case_list")
gx.list_select(len(expect) - 1)                    # HM05: scrolled
gx.tick(12)
check("scrolled to HM05 (FLASH)", gx.screen_text(1, 13, 5) == "FLASH", bottom()[1])
gx.snap("3_case_hm")
gx.list_select(len(expect))                        # CANCEL
gx.tick(12)
check("CANCEL: no box, no bag menu left under the list", "TYPE/" not in "".join(bottom())
      and "TOSS" not in "".join(bottom()), bottom())
gx.snap("4_case_cancel")

# ---------------------------------------------------------------- NO
gx.caption = "TM CASE: NO to teaching"
gx.list_select(3)                                  # TM32 DOUBLE TEAM
gx.tick(10)
lists = gx.hits[LIST]
gx.press("a")
need(gx.until_called("DisplayTwoOptionMenu"), "Teach ...?")
gx.until_called(MENU, None, max_frames=120)
gx.press("down", after=10)
gx.press("a")                                      # NO
need(gx.until(lambda: gx.hits[LIST] > lists, None, max_frames=600), "case list back")
gx.tick(20)
screen = "".join(gx.screen_text(0, r) for r in range(18))
check("NO: back to the list, no text left", "Teach" not in screen and "Booted" not in screen
      and gx.r8("wCurrentMenuItem") + gx.r8("wListScrollOffset") == 3, screen[-60:])
gx.snap("5_after_no")

# ---------------------------------------------------------------- teach
gx.caption = "TM CASE: teach DOUBLE TEAM to PIDGEY"
lists = gx.hits[LIST]
gx.press("a")
need(gx.until_called("DisplayTwoOptionMenu"), "Teach ...?")
gx.until_called(MENU, None, max_frames=120)
gx.press("a")                                      # YES
need(gx.until_called("DisplayPartyMenu", None), "party menu")
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(5)                                  # Pidgey
gx.press("a")
need(gx.until(lambda: gx.hits[LIST] > lists, "a", max_frames=1500), "case list after teaching")
gx.tick(30)
pidgey = [gx.r8("wPartyMon1Moves", 5 * 44 + i) for i in range(4)]
check("PIDGEY learned DOUBLE TEAM", C("DOUBLE_TEAM") in pidgey, pidgey)
check("the TM stays in the case", gx.has_machine("TM_DOUBLE_TEAM"))
check("the case list is back, cursor kept", on_case_list() and case_list() == expect
      and gx.r8("wCurrentMenuItem") + gx.r8("wListScrollOffset") == 3)
check("list box and info box drawn", gx.screen_text(4, 2, 1) == "┌" and "TYPE/" in gx.screen_text(1, 14),
      [gx.screen_text(0, 2), bottom()[2]])
gx.snap("6_after_teach")

# ---------------------------------------------------------------- back
gx.caption = "B: back to the bag"
lists = gx.hits[LIST]
gx.press("b")
need(gx.until(lambda: gx.hits[LIST] > lists, None, max_frames=600), "bag back")
gx.tick(20)
check("bag list again", gx.r8("wListMenuID") == C("ITEMLISTMENU")
      and (gx.r8("wListPointer") | gx.r8("wListPointer", 1) << 8) == gx.addr("wNumBagItems"))
gx.snap("7_bag_again")
gx.press("b", after=20)
gx.settle()

# ---------------------------------------------------------------- in battle, in the PC
gx.caption = "TM CASE in battle: not the time"
cases = gx.hits["TMCaseMenu"]
gx.w8("wIsInBattle", 1)
gx.call("ItemUseTMCase")
gx.w8("wIsInBattle", 0)
check("in battle: no case list", gx.hits["TMCaseMenu"] == cases)
gx.settle()

gx.caption = "TM CASE stored in the PC"
items = [(gx.r8("wBagItems", 2 * i), gx.r8("wBagItems", 2 * i + 1)) for i in range(gx.r8("wNumBagItems"))]
kept = [it for it in items if it[0] != C("TM_CASE")]
for i, (it, qty) in enumerate(kept + [(0xFF, 0)]):
    gx.w8("wBagItems", it, 2 * i)
    gx.w8("wBagItems", qty, 2 * i + 1)
gx.w8("wNumBagItems", len(kept))
pc_before = gx.pc_items()  # (the PC list is in SRAM since save v6)
gx.set_pc_items(pc_before + [(C("TM_CASE"), 1)])
gx.game_give_machine("TM_REFLECT")
gx.start_menu("OBJET")
need(gx.until_called(LIST, None), "bag")
gx.tick(10)
check("no second TM CASE while one is in the PC", C("TM_CASE") not in bag() and gx.has_machine("TM_REFLECT"), bag())
gx.press("b", after=20)
gx.settle()
for i, (it, qty) in enumerate(items + [(0xFF, 0)]):     # back in the bag
    gx.w8("wBagItems", it, 2 * i)
    gx.w8("wBagItems", qty, 2 * i + 1)
gx.w8("wNumBagItems", len(items))
gx.set_pc_items(pc_before)

# ---------------------------------------------------------------- empty
gx.caption = "Empty TM CASE"
for i in range(7):
    gx.w8("wTMCaseFlags", 0, i)
for i in range(5):
    gx.w8("wTMCaseFlags2", 0, i)
gx.start_menu("OBJET")
need(gx.until_called(LIST, None), "bag")
gx.tick(10)
gx.list_select(gx.bag_index("TM_CASE"))
gx.press("a")
need(gx.until_called(MENU, None), "USE / TOSS")
gx.press("a")
need(gx.until(lambda: "vide" in gx.screen_text(1, 16, 18), None, max_frames=300), "empty text")
gx.tick(10)
check("empty case: text", gx.screen_text(1, 14, 18).rstrip() == "La BOITE CT" and gx.screen_text(1, 16, 9) == "est vide.",
      bottom()[2:5])
gx.snap("8_empty")
gx.press("a", after=30)
gx.press("b", after=20)
gx.settle()

# ---------------------------------------------------------------- a full bag when the first machine comes
gx.caption = "Full bag: the case comes later"
clear = lambda: [gx.w8("wTMCaseFlags", 0, i) for i in range(7)] + [gx.w8("wTMCaseFlags2", 0, i) for i in range(5)]
clear()
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF, 0)
for k in range(C("BAG_ITEM_CAPACITY")):
    gx.give_item("POTION" if k % 2 else "ANTIDOTE", 1 + k)  # (two stacks of each, then more: 20 distinct slots)
gx.w8("wNumBagItems", C("BAG_ITEM_CAPACITY"))
gx.w8("wBagItems", 0xFF, 2 * C("BAG_ITEM_CAPACITY"))
r = gx.game_give_machine("TM_THUNDER")
check("a full bag: the machine is owned, the call succeeds, no TM CASE yet", r["F"] & 0x10 and gx.has_machine("TM_THUNDER") and gx.bag_index("TM_CASE") is None, bag())
gx.w8("wNumBagItems", C("BAG_ITEM_CAPACITY") - 1)      # a slot is free again
gx.w8("wBagItems", 0xFF, 2 * (C("BAG_ITEM_CAPACITY") - 1))
gx.start_menu("OBJET")
need(gx.until_called(LIST, None), "bag")
gx.tick(20)
check("the bag opened with a free slot: the TM CASE is there (once)", bag().count(C("TM_CASE")) == 1, bag())
gx.press("b", after=20)
gx.settle()

gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
