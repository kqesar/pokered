"""Lot 16a: the pair's surprise in Peter's room, lost (docs/johto-league.md). Debug ROM, the real maps. The won fight is in b16a_league.

A defeat against the pair does NOT cost the title (BATTLETYPE_CANLOSE, as Silver's first fight in Cherrygrove): no blackout, the player stays in
Peter's room, the pair's lost-text and the "ils s'installent" lines are said, the pair leaves, EVENT_L16A_PAIR_SETTLED is set, Crystal's ending goes on and
the Hall of Fame is reached (with a team that has fainted: the induction does not need it healthy).
  heal     Peter heals the team before the pair arrives (the lead is hurt before the fight, healthy when it starts)
  lost     the whole party faints at the first turn: still Peter's room, the lines of the lost branch, the event, the Hall of Fame follows
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b16a_session import LeagueSession, enemy_party, fight_win, party_hp, wait_send_out, words  # noqa: E402

s = LeagueSession("b16a_surprise_lost")
gx, C, check = s.gx, s.C, s.check
s.kanto_champion()
gx.set_event("EVENT_JOHTO_BEAT_ELITE_FOUR", False)
s.set_scene("SCENE_SLOT_R1_LANCES_ROOM", C("SCENE_LANCESROOM_LOCK_DOOR"))
for e in ("EVENT_L16A_PAIR_SETTLED",):
    gx.set_event(e, False)
gx.set_event("EVENT_L16A_JOHTO_LEAGUE_ENTERED")  # a run in progress: Will's room already reset the League
s.gateway("WILLS_ROOM")
s.region.goto(C("R1_LANCES_ROOM"), 0)
s.wait_free()
gx.walk_to(4, 6)
gx.step("up")
gx.step("up")
s.play(2000, stop=gx.in_battle)
check("Peter's fight starts", gx.in_battle() and gx.r8("wTrainerClass") == C("J_CHAMPION"), gx.r8("wTrainerClass"))
gx.w16("wPartyMon1HP", 3)
fight_win(s)
t = s.play(3000, stop=gx.in_battle)
check("heal: the pair's fight starts with the lead healthy again", gx.in_battle() and gx.r16("wPartyMon1HP") == gx.r16("wPartyMon1MaxHP") > 3, (gx.r16("wPartyMon1HP"), gx.r16("wPartyMon1MaxHP")))
wait_send_out(s)
here = (gx.cur_map(), gx.r8("wCurRegion"))
# a real defeat: one Pokemon with 1 HP, which the pair's first attack faints (a party forced to 0 HP would skip the faint that sets the result)
gx.w8("wPartyCount", 1)
gx.w8("wPartySpecies", gx.r8("wPartySpecies"), 0)
gx.w8("wPartySpecies", 0xFF, 1)
gx.w16("wPartyMon1HP", 1)
gx.w16("wBattleMonHP", 1)
gx.w16("wBattleMonSpeed", 1)  # the enemy moves first whatever the random numbers say (a layout change of the ROM moved them: Lot 16b)
gx.w8("wBattleMonMoves", C("GROWL"))  # the only move it can use harms nobody: the enemy decides how the fight ends
for i in (1, 2, 3):
    gx.w8("wBattleMonMoves", 0, i)
gx.w8("wBattleMonPP", 35)
for _ in range(400):  # the turn menu is answered (a growl) only while it is up: a miss or a status move of theirs costs a turn, the faint ends it
    if not gx.in_battle():
        break
    if s.on_screen("ATTAQ"):
        gx.press("a", hold=3, after=20)
    else:
        gx.tick(15)
gx.until(lambda: gx.ready(), max_frames=3000)
gx.tick(60)
check("lost: no blackout: still Peter's room of Johto", (gx.cur_map(), gx.r8("wCurRegion")) == here, ((gx.cur_map(), gx.r8("wCurRegion")), here))
t = s.play(5000, stop=lambda: gx.cur_map() == C("HALL_OF_FAME"))
tt = words(t)
check("lost: the pair's lost branch is said ('Même champion, on peut tomber', 'le titre est à toi'), then the blast-off", "peut tomber" in tt and "titre est à toi" in tt and "On se retrouvera" in tt, tt[:200])
check("lost: the pair has settled all the same (event), Peter says his line, Crystal's ending runs", s.ev("EVENT_L16A_PAIR_SETTLED") and "énergumènes" in tt and "LULA" in tt, tt[-80:])
check("lost: the Hall of Fame follows (Kanto, region 0), the title stands", s.region_map() == (0, C("HALL_OF_FAME")), s.region_map())
s.snap("lost_to_the_pair")
s.done()
