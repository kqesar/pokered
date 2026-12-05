"""Lot 14a, the respawn point of a Kanto champion in Johto (docs/johto-story-a.md): his Kanto home (the last heal point) stays the
blackout destination through New Bark, the lab, Mr. Pokemon's healing and the Sprout Tower, until he is healed by a Johto Pokemon Center
nurse; then the point is Cherrygrove's (region 1). Elm's healing machine and Mr. Pokemon's rest do not move it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14a_session import Story  # noqa: E402

s = Story("b14a_respawn")
gx, C, check = s.gx, s.C, s.check
gx.w8("wPartyCount", 3)
for e in ("EVENT_GOT_A_POKEMON_FROM_ELM", "EVENT_GOT_CYNDAQUIL_FROM_ELM", "EVENT_NEW_BARK_ARRIVAL_GREETED"):
    gx.set_event(e)
kanto = (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap"))
check("the heal point is a Kanto one on arrival", kanto[0] == 0, kanto)

# Mr. Pokemon's house heals the party ('Tes POKeMON devraient se reposer'): the point does not move
s.raw_warp(C("MR_POKEMONS_HOUSE"), 0)
gx.tick(200)
s.talk_through(120)
check("Mr. Pokemon's rest did not move the heal point", (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap")) == kanto,
      (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap")))

# Elm's healing machine (after the starter) neither
s.raw_warp(C("ELMS_LAB"), 0)
gx.tick(60)
gx.set_event("EVENT_GOT_A_POKEMON_FROM_ELM")
s.set_scene("SCENE_SLOT_ELMS_LAB", C("SCENE_ELMSLAB_NOOP"))
s.seen.clear()
s.stand(2, 2, "up")
gx.press("a", hold=3, after=40)
for _ in range(10):
    if s.on_screen("OUI") or gx.r8("wTextBoxID") == C("TWO_OPTION_MENU"):
        break
    gx.press("a", hold=3, after=25)
gx.press("a", hold=3, after=25)  # YES
s.talk_through(80)
check("Elm's machine did not move the heal point either", (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap")) == kanto,
      (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap")))

# the Pokemon Center of Cherrygrove: the nurse sets the point
s.region.set_arrival("CherrygroveCity", 29, 5, 0, "CHERRYGROVE_CITY")
s.raw_warp(C("CHERRYGROVE_CITY"), 0)
gx.walk_to(29, 3)  # the door: wLastMap becomes the town, as for any Pokemon Center
gx.wait_until(lambda: gx.cur_map() == C("CHERRYGROVE_POKECENTER_1F"), 600)
gx.wait_ready(extra=40)
gx.walk_to(3, 3)
gx.step("up")
gx.press("a", hold=3, after=30)
for _ in range(40):
    if not s.active():
        break
    gx.press("a", hold=3, after=20)
gx.tick(200)
point = (gx.r8("wLastBlackoutRegion"), gx.r8("wLastBlackoutMap"))
check("the nurse of Cherrygrove sets the heal point: region 1", point[0] == 1, point)
check("... and it is Cherrygrove (the Pokemon Center's town)", point[1] == C("CHERRYGROVE_CITY"), point)

# a blackout now lands in Cherrygrove, in region 1 (the town's fly warp), the party healed
def blackout():
    for i in range(gx.r8("wPartyCount")):
        gx.w16("wPartyMon1HP", 1, i * 44)
        gx.w8("wPartyMon1Status", 8, i * 44)
    for _ in range(4):
        gx.step("left") or gx.step("right") or gx.step("up") or gx.step("down")
        if gx.in_battle() or not gx.ready():
            break


blackout()
gx.a_until(lambda: gx.r8("wCurRegion") == 1 and gx.cur_map() == C("CHERRYGROVE_CITY") and gx.ready(), 60, gap=40)
gx.wait_ready(extra=60)
gx.settle()
check("blackout after the Johto heal: region 1, Cherrygrove", (gx.r8("wCurRegion"), gx.cur_map()) == (1, C("CHERRYGROVE_CITY")), (gx.r8("wCurRegion"), gx.cur_map()))
check("... and the party is healed", gx.r16("wPartyMon1HP") > 1, gx.r16("wPartyMon1HP"))
gx.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
