"""Lot 16a: the way to the Johto League on foot, with the badges of Johto (docs/johto-league.md). Debug ROM, the real maps.

  leave Johto   Route 26's west door is the gateway to the Route 22 hub (region 0): the player of Johto walks back to Kanto
  victory road  the Plateau and Route 23 (below Victory Road's exit, Kanto's own maps, untouched) are connected on foot, then the lobby's door
  the League    the lobby's League door leads to Will's room (region 1) for the eight badges, to Lorelei's room (region 0) for seven
The Victory Road itself (its boulders, its three floors) and Route 23's guards are Kanto's maps and tests; the walk here starts where they end."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession  # noqa: E402

s = LeagueSession("b16a_road")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
s.gateway("ROUTE_26")
check("Johto: Route 26, region 1", s.region_map() == (1, C("ROUTE_26")), s.region_map())
check("Johto: the east and west doors of the hub both exist (region 1 leaves by Route 26's door)", s.region.leave_johto(), s.region_map())
check("Kanto again: the Route 22 hub, region 0", s.region_map() == (0, C("ROUTE_22_GATE")), s.region_map())
s.kanto_warp("INDIGO_PLATEAU", 0)
check("the Plateau (region 0): its south end connects to Route 23, Victory Road's side", s.region_map() == (0, C("INDIGO_PLATEAU")), s.region_map())
gx.walk_to(9, 17)
for _ in range(6):
    gx.step("down")
    if gx.cur_map() == C("ROUTE_23"):
        break
gx.wait_ready(extra=40)
check("walking south off the Plateau leads to Route 23 (the connection, region 0)", s.region_map() == (0, C("ROUTE_23")), s.region_map())
for _ in range(6):
    gx.step("up")
    if gx.cur_map() == C("INDIGO_PLATEAU"):
        break
gx.wait_ready(extra=40)
check("and back north to the Plateau", s.region_map() == (0, C("INDIGO_PLATEAU")), s.region_map())
gx.walk_to(9, 6)
gx.step("up")
gx.wait_until(lambda: gx.cur_map() == C("INDIGO_PLATEAU_LOBBY"), 900)
gx.wait_ready(extra=40)
gx.tick(60)
check("the Plateau's door leads to the lobby", s.region_map() == (0, C("INDIGO_PLATEAU_LOBBY")), s.region_map())
gx.walk_to(8, 1)
check("the lobby's League door: Will's room for the eight badges (the destination is written in the warp table)", s.door_goes_to_johto(), s.door_entry())
gx.step("up")
gx.wait_until(lambda: gx.cur_map() == C("WILLS_ROOM"), 900)
gx.wait_ready(extra=40)
gx.tick(60)
check("Will's room: region 1", s.region_map() == (1, C("WILLS_ROOM")), s.region_map())
s.done()
