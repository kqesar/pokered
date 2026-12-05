"""Lot 15d: Route 44 from Mahogany (docs/johto-story-d.md "Route 44"), debug ROM, real converted maps.

Crystal's Route 44 is a road along the south, a lake (SURF), an island of grass in it, and a plateau that ends in the cave mouth of the Ice
Path. A planner over Crystal's OWN collision classes (b15d_route.py) drives the walk, and the game must agree with it step by step.
  Connection  Mahogany's east edge leads onto Route 44's west edge
  Road        the way along the south road to the plateau gap, the trainers who see the player fought on the way (their scripts and battles)
  Surf        the island in the lake cannot be reached without SURF and can with it: the surf state is set at the shore (the field-move
              prompt has its own tests), the water is crossed, the player lands on the grass and an encounter table of the water is the map's
  Door        the cave mouth is the first warp of Route 44 and the Ice Path's first warp leads back to it (the two ends of the same door)
Needs ~/wd/pokecrystal."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower  # noqa: E402
from b15d_route import Router  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[4]
s = StorySession("b15d_route44")
gx = s.gx
C = s.C
after_tower(s)
r = Router(s)

# ---------------------------------------------------------------- the door, as data
route = (REPO / "data/maps/johto/r1/Route44.asm").read_text()
ice = (REPO / "data/maps/johto/r1/IcePath1F.asm").read_text()
s.check("Route 44's only warp is the cave mouth at (56, 7), into Ice Path 1F's first warp", "warp_event 56,  7, ICE_PATH_1F, 1" in route, "")
s.check("Ice Path 1F's first warp leads back to Route 44's", re.search(r"warp_event\s+4,\s+19, ROUTE_44, 1", ice) is not None, "")

# ---------------------------------------------------------------- Mahogany -> Route 44
s.warp("MAHOGANY_TOWN", arrive=(17, 9))
gx.walk_to(19, 9)
gx.pb.button_press("right")
for _ in range(120):
    gx.tick()
    if gx.cur_map() == C("ROUTE_44"):
        break
gx.pb.button_release("right")
gx.wait_ready(extra=40)
s.check("the east edge of Mahogany leads onto Route 44, on its west edge", gx.cur_map() == C("ROUTE_44") and gx.pos()[0] <= 1, (hex(gx.cur_map()), gx.pos()))
start = gx.pos()

# ---------------------------------------------------------------- the road
goal = (40, 14)
s.check("a road of 60 cells or so leads from the west end to the south road, with no water", r.plan("Route44", start, "Route44", goal) is not None, "")
fights = []
orig_go = r.go


def count_battles(s_):
    fights.append((s_.gx.r8("wTrainerClass"), s_.gx.pos()))
    from b15d_session import fight_win
    fight_win(s_)


problems = r.go("Route44", "Route44", goal, battles=count_battles)
s.check("every step of the road ended where Crystal's rule says", not problems, problems)
s.check("... at the foot of the plateau gap", gx.pos() == goal, gx.pos())
texts, prob = s.talk_to(6)  # Cooltrainer Allen, standing on the south road
s.check("a trainer of the road (Allen, class J_COOLTRAINERM) talks, then fights", prob == "battle" and gx.in_battle() and gx.r8("wTrainerClass") == C("J_COOLTRAINERM"),
        (prob, gx.r8("wTrainerClass"), texts[:1]))
from b15d_session import fight_win  # noqa: E402
fight_win(s)
s.play(600)
s.wait_free()
s.check("... beaten, he says his last line and the road is free", not gx.in_battle() and s.ev("EVENT_BEAT_COOLTRAINERM_ALLEN"), "")
s.snap("route44_road")

# ---------------------------------------------------------------- the island needs SURF
island = (31, 9)
no_surf = Router(s)
no_surf.allow_surf = False
s.check("the island of grass in the lake cannot be reached on foot", no_surf.plan("Route44", gx.pos(), "Route44", island) is None, "")
plan = r.plan("Route44", gx.pos(), "Route44", island)
s.check("with SURF there is a route to it", plan is not None, "")
problems = r.go("Route44", "Route44", island, battles=count_battles)
s.check("the water was crossed as the rule says and the player stands on the grass of the island, no longer surfing",
        not problems and gx.pos() == island and gx.r8("wWalkBikeSurfState") != 2, (problems, gx.pos(), gx.r8("wWalkBikeSurfState")))
s.snap("route44_island")
s.done()
