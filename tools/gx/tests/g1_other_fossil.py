"""G1: after the League, the Cinnabar Lab scientist gives the fossil not picked in
Mt. Moon (Dome picked here -> Helix given), once."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from harness import GX

gx = GX("g1_other_fossil", video=True)
gx.boot_debug()
gx.set_event("EVENT_BEAT_ELITE_FOUR", True)
gx.set_event("EVENT_GOT_DOME_FOSSIL", True)
gx.set_event("EVENT_GOT_HELIX_FOSSIL", False)
gx.set_event("EVENT_GOT_OTHER_FOSSIL", False)
YESNO = "DisplayTwoOptionMenu"
HELIX = gx.const("HELIX_FOSSIL")


def bag():
    n = gx.r8("wNumBagItems")
    return [(gx.r8("wBagItems", 2 * i), gx.r8("wBagItems", 2 * i + 1)) for i in range(n)]


def helix_count():
    return sum(q for item, q in bag() if item == HELIX)


gx.fly_to("CINNABAR_ISLAND")
gx.walk_to(6, 9)                 # lab door
gx.wait_ready(extra=30)
gx.walk_to(16, 4)                # fossil room door
gx.wait_ready(extra=30)
print("map", gx.cur_map(), gx.pos(), "helix before:", helix_count())


def talk_scientist():
    # the scientist walks left/right on row 2: stand below his column
    for _ in range(10):
        x = gx.r8("wSpriteStateData2", 1 * 16 + 5) - 4
        gx.walk_to(x, 3)
        gx.press("up")
        gx.press("a", after=30)
        if gx.r8("wFontLoaded") & 1:
            return True
    return False


gx.caption = "Post-game: the other fossil"
assert talk_scientist()
gx.tick(60); gx.snap("01_scientist")
gx.settle()
print("helix after 1st talk:", helix_count(), "event:", gx.event("EVENT_GOT_OTHER_FOSSIL"))
gx.snap("02_received")
gx.caption = "Second talk: normal text"
assert talk_scientist()
gx.tick(90); gx.snap("03_second_talk")
gx.settle()
print("helix after 2nd talk:", helix_count())
gx.hold_still(1)
gx.close()
print("video:", gx.video_path)
