"""Lot 15c: a lost fight against Jessie, James and Meowth in the Rocket HQ (docs/johto-story-c.md): the ordinary blackout to the last heal point
(Mahogany's Pokemon Center, a Johto point, region 1), the party healed there, and the scene is intact: nothing was set, the three are
at the stairs again, the ambush plays again and can be won. CONTINUE after the blackout keeps it all."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15c_session import StorySession, fight_lose, fight_win, party_hp, words  # noqa: E402

s = StorySession("b15c_hq_lost")
gx = s.gx
C = s.C
check = s.check
gx.w8("wLastBlackoutRegion", 1)
gx.w8("wLastBlackoutMap", C("MAHOGANY_TOWN"))
s.warp("TEAM_ROCKET_BASE_B1F", arrive=(3, 16))
gx.step("left")
gx.tick(30)
texts = s.play(1500, stop=gx.in_battle)
check("the ambush starts", gx.in_battle(), words(texts)[:60])
check("the party is whole before the fight", min(party_hp(s)) > 0, party_hp(s))
fight_lose(s)
gx.tick(120)
check("the blackout lands at the last heal point: Mahogany Town, region 1", gx.cur_map() == C("MAHOGANY_TOWN") and gx.r8("wCurRegion") == 1, (hex(gx.cur_map()), gx.r8("wCurRegion")))
check("... the party is healed", min(party_hp(s)) > 1, party_hp(s))
check("... the pair is not beaten: no event", not s.ev("EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES"), "")
s.warp("TEAM_ROCKET_BASE_B1F", arrive=(3, 16))
check("back on B1F the three are at the stairs again", {7, 8, 9} <= {n for n, _, _ in s.objects()}, s.objects())
gx.step("left")
gx.tick(30)
texts = s.play(1500, stop=gx.in_battle)
check("the ambush plays again", gx.in_battle() and "JESSIE" in words(texts), words(texts)[:60])
fight_win(s)
s.play(1800)
check("and a win this time sets the event and frees the stairs", s.ev("EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES") and not {7, 8, 9} & {n for n, _, _ in s.objects()}, s.objects())
# CONTINUE on the cleared floor keeps them away
s.wait_free()
s2 = s.reload("b15c_hq_lost_save")
check("CONTINUE: the floor loads", s2 and s.gx.cur_map() == C("TEAM_ROCKET_BASE_B1F"), hex(s.gx.cur_map()))
check("CONTINUE: the pair stays gone", s.ev("EVENT_TEAM_ROCKET_BASE_B1F_JESSIE_JAMES") and not {7, 8, 9} & {n for n, _, _ in s.objects()}, s.objects())
s.done()
