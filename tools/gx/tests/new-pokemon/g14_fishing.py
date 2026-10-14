"""G14: fishing tables. Good Rod (4 species now) in Pallet Town, Super Rod in
Cerulean Cave (GX water evolutions)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from collections import Counter
from harness import GX

ATTEMPTS = int(sys.argv[1]) if len(sys.argv) > 1 else 10
gx = GX("g14_fishing", video=True)
gx.boot_debug()
gx.encounters = False
good = gx.give_item("GOOD_ROD")
sup = gx.give_item("SUPER_ROD")
LIST, MENU, BATTLE, ROD = "DisplayListMenuID", "HandleMenuInput", "DisplayBattleMenu", "RodResponse"
gx.watch(LIST, MENU, BATTLE, ROD)


def check(ok, what):
    if not ok:
        gx.snap("fail")
        gx.close()
        raise SystemExit(f"{what} (caption {gx.caption!r}, hits {gx.hits})")


def fish(bag_index):
    """Use the rod; returns the species fished or None (no bite)."""
    gx.settle(stable=20)
    gx.press("start")
    check(gx.until_called(MENU, None), "no start menu")
    gx.menu_select(2)                         # ITEM
    gx.press("a")
    check(gx.until_called(LIST, None), "no bag")
    gx.list_select(bag_index)
    gx.press("a")
    check(gx.until_called(MENU, None), "no USE/TOSS")
    gx.press("a")
    check(gx.until_called(ROD, None), "rod not used")
    # wRodResponse: 1 = bite ("Oh! A bite!" then a battle), 0 = no bite
    gx.tick(4)
    if gx.r8("wRodResponse") != 1:
        gx.tick(60)
        gx.settle()
        return None
    check(gx.until(lambda: gx.in_battle() and gx.r8("wEnemyMonSpecies")), "no battle after a bite")
    species = gx.species.get(gx.r8("wEnemyMonSpecies"))
    level = gx.r8("wEnemyMonLevel")
    gx.battle_menu()
    gx.snap(f"bite_{species.lower()}")
    check(gx.run_away(), "could not run")
    return f"{species} {level}"


def session(label, bag_index):
    seen = Counter()
    for i in range(ATTEMPTS):
        gx.caption = f"{label} #{i + 1}"
        seen[fish(bag_index)] += 1
    return seen


x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
print("Good Rod, Pallet Town:", dict(session("GOOD ROD", good)))

gx.walk_to(5, 6)
dx, dy = gx.warp_door(0, "CERULEAN_CAVE_1F", 1)
gx.walk_to(dx, dy)
gx.wait_ready(extra=60)
x, y, face = gx.find_water_spot()
gx.walk_to(x, y)
gx.press(face)
print("Super Rod, Cerulean Cave:", dict(session("SUPER ROD", sup)))
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
