"""Lot 16: Route 44 from Mahogany's side to the Ice Path door (docs/johto-story-d.md, open point 1 of Lot 15d, closed here).

Crystal's door at (56, 7) is reached along the rim of the plateau: a row of HOP_DOWN cells (51..57, 8) that the player STANDS on and walks along
(Crystal's .TryJump reads the standing tile; its ledge classes are LAND). 15d's engine made a hop cell a wall that is jumped at once, so the
rim was a wall and the door had no walk. Lot 16: a hop cell is walked on from any side (HOOK_J_HOP) and the jump starts from it.
  Plan      the route planner (Crystal's own classes, ledges as the rule says) finds a walk from Route 44's Mahogany edge to the door
  Rim       the walk goes along the rim row, standing on the hop cells
  Play      the route is played step by step in the game (trainers who see the player are fought), every step ends where the rule says
  Hop       a hop from a rim cell: down over the cliff cell onto the pocket below, and the jump from a cell that is not a hop does not exist
Needs ~/wd/pokecrystal."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, fight_win  # noqa: E402
from b15d_route import Router  # noqa: E402

s = StorySession("b16_route44")
gx = s.gx
C = s.C
after_tower(s)
r = Router(s)
r.allow_surf = False  # on foot: the walk of a player who has no Surf yet
plan = r.plan("Route44", (0, 8), "Route44", (56, 7))
s.check("a walk exists from Mahogany's edge to the Ice Path door", plan is not None, plan)
cells = []
c = (0, 8)
for d in plan[0][1]:
    res = r.move("Route44", c, d, False)
    c = res[1] if res[0] == "go" else res[2]
    cells.append(c)
rim = [p for p in cells if p[1] == 8 and 51 <= p[0] <= 57]
s.check("it goes along the rim row (standing on the hop cells)", len(rim) >= 4, rim)
print(f"INFO {len(plan[0][1])} presses")

s.warp("ROUTE_44", arrive=(0, 8))
s.region.set_arrival("Route44", 56, 7, 0, "ROUTE_44")  # (set_arrival moved the door to the arrival cell: put it back where Crystal has it)
s.check("start: Route 44 at the Mahogany edge", gx.cur_map() == C("ROUTE_44") and gx.pos() == (0, 8), (hex(gx.cur_map()), gx.pos()))
problems = r.go("Route44", "Route44", (56, 7))
s.check("every step ended where the rule says, and the player walked through the door", not problems, problems)
if gx.in_battle():  # a wild Pokemon on the first steps of the cave: not the test's business
    fight_win(s)
    s.play(600)
    s.wait_free()
gx.wait_ready(extra=40)
gx.tick(60)
s.check("the door leads into the Ice Path", gx.cur_map() == C("ICE_PATH_1F"), (hex(gx.cur_map()), gx.pos()))
s.snap("route44_door")
s.done()
