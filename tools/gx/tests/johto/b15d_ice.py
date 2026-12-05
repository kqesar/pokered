"""Lot 15d: the Ice Path from Route 44 to Blackthorn (docs/johto-story-d.md "Ice Path"), debug ROM, real converted maps.

Four floors of ice, Crystal's slide rule (docs/johto-field-moves.md) and the four boulders that have fallen through the holes of B1F (they stand
as stoppers on B2F's ice: the puzzle). A route planner over Crystal's OWN collision classes (b15d_route.py) finds the shortest way through all
the floors, with the holes as shortcuts, and the route is played step by step: every step must end where the rule says (a slide too long or too
short is a failure), every warp must land on the planned floor, and the way ends in Blackthorn.
  Route     1F (Route 44 side) to 1F (Blackthorn side), the floors it goes through, the number of steps and slides
  Pits      a fall through a hole lands on the cell Crystal's warp names (the arrival is on the lower floor's own warp cell)
  Items     the 1F balls are on the way: the Waterfall HM ball is a stand-in until the items lot (docs/johto-items.md), the others are real
Needs ~/wd/pokecrystal."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower  # noqa: E402
from b15d_route import Router  # noqa: E402

s = StorySession("b15d_ice")
gx = s.gx
C = s.C
after_tower(s)
for n in range(1, 5):  # the four boulders have fallen: B1F's are gone, B2F's stand on the holes' twins
    gx.set_event(f"EVENT_BOULDER_IN_ICE_PATH_{n}")
    gx.set_event(f"EVENT_BOULDER_IN_ICE_PATH_{n}A", False)
r = Router(s)
r.level("IcePathB1F")["objects"] -= {(11, 7), (7, 8), (8, 9), (17, 7)}
plan = r.plan("IcePath1F", (4, 19), "IcePath1F", (36, 27))
s.check("the reference route exists with the four boulders fallen", plan is not None, plan)
floors = [lab for lab, _ in plan]
steps = sum(len(d) for _, d in plan)
s.check("it crosses the four floors of the cave (B1F, B2F both sides, B3F)",
        {"IcePathB1F", "IcePathB2FMahoganySide", "IcePathB3F", "IcePathB2FBlackthornSide"} <= set(floors), floors)
print(f"INFO {len(plan)} legs, {steps} presses, floors {floors}")

# the same without the boulders on B2F (nothing to stop the slides) has no route: the puzzle is real
r2 = Router(s)
r2.level("IcePathB1F")["objects"] -= {(11, 7), (7, 8), (8, 9), (17, 7)}
r2.level("IcePathB2FMahoganySide")["objects"] -= {(11, 3), (4, 7), (3, 12), (12, 13)}
s.check("with no boulder fallen there is no way through: the boulders are the key (Crystal's puzzle)", r2.plan("IcePath1F", (4, 19), "IcePath1F", (36, 27)) is None, "")

s.warp("ICE_PATH_1F", arrive=(4, 19))
s.check("start: Ice Path 1F on its Route 44 door", gx.cur_map() == C("ICE_PATH_1F") and gx.pos() == (4, 19), (hex(gx.cur_map()), gx.pos()))
problems = r.follow(plan)
s.check("every step ended where Crystal's slide rule says, every warp landed on the planned floor", not problems, problems)
s.check("the way ends: out of the cave into Blackthorn City", gx.cur_map() == C("BLACKTHORN_CITY"), (hex(gx.cur_map()), gx.pos()))
s.snap("ice_path_out")
s.done()
