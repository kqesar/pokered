"""17b: the second GX guide, in Viridian City's Pokémon Center (video): same topic
menu as in Celadon, reachable from the start of the game; CANCEL closes it."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

gx = GX("t17b_viridian_guide", video=True)
gx.boot_debug()
gx.encounters = False
MENU = "HandleMenuInput"
gx.watch(MENU, "GXGuide")
ok = True
TOPICS = ["ITEMS", "BATTLE", "OPTIONS", "STATUS", "EXTRAS", "LEAGUE", "CANCEL"]


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx.fly_to("VIRIDIAN_CITY")
x, y = gx.warp_door(0, "VIRIDIAN_POKECENTER", 1)
gx.walk_to(x, y)
gx.wait_ready(extra=30)
gx.walk_to(7, 5)                                   # the guide stands at (7, 4)
gx.press("up")
gx.caption = "Viridian Pokemon Center: GX guide"
guides = gx.hits["GXGuide"]
gx.press("a", after=20)
assert gx.until_called(MENU), "no topic menu"
gx.tick(20)
menu = [gx.screen_text(12, row, 7).rstrip() for row in range(1, 8)]
check("same guide as Celadon", gx.hits["GXGuide"] == guides + 1 and menu == TOPICS, menu)
gx.snap("menu")
gx.menu_select(len(TOPICS) - 1)
gx.press("a", after=30)
gx.settle()
check("CANCEL: back in the overworld", gx.ready())
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
